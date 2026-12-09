"""Dispatch image requests by configured protocol, never by model identity."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from typing import Any
from urllib.parse import quote

import image_transport
from image_parameters import extend_payload
from gemini_image_tasks import GEMINI_PROTOCOLS, binary_edit_mask, configure_request
from native_image_protocols import ADAPTERS, NATIVE_PROTOCOLS, build_request, normalize_response
from protocol_contract import ProtocolError
from protocol_openai_images import validate_request


def native_alpha_config(cfg):
    """Let the transparency plan own the Gemini background on both attempts."""
    paths = {"gemini-interactions": ("response_format",),
             "gemini-generate-content": ("generationConfig", "imageConfig")}
    if cfg.protocol not in paths or not cfg.parameters:
        return cfg
    parameters = deepcopy(cfg.parameters)
    group = parameters
    for key in paths[cfg.protocol]:
        group = group.get(key) if isinstance(group, dict) else None
    if not isinstance(group, dict) or "background" not in group:
        return cfg
    del group["background"]
    return replace(cfg, parameters=parameters)


def request_image(cfg: Any, operation: str, payload: dict[str, Any], timeout: int, *, files: list | None = None) -> dict[str, Any]:
    endpoint = cfg.endpoints.get(operation)
    if endpoint:
        endpoint = endpoint.replace("{model}", quote(cfg.model, safe=""))
    common = dict(base_url=cfg.base_url, api_key=cfg.api_key, user_agent=cfg.user_agent, timeout=timeout, proxy_url=cfg.proxy.get("url"))
    if endpoint:
        common["endpoint"] = endpoint
    if cfg.protocol in NATIVE_PROTOCOLS:
        images = []
        task = payload.get("geminiTask")
        mask = None
        for upload in files or []:
            is_mask = upload[0] == "mask" and cfg.protocol in GEMINI_PROTOCOLS and cfg.capabilities.get("mask") is True
            if upload[0] in {"mask", "markup"} and not is_mask:
                raise ValueError(f"selected protocol has no {upload[0]} field")
            blob = upload[2] if len(upload) == 3 else upload[1].read_bytes()
            if is_mask:
                mask = blob
            else:
                images.append(blob)
        if mask is not None:
            if not images:
                raise ValueError("a Gemini mask requires a base image")
            try:
                mask = binary_edit_mask(mask, images[0])
            except ValueError as exc:
                raise ProtocolError(str(exc), "invalid_task") from exc
        options = {target: payload.get(source) for source, target in (("size", "size"), ("quality", "quality"), ("output_format", "format"), ("aspectRatio", "aspectRatio"), ("resolution", "resolution"), ("background", "background"), ("output_compression", "compression"), ("moderation", "moderation"))}
        # Gemini image protocols have no multi-image count field. Preserve count
        # intent as independent requests; never manufacture an undocumented field.
        count = payload.get("n", 1)
        repeats = count if ADAPTERS[cfg.protocol].single_image else 1
        data = []
        for _ in range(repeats):
            request = build_request(cfg.protocol, cfg.model, payload["prompt"], options, images=images, count=1 if ADAPTERS[cfg.protocol].single_image else count, parameters=cfg.parameters)
            if task or mask is not None:
                try:
                    configure_request(cfg.protocol, request.payload, task, mask, images)
                except ValueError as exc:
                    raise ProtocolError(str(exc), "invalid_task") from exc
            response = image_transport.request_json(**common, path=request.path, payload=request.payload, auth_header=request.auth_header, sensitive_values=(payload["prompt"],))
            normalized = (ADAPTERS[cfg.protocol].normalize(response, allow_svg=True)
                          if task == "svg_layering" else normalize_response(cfg.protocol, response))
            data.extend(normalized["data"])
        return {"data": data}
    options = {target: payload.get(source) for source, target in (("size", "size"), ("quality", "quality"), ("output_format", "format"), ("background", "background"), ("output_compression", "compression"), ("moderation", "moderation"))}
    request = ADAPTERS[cfg.protocol].build(cfg.model, payload["prompt"], options, files or [], payload.get("n", 1))
    if request.transport == "atlas":
        return image_transport.request_atlas_image(**common, payload={**request.payload, **payload}, parameters=cfg.parameters)
    # Preserve adapter-specific fields already prepared by transparency/mask logic.
    payload = extend_payload({**request.payload, **payload}, cfg.parameters)
    if cfg.protocol == "openai-compatible":
        validate_request(operation, payload, files)
    if request.transport == "multipart":
        return image_transport.request_multipart(**common, path=request.path, fields=payload, files=files or [])
    return image_transport.request_json(**common, path=request.path, payload=payload)
