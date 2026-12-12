# Canvas edits and lifecycle

When the user wants to inspect or annotate an image, use **Open canvas** on its result card. Do not proactively call `open_image_editor` after a concrete result is already displayed. That tool is reserved for the result widget.

## Submit a canvas edit

On an explicit canvas submission, the widget calls `prepare_image_edit_submission` once to save annotations and obtain a server-issued `submissionId`. Never call it for unsubmitted annotations. `save_image_annotations` is not part of this atomic path.

Read the submitted `authMode` and `modelSelection` as part of the frozen edit intent. For API Key edits, pass its `modelProfileId` and `parameters` unchanged with the submission ID. The server verifies the selected configuration fingerprint and rejects mismatches. Do not reuse an old submission to change models. If the user changes the choice, prepare a new user-confirmed canvas revision. ChatGPT submissions contain no API parameter table and continue through the existing host handoff. Never route them to an API provider solely because a model profile is configured.

On a canvas submission message, read the latest model context fields `projectBindingId`, `submissionId`, `imageId`, `annotationId`, `prompt`, `annotationCount`, `intents`, and `requestText`. When the task contains multiple canvas contexts, use the newest `submissionId` associated with the current user message and never merge earlier submissions. Stop if the image ID, `submissionId`, or edit intent is missing. Never guess an ID or switch to `generate_image` or another route.

Do not call `prepare_image_edit_submission` or `save_image_annotations` again. Combine the annotation preview, per-region instructions, and additional request into one prompt describing the complete target image. Include mask annotations in that request. Submit once using the frozen route and a fresh `submissionKey`.

- For the API Key route, pass `projectBindingId` unchanged to `edit_image`, pass `submissionId` unchanged as `edit_image.submissionId`, and pass `imageId` as `edit_image.parentImageId`.
- For the ChatGPT route, call `prepare_host_image_import` with `route: "chatgpt"`, `intent: "edit"`, `parentImageId: imageId`, `annotationId` (including `null`), and `submissionId`, plus a fresh `submissionKey`, then use the returned clean parent image with the current edit intent for the host image generation call.

For API Key edits, MCP sends the dedicated mask parameter only when the selected model profile declares `capabilities.mask: true`. Otherwise it sends the normal edit with the same annotation and submission relationship. The ChatGPT route receives the semantic annotations and clean parent image as separate model-visible inputs.

For protected content, name what must remain and what lighting or shading may adapt naturally to the scene. Treat adherence to marked regions as model-dependent. Relay only the user's target. Never author, append, or override `MASK_GUARD_V2_BY_STRATEGY`.

For API canvas edits with `capabilities.markup: true`, ordinary annotations are rasterized into a separate transparent PNG at the parent dimensions and uploaded as `markup`. Existing mask submissions continue to use the mask path and never send markup simultaneously. Preserve the prepared `submissionId` and `annotationId`. Do not flatten the layer into the parent or pass markup through generic `parameters`. Existing profiles without the explicit capability retain semantic annotations.

After the selected edit route succeeds, collect the child image ID and parent-child version relationship. Follow **Results** for intermediate previews and final delivery in the current conversation. The new result retains its **Open canvas** entry.

## Canvas lifecycle

Treat the `editorSessionId` returned by `open_image_editor` as the active canvas session for this task.

- Call `destroy_image_editor` when the user explicitly asks to destroy the canvas.
- Call it when the task has clearly moved to another objective and the current image will no longer be viewed, annotated, or edited.
- Do not destroy the canvas when the user only hides or closes the side panel, discusses another topic temporarily, waits for another generation, or may continue working on the image.
- Never guess an unknown active `editorSessionId` or call the destroy tool without it.

The canvas **Destroy canvas** button and `destroy_image_editor` share one lifecycle. Destruction ends all active canvas sessions for that image within the current project binding and permanently removes its reopen entry for that binding. The state survives MCP process restarts. Other project bindings are unaffected, and image artifacts and version relationships remain. After destruction, do not call `open_image_editor` or `render_image_results` for the same image to restore the entry.
