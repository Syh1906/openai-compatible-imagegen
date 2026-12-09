# Parameter Reference

This reference describes the Standalone CLI surface. The Codex Plugin uses the same generation and delivery core through MCP, but reads the fixed Plugin user/project configuration instead of `auth.json`. Standalone keeps snake_case result fields such as `delivery_ready`; the Plugin maps the same public fact to `deliveryReady`.

## Parameter Priority

For v2 providers, model profiles and native protocol parameters, see [model configuration](models.md). `list-models` lists configured profiles without a provider request. `--profile` selects an exact profile or unique alias; JSONL rows can set `modelProfileId`. `--parameters` accepts a native JSON object, with row-level `parameters` taking precedence. V2 image defaults belong to each profile; shared defaults contain execution settings. These controls do not apply to ChatGPT host generation.

```text
per-row batch fields > shared command flags > auth.json defaults > built-in defaults
```

Command flags override configuration defaults. Batch rows override shared command values for each task. Command-only authorization such as `--allow-direct-url-download` cannot be enabled by a batch row.

This is the runtime order after the agent has interpreted the request and constructed the command. If agent judgment is written as a shared flag, that value follows the same runtime order and overrides `auth.json`. Leave the flag unset when the configured default should remain authoritative.

## Modes

| Mode | Command | Behavior |
| --- | --- | --- |
| Text-to-image | `generate` | `POST /v1/images/generations` |
| Image edit | `edit` | `POST /v1/images/edits` |
| Batch | `batch` | Selects `generate` or `edit` per row |
| Config summary | `info` | No API call |
| Inspect | `inspect-image` | Local PNG inspection and optional expectations |
| Normalize | `normalize` | Local PNG delivery transform |
| Grid split | `split-grid` | Local explicit-grid extraction |
| Preview | `preview-board` | Local target-size and background previews |
| Transparency | `apply-transparency` | Local declared transparency processing for an existing PNG |

The generation and edit endpoints above assume `protocol=openai-compatible` and a base URL ending in `/v1`; complete overrides and other protocols follow [model configuration](models.md). With `protocol=atlas`, generation submits to `POST /api/v1/model/generateImage` and polls `GET /api/v1/model/prediction/{request_id}`. Atlas supports PNG or JPEG text-to-image output; edits and `native-alpha` are rejected before submission. Polling does not resubmit the generation request. For `n>1`, Atlas submits one request per candidate and collects the complete group before publication; a candidate request failure prevents group publication.

## Size Guidance

Separate API generation dimensions from final local delivery dimensions. Before choosing a custom API size, inspect the selected model's [declared output limits](models.md#output-size-limits). Reference-image dimensions and empty limits do not establish API support. Preserve explicit user intent; the runtime rejects declared violations before transport without resizing or retrying. The presets below express requested dimensions, not a promise that every provider supports them.

The pixel preset table below applies to OpenAI-compatible and Atlas. Native xAI/Gemini protocols use the common fields supported by their adapters; see [model configuration](models.md).

Use `--size` for exact API output pixels. Use `--aspect` plus `--resolution` when the request describes shape and clarity without exact pixels.

Returned image dimensions are measured against the resolved API `size`. A mismatch is recorded in `warnings` and `api_delivery`, while the complete API original is still published. `--delivery-size` remains an independent local transform that can publish a separate derivative; if that transform fails, the original remains available and `delivery_ready=false`.

| User intent | Aspect |
| --- | --- |
| Square product image, profile image, centered mark, game icon | `1:1` |
| Wide banner, cover, presentation background, desktop scene | `16:9` |
| Landscape illustration, interface panel, editorial image | `4:3` |
| Portrait poster, product card, editorial portrait | `3:4` |
| Phone wallpaper, story graphic, vertical poster | `9:16` |

| Aspect | `1K` | `2K` | `4K` |
| --- | --- | --- | --- |
| `1:1` | `1024x1024` | `2048x2048` | `4096x4096` |
| `16:9` | `1536x864` | `2048x1152` | `3840x2160` |
| `4:3` | `1536x1152` | `2048x1536` | `4096x3072` |
| `3:4` | `1152x1536` | `1536x2048` | `3072x4096` |
| `9:16` | `864x1536` | `1152x2048` | `2160x3840` |

Flat and v1 configurations retain pixel presets and legacy size precedence. In v2, a higher-priority dimension representation replaces the lower-priority one; supplying `--size` together with `--aspect` or `--resolution` at the same priority is invalid. Native xAI/Gemini adapters accept their supported aspect/resolution fields instead of OpenAI pixel-size presets. See [model configuration](models.md).

## Quality Guidance

