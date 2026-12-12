# Candidates and independent tasks

## Choose the operation

- For API Key generation candidates with the same prompt, use one `generate_image(count=N)` call with 1 to 10 candidates. The runtime executes N ordered single-image requests and publishes the group only when all succeed. Any failure leaves no partial candidates. Do not split or retry the group.
- For independent API Key generations or ordinary edits with different parameters, call `batch_images` once with a fresh `submissionKey`. Mask or canvas submissions remain one separate selected-route edit operation and never enter a batch.
- ChatGPT handles one image per handoff. Preserve its route, use one fresh key per distinct requested image, and track each handoff separately.

## Prepare batch items

`batch_images` accepts 1 to 64 independent items with unique `requestId` values. Each `count` is 1 to 16, the sum of all counts is at most 64, and concurrency is 1 to 8. Omitted concurrency uses the configured default. Each item is an ordinary `generate` or `edit`. An OpenAI-compatible advanced batch item with `count=N` uses one provider request with `n=N`. Atlas collects one response per candidate before group publication.

For local transforms, include `delivery` on each relevant item. For transparent output include both `transparency` and `delivery` on that item. A batch already performs the requested local processing. Do not repeat it with a separate `deliver_image` call.

## Collect partial results

Follow **API Key jobs** in the Skill entry. Read all final pages in input order. Report item failures without retrying generation.

- In each `items[].result`, `result.ok=true` means at least one validated original was published in `artifacts`. Check `result.apiDelivery` for provider count, published count, and safe issue codes. Success can be partial within an item.
- When delivery was requested, check `result.delivery.deliveryReady` and inspect `result.delivery.results` per image. Prefer each source's derivatives with `deliveryReady=true`. A `local_failed` item can still have useful originals. Keep them for **Results**, report delivery state, and recover only eligible local work.
- When `manifest.manifestReady=true`, retain `manifest.batchId`. A missing manifest does not reverse image publication.

Use `get_image_batch_manifest` with `batchId` to inspect a batch. It reads an immutable record and does not display images. To display a historical image from it, read by stable image ID and call `render_image_results`.
