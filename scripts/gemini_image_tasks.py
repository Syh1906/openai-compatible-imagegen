"""Gemini image tasks with structured inputs or multiple related outputs."""

import base64

from scripts.image_png import PixelBuffer, encode_png_rgba, read_png_rgba_bytes
from scripts.image_response import image_dimensions, inspect_response_image


GEMINI_PROTOCOLS = {"gemini-interactions", "gemini-generate-content"}
TASKS = {"decompose", "svg_layering", "upscale"}


def validate_upscale_size(width, height, resolution):
    if min(width, height) < 16 or max(width, height) > 16384 or width * height > 8192 ** 2 or max(width, height) > 8 * min(width, height):
        raise ValueError("upscale input exceeds Gemini's supported edge, pixel or aspect ratio range")
    patches = ((width + 31) // 32) * ((height + 31) // 32)
    if resolution == "8K" and patches <= 2048 and max(width, height) < 4096:
        raise ValueError("8K upscale requires a 2K-tier source")


def binary_edit_mask(mask, base):
    decoded = read_png_rgba_bytes(mask)
    original = inspect_response_image(base)
    width, height = decoded["width"], decoded["height"]
    if (width, height) != (original.width, original.height) or mask[25] != 6:
        raise ValueError("a Gemini edit mask must be an RGBA PNG matching the base dimensions")
    alpha = decoded["pixels"].packed()[3::4]
    # Include feathered pixels in the editable area. The canvas blends them back against the parent.
    values = alpha.translate(bytes([255]) * 255 + bytes([0]))
    if 255 not in values:
        raise ValueError("a Gemini mask needs at least one editable pixel")
    rgba = bytearray(b"\xff" * (width * height * 4))
    for channel in range(3):
        rgba[channel::4] = values
    return encode_png_rgba(width, height, PixelBuffer(rgba))


def configure_request(protocol, payload, task, mask, source_images):
    interactions = protocol == "gemini-interactions"
    if interactions:
        parts = payload["input"]
        output = payload["response_format"]
        config = payload.setdefault("generation_config", {})
        image_config = config.setdefault("image_config", {}) if task in {"upscale", "svg_layering"} else {}
    else:
        parts = payload["contents"][0]["parts"]
        config = payload["generationConfig"]
        config["responseModalities"] = ["IMAGE"] if task == "upscale" else ["TEXT", "IMAGE"]
        image_config = config.setdefault("imageConfig", {})
        output = image_config
    if task in {"upscale", "svg_layering"}:
        image_config["task"] = task if interactions else task.upper()
    if task == "upscale":
        if any("text" in part for part in parts) or not 1 <= len(parts) <= 14:
            raise ValueError("upscale requires 1 to 14 images without a prompt")
        if any(key in obj for obj in (output, image_config) for key in ("aspect_ratio", "aspectRatio")) or payload.get("tools"):
            raise ValueError("upscale preserves the input aspect ratio and does not accept tools")
        resolution = output.get("image_size" if interactions else "imageSize", "2K")
        if resolution not in {"2K", "4K", "8K"}:
            raise ValueError("upscale resolution must be 2K, 4K or 8K")
        for part, image in zip(parts, source_images, strict=True):
            mime = part["mime_type"] if interactions else part["inlineData"]["mimeType"]
            width, height = image_dimensions(image, mime.removeprefix("image/"))
            validate_upscale_size(width, height, resolution)
    if task == "decompose":
        instruction = next(part for part in parts if "text" in part)
        instruction["text"] += ("\nReturn 3 to 6 separate, aligned full-canvas raster layers in back-to-front order. "
                                "Start with an inpainted opaque background, then return each foreground on transparency.")
        if output.get("background") not in (None, "auto", "AUTO"):
            raise ValueError("layer decomposition needs an automatic background")
        if interactions:
            output.update(background="auto", mime_type="image/png")
            config.setdefault("thinking_level", "high")
        else:
            output["background"] = "AUTO"
            config.setdefault("thinkingConfig", {"thinkingLevel": "HIGH"})
    if task == "svg_layering" and interactions:
        payload["response_modalities"] = ["text", "image"]
    if mask is not None:
        data = base64.b64encode(mask).decode("ascii")
        if interactions:
            payload["response_modalities"] = ["text", "image"]
            base = next(part for part in parts if part.get("type") == "image")
            base["annotations"] = [{"type": "image_metadata", "reference_type": "base_image"}]
            parts.append({"type": "image", "mime_type": "image/png", "data": data,
                          "annotations": [{"type": "image_metadata", "reference_type": "mask"}]})
        else:
            base = next(part for part in parts if "inlineData" in part)
            base["imageMetadata"] = {"referenceType": "BASE_IMAGE"}
            parts.append({"inlineData": {"mimeType": "image/png", "data": data}, "imageMetadata": {"referenceType": "MASK"}})


def validate_results(task, inspections, input_count):
    formats = [item.image_format for item in inspections]
    if task == "svg_layering" and sorted(formats) != ["png", "svg"]:
        raise ValueError("layered SVG requires one SVG original and its PNG preview")
    if task == "decompose":
        if not 3 <= len(formats) <= 6 or formats[0] not in {"jpeg", "png"} or any(fmt != "png" for fmt in formats[1:]):
            raise ValueError("layer decomposition requires a background and 2 to 5 PNG foreground layers")
        if len({(item.width, item.height) for item in inspections}) != 1:
            raise ValueError("decomposed layers must share one canvas size")
    if task == "upscale" and (len(formats) != input_count or any(fmt not in {"png", "jpeg"} for fmt in formats)):
        raise ValueError("upscale requires one raster result per input in input order")