| Quality | Use case |
| --- | --- |
| `low` | Low-cost drafts and direction exploration |
| `medium` | General creation and balanced batches |
| `high` | Final visuals, text-sensitive layouts, posters, interfaces, and detailed images |
| `xhigh`, `max` | Additional quality levels for models that support them, including GPT Image 2.5 Sunburst and Flare |
| `auto` | Backend-selected quality |

V1 OpenAI-compatible configurations accept these six values. V2 preserves non-empty provider quality values without a future model-value whitelist, where the selected protocol has a quality field. A provider may support only a subset; unsupported requests fail without changing quality, model, or endpoint. Atlas retains `low`, `medium`, and `high`. Host generation through ChatGPT does not expose these API model controls.

## Visual Deliverables and Transparency

The API background and native-alpha controls below apply to OpenAI-compatible and compatible Gemini models. Nano Banana 3 uses `response_format.background` in Interactions and `generationConfig.imageConfig.background` in generateContent.

`--asset` marks an explicit single visual deliverable and prefers PNG. It can represent a logo element, product cutout, sticker, interface element, game asset, diagram element, or other isolated deliverable. It does not select an industry or force a centered composition.

Ordinary API requests omit `background` by default. Pass `auto` or `opaque` only when the user explicitly requests that API option. If an explicit background option is rejected, explain the failure and ask before submitting a new request without it; do not infer parameter rejection from a timeout or an ambiguous error. The configured, limited retry for native transparency remains unchanged.

`--transparent` marks a transparent delivery intent and forces PNG. The runtime sends `background="transparent"` only when the resolved route is `native-alpha`; local routes keep the parameter out of the API request. `--background` accepts only `auto` or `opaque`; the former transparent value was removed.

An explicit `--file` extension must match the resolved output format. For example, a transparent or `--asset` request cannot target a `.jpeg` path because those intents resolve to PNG.

Transparency route selection is deterministic:

| Condition | Route | Input contract | Result when transparency fails |
| --- | --- | --- | --- |
| Explicit `native-alpha` route, or selected `default_route=native-alpha` with `native.enabled=true` | `native-alpha` | API `background="transparent"`, PNG output, and a real-alpha prompt contract | On a transparency-related HTTP 400/422, retry once without the parameter when enabled; use `native.fallback_route` only when local processing is allowed, otherwise inspect source alpha. Without retry, report the provider error |
| Explicit local route, or selected `default_route=chroma-matting` | `chroma-matting` | Uniform edge-connected key-color background | Return the API image unchanged and warn |
| Explicit local route, or selected `default_route=emissive-alpha` | `emissive-alpha` | Emissive content on a dark edge-connected background | Return the API image unchanged and warn |
| Explicit local route, or selected `default_route=mask-alpha` | `mask-alpha` | Explicit mask matching source dimensions | Return the API image unchanged and warn |
| Exact `prompt_only_allow` match when local processing is not preferred | `prompt-alpha` | API PNG requested with a real-alpha prompt contract | Return the API image unchanged and warn |
| Any size without an exact prompt-only rule, local processing allowed | `default_route` | Generate normally, then run local transparency QA | Return the API image unchanged and warn |
| Any size without an exact prompt-only rule, local processing disabled | Source-alpha inspection | Keep the original prompt, call the API, and inspect returned alpha without pixel changes | Return the API image unchanged and warn |
| Explicit `prompt-alpha` without an exact allow rule | Source-alpha inspection | Keep the original prompt, call the API, and inspect returned alpha without pixel changes | Return the API image unchanged and warn |
| Incomplete local route contract | None | Request is rejected before sending | Report the missing mask or processing conflict |

The prompt-only allow list matches `model`, `mode`, and exact pixel `size` together. A rule for `1024x1024` does not authorize another 1K aspect preset. A prompt can improve the probability of alpha output, but it cannot guarantee alpha.

Only add a prompt-only rule after verifying that exact backend combination. In particular, do not turn a 2K or 4K request into a 1K request just to use an alpha prompt. A missing prompt-only rule never prevents the image request: it selects the configured local route when processing is allowed, or preserves and inspects the API original when processing is disabled.

Example for flat Standalone or v1 configuration (v2 places `transparency` inside the selected model profile and keeps `postprocess` at the top level):

```json
{
  "postprocess": {
    "enabled": false
  },
  "transparency": {
    "default_route": "native-alpha",
    "native": {
      "enabled": true,
      "model_ids": ["gpt-image-1", "gpt-image-1.5", "gpt-image-2"],
      "retry_without_parameter": true,
      "fallback_route": "chroma-matting"
    },
    "prompt_only_allow": [
      {
        "model": "vendor/custom-image-model",
        "mode": "generate",
        "size": "1024x1024"
      }
    ],
    "llm_assisted": {
      "enabled": false,
      "max_attempts": 2,
      "allow_parameter_tuning": true,
      "allow_route_change": true,
      "allow_api_retry": false
    }
  }
}
```

