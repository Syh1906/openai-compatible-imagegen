# Generation size and local delivery

## Before requesting an image

Distinguish API `size` from local `delivery.deliverySize`. A reference image's dimensions or the final asset size do not establish a supported generation size. These API constraints do not control the ChatGPT host route.

Before selecting a custom API size, read the selected profile's defaults and `limits.output_size` from `list_image_models`. Check all declared limits including `allowed_sizes`, `multiple_of`, `max_aspect_ratio` (long edge divided by short edge), `min_edge`/`max_edge` (each edge), and `min_pixels`/`max_pixels` (width times height). Empty or missing limits mean unknown, not unlimited. A configured default is not proof of service support. Prefer a documented or previously successful size, and leave omitted generation parameters unset when configuration should decide them. If no supported choice is known and exact generation dimensions matter, establish the selected provider's requirements before submitting. Preserve explicit user generation parameters and explain a conflict rather than silently replacing them.

`limits.output_size` is an optional declaration in v1/v2 model profiles for `openai-compatible` and `atlas` pixel-size requests. It does not map native aspect/resolution parameters to guessed pixels. The runtime rejects violations with `image_size_unsupported` before sending the request. Read the job item's safe `error.details` and message. Do not switch channels, change dimensions, or retry automatically. Existing configurations are not rewritten. Adding or updating user-level limits requires configuration authorization and rebinding.

For a final canvas outside the supported generation shape, select a supported generation canvas and plan local delivery separately. Explicit `fit: "contain"` preserves proportions with padding. `fit: "stretch"` distorts mismatched proportions and is the local default. Full-bleed output without distortion needs an agreed crop or composition plan. `deliver_image` does not provide a crop mode. Preserve the original and render the successful requested derivatives.

## Deliver a saved original

Call `deliver_image` once per stable source for requested local work, unless the batch item already performed delivery. Consume the original's saved transparency plan if present. Use `delivery.transparency` only to specify or adjust the route for a historical image.

- Use `deliverySize` for exact dimensions. Use `fit=contain` with `safeMargin` to preserve aspect ratio and padding.
- For a known sheet layout, use `grid`, `expectedCount`, and per-cell `deliverySize`.
- For inspection, set `preview.sizes` and `preview.backgrounds`. For technical checks, set `qa=true` and include `components=true` when connected-component metrics are needed.

`deliver_image` reads one stable source image. The original stays immutable. Successful resized images, grid cells, and preview boards are stored with `operation=derive`, separate stable IDs, and a `derivedFrom` relationship outside the edit-version tree. Pass derivative IDs to `render_image_results` only when `deliveryReady=true`. When false, report `qa` and `warnings`. Do not invent derivatives, transcode automatically, change format or model, or retry generation. Current local transforms accept PNG sources only. Preserve complete originals in other formats and report delivery as not ready.

Use `get_image_delivery_receipt` with `deliveryReceiptId` to inspect local delivery or QA. It reads an immutable receipt and does not display images. To display a derivative, render the stable image ID recorded in the receipt.
