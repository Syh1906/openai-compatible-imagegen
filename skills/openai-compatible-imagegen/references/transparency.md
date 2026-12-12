# Transparent output

## Before generation or editing

For API Key requests, pass top-level `transparency` on generation or edit. Include both `transparency` and `delivery` on a batch item. The runtime resolves the route and enhances the prompt once before the API request. Keep the PNG original immutable.

For v2 API calls, use the selected profile’s `transparency` policy. Top-level policy belongs to host/local delivery. OpenAI-compatible and compatible Gemini image models support native-alpha. Native xAI/Gemini options reject unsupported common fields before submission. Use separate local delivery on a supported PNG original when needed.

Choose `transparency.route` according to the subject, available masks, and policy.

- Use `chroma-matting` for ordinary isolated subjects or `emissive-alpha` for black-background glow, fire, or particles.
- Use `mask-alpha` with a stable `maskImageId` when a deliberate mask image exists. Never guess or generate that ID or substitute a canvas edit mask.
- Choose `prompt-alpha` only when `prompt_only_allow` exactly matches model, operation, and size. Otherwise preserve the original prompt and inspect the API original's alpha before claiming success.

## Native alpha on the API Key route

For API Key generation or editing with native transparency, use `transparency.default_route` or pass `transparency.route: "native-alpha"`. This requires `transparency.native.enabled=true` and a supporting OpenAI-compatible or Gemini image model. The runtime sends `background: "transparent"` and PNG output, with a prompt requiring a real alpha channel. `transparency.native.model_ids` is an optional user-maintained capability declaration, not a code whitelist. The provider decides whether the configured model supports the parameter.

If the provider rejects the transparency parameter with a transparency-related HTTP 400/422, the default behavior is one retry with that parameter removed, using the same model, provider, endpoint, prompt, size, quality, references, and mask. The retry can be disabled with `transparency.native.retry_without_parameter=false`.

A successful retry, or an opaque native response, enters the configured local `fallback_route` only when local processing is enabled. Otherwise it inspects source alpha without changing pixels. Keep the API original immutable and retain validated derivatives when processing succeeds. Do not enable local fallback merely because API retry is enabled. These provider settings do not control ChatGPT host generation.

Even if policy contains `allow_api_retry`, do not request the image API again through that setting. The native-parameter retry described above is the only configured API retry and is limited to one same-request fallback.

## Complete local delivery

Local transforms require a PNG original. Keep originals in other formats and report delivery as not ready. After generation, editing, or host import of a PNG, call `deliver_image` once per original unless delivery ran in the batch. Consume a saved transparency plan when present. For a historical image, use `delivery.transparency` to specify or adjust the route. Collect successful derivatives with `deliveryReady=true` for **Results**.

Transparency runs before resizing, grids, and previews. If it fails, stop later derivatives and report that the original remains usable. Every transparent result records whether the native parameter was sent, rejected, retried, the final route, API attempt count, warnings, and QA status. The final response must explain the route and any fallback. When `parameters.transparency.llm_assisted.enabled=true`, perform at most `max_attempts` local redelivery attempts, adjusting `options` or changing local routes only when the corresponding switches allow it.