Standalone `auth.json.model` accepts any non-empty model ID required by the provider; the runtime does not reject nonstandard names. `native.model_ids` is only a capability declaration. An empty array applies no ID prefilter, and an explicit `native-alpha` request is still sent when the configured model is absent from the list, provided native transparency is enabled and the protocol supports it. The provider decides whether that model supports the parameter. Native requests use `background="transparent"` and PNG output. A transparency-related HTTP 400/422 allows one retry without the parameter when `retry_without_parameter=true`; a successful retry uses `native.fallback_route` only when local processing is allowed. Otherwise it inspects source alpha without changing pixels. Set `retry_without_parameter=false` to disable the retry. The result reports parameter rejection, retry use, final route, and QA status.

The native retry preserves the effective processing choice: Standalone uses the per-run switch or inherits `postprocess.enabled`; the Plugin uses its resolved configuration. Disabling local processing does not disable the API retry. If the initial native request succeeds but returns an opaque image, Standalone preserves it with unmet transparency; Plugin generation can additionally select local fallback when processing is allowed.

`llm_assisted.max_attempts` is the total number of transparency attempts, including the first run, and must be from 1 to 3. `allow_parameter_tuning` permits documented parameter changes, `allow_route_change` permits compatible route changes, and `allow_api_retry` permits another image API request. API retry remains disabled by default.

The old `capabilities.transparent_background` setting and user-facing `background=transparent` request value are not supported. Remove them instead of translating them into an API parameter. The runtime may still send `background="transparent"` when the configured route is `native-alpha`. Batch `background` values are trimmed case-insensitively, but only `auto`, `opaque`, or an omitted value are accepted; every other value fails before the API request.

Real alpha pixels depend on the returned image. Use `inspect-image --expect-transparent` or request `--qa` to report technical results.

## Delivery Transform Parameters

| Parameter | Meaning |
| --- | --- |
| `--delivery-size` | Exact local output size |
| `--resample` | `bilinear` (default) or `nearest` |
| `--fit` | `stretch` or `contain` for normalization |
| `--safe-margin` | Fractional edge margin used with `contain` |
| `--grid` | Explicit rows and columns such as `3x3` |
| `--expected-count` | Per-source grid count, or QA output count when no grid is used |
| `--postprocess` / `--no-postprocess` | Allow or disable local transparency pixel processing, including native fallback |
| `--transparency-route` | Explicit `native-alpha`, `chroma-matting`, `emissive-alpha`, `mask-alpha`, or `prompt-alpha`; an unverified prompt route becomes source-alpha inspection |
| `--transparency-mask` | Mask file required by `mask-alpha` |
| `--transparency-param NAME=VALUE` | Repeatable route-specific option for commands |
| `--qa` | Attach `qa.v1` delivery checks |
| `--components` | Add connected-component diagnostics |
| `--postprocess-out-dir` | Derived-output directory |

`bilinear` is dependency-free and alpha-aware. Use `nearest` when exact pixel replication is intentional.

### Transparency route options

| Route | Options |
| --- | --- |
| `chroma-matting` | `background_scope=edge-connected\|global`, `inner_tolerance` 1-200, `outer_tolerance` 2-300, `despill_strength` 0-1, `border_hard_coverage` 0-1, `border_soft_coverage` 0-1, `expand` -16 to 16, `feather` 0-16, `min_component_area` 0-65536, `defringe_radius` 0-16 |
| `emissive-alpha` | `black_point` 0-254, `white_point` 1-255, `gamma` 0.25-4, `border_dark_tolerance` 0-128, `min_border_dark_coverage` 0.5-1 |
| `mask-alpha` | `source=auto\|alpha\|luminance\|red\|green\|blue`, `invert=true\|false`, `gamma` 0.25-4, `threshold` 0-255, `feather` 0-16, `expand` -16 to 16, `min_component_area` 0-65536, `matte=none\|black\|white`, `defringe_radius` 0-16 |

For chroma matting, `outer_tolerance` must be greater than `inner_tolerance`. The default `background_scope=edge-connected` protects matching colors enclosed by the subject. Select `global` only when enclosed key-color background areas must also become transparent. Extraction values never change the independent residual-contamination threshold. For emissive alpha, `white_point` must be greater than `black_point`. For masks, `matte=black|white` enables source-matte removal and defringing only when that matte color is known. Mask matte cleanup modifies partial-alpha edge colors and preserves foreground pixels whose trusted mask value remains fully opaque. Batch rows can provide the same values in a `transparency_options` object.

