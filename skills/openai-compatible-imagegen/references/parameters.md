# Model parameters and special formats

V2 API Key configuration supports separate providers, exact model IDs, aliases, per-profile defaults, full generation/edit endpoint overrides, and declarative native `parameters`/`parameter_fields`. Only use fields supported by the configured protocol. Do not impose a model-name or future quality/aspect/resolution value whitelist. V1 retains the six quality values `auto`, `low`, `medium`, `high`, `xhigh`, and `max`. Atlas retains `low`, `medium`, and `high`. Unsupported values fail without downgrading or switching routes. ChatGPT does not expose API model or quality selection. The native protocols `xai-images`, `gemini-interactions`, and `gemini-generate-content` are separate adapters, not automatic fallbacks.

## Gemini image tasks

For Nano Banana 3 use the explicitly selected Gemini API profile. Keep `count` at one for each specialized task.

- To decompose an image, pass a source image, name the layers in the prompt, and set `edit_image.geminiTask=decompose`.
- For layered SVG, use `geminiTask=svg_layering` on generation or edit and collect both SVG and PNG.
- For direct upscaling, use `edit_image.geminiTask=upscale` with the source IDs and 2K, 4K, or 8K resolution. Omit the prompt and aspect ratio.

Render all returned IDs in order, up to ten per call.

## OpenAI-compatible GIF and SVG generation

OpenAI-compatible API generation supports `format: "gif"` and `format: "svg"` when the configured service supports them. Local validation accepts GIF `parameters.frame_count` (2–64) and `parameters.frame_duration_ms` (20–2000). These are client limits, not a guarantee of provider support. Check the selected service’s current limits and access before choosing values. Use `size: "auto"` or positive frame dimensions divisible by 16. SVG requests use one image per provider request.

Neither format supports image editing, streaming, partial images, `output_compression`, or `prompt_rewriter`. Do not send either as an edit parent or reference. Use the existing native `parameters.complexity` field for `low`, `medium`, or `high` when supported. It is independent of quality.

For SVG, when the service requires an author model, pass the user-approved exact ID in `parameters.svg.model`. `parameters.svg.reasoning.effort` is separate from image complexity. If SVG model selection is disabled, omit the `svg` object. Do not guess the author model or resubmit a rejected request automatically.

## Display and export GIF and SVG

Render successful GIF/SVG originals with `render_image_results` and export their exact bytes with `export_image_artifact` using the matching extension. Do not call raster delivery, transparency processing, or open the edit canvas for these formats. Static SVG accepts self-contained vector elements and local references. Scripts, external resources, embedded raster images and active content are rejected. ChatGPT handoffs do not expose API model, format or animation controls. Do not promise that API parameters select or configure the built-in model.