One request accepts `n=1..16`, except SVG generation which requires `n=1`. JSON responses are limited to 96 MiB, each decoded or downloaded image to 64 MiB, the cumulative decoded response to 256 MiB, and processing to 64 response items. Items publish sequentially, so later resource failures preserve earlier originals. Original-response publication accepts standard PNG color types, valid bit depths, and Adam7 interlacing after structural, chunk-order, CRC, dimension, encoding, compressed-stream, and 4096-`IDAT`-chunk-limit checks. Full scanline, filter, and Adam7 pass validation runs through 96 MiB of expected decompressed scanlines. A bounded exact-length pass covers 96-512 MiB; larger inputs return `api_response_item_resource_limited`. Corrupt, incomplete, or excessively fragmented IDAT data is rejected. Local deep inspection and transforms support non-interlaced 8-bit or 16-bit RGB/RGBA PNG files up to 25 million pixels and a 256 MiB PNG file limit. OpenAI-compatible generation also accepts GIF and static SVG with the [format-specific restrictions](models.md#gpt-image-26-gif-svg-and-markup). API generation can also return JPEG or WebP; complete VP8L entropy streams are validated, while deep local QA still reports JPEG and WebP as unsupported.

## Batch Concurrency

```text
command --concurrency > auth.json defaults.concurrency > 3
```

High concurrency can trigger rate limits, failures, or unexpected cost.

## JSONL Fields

| Field | Description |
| --- | --- |
| `id` | Stable task identifier |
| `mode` | `generate` or `edit` |
| `prompt` | Prompt text |
| `file` | Output file path |
| `size`, `aspect`, `resolution` | API output dimensions |
| `quality`, `n`, `format`, `background` | API request options; background is `auto` or `opaque` |
| `transparent`, `asset` | Explicit output intentions |
| `images`, `mask`, `markup` | Edit inputs; `markup` is a separate transparent PNG and cannot be combined with `mask` |
| `model`, `timeout` | Per-task request overrides |
| `qa`, `components` | Optional deterministic QA |
| `delivery_size`, `grid`, `expected_count` | Optional derived outputs |
| `resample`, `fit`, `safe_margin` | Optional transform behavior |
| `postprocess` | Per-row permission for the local transparency route |
| `transparency_route` | Explicit transparency route |
| `transparency_mask` | Explicit mask input for `mask-alpha` |
| `transparency_options` | Route-specific option object |

## Batch Path Contract

Relative paths have separate, deterministic bases:

| Field | Relative to |
| --- | --- |
| `images`, `mask`, `markup`, `transparency_mask` in a JSONL task | JSONL file directory |
| `file`, `out`, `postprocess_out_dir` in a task or shared command value | batch `--out` directory |

Absolute paths are preserved. Validation, API requests, post-processing, and the manifest use the same normalized values. The batch manifest records `output_root` and `path_contract`, checks every declared file path, and reports a failed file-existence check instead of claiming a complete delivery. API multi-image originals publish independently; global QA requirements apply to the complete derivative set.

## API Errors and References

An HTTP 4xx response is an API rejection (`error_kind=api_rejected`) and is not a transparency QA result. It means no image was delivered, and batch records carry `delivery_ready=false`. Reference-image edits may include technical file metadata and `reference_semantics_not_evaluated`; unusual dimensions or screenshot-like content are reported, not automatically blocked.

## Output

Batch mode writes `manifest.json`. `original_files` contains every published API source, `files` contains each source followed by successful derivatives, and `derived_files` contains only derived paths. `api_delivery` records requested and actual published count, format, size, item positions, and paths. Count, format, and size deviations are warnings and do not change `ok=true`; an unusable item or target collision is reported per item while successful originals remain visible. Failed transforms or QA set `delivery_ready=false` while preserving the sources. Optional QA retains successful per-image derivatives and omits failed, unsupported, or not-evaluated peers when the result can be assigned to one image. A global derivative count or global QA failure omits the complete derivative set. The `qa` object remains available as evidence, and QA does not retry the request.

Image responses may contain `data[].b64_json` or HTTP(S) `data[].url`. URL downloads use the configured `user_agent` and never forward the API key. PNG publication uses the 96 MiB full and 512 MiB streaming scanline budgets described above. JPEG receives bounded framing checks; VP8L WebP is entropy-decoded to the declared pixel count without retaining the main pixel image, so truncated lossless streams are rejected.
