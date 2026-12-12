# Conversation edits and local files

## Choose the parent

Use the stable ID of the image the user selected. Preserve the original. If the user points to an existing project file, import it first. Never replace an edit with a fresh generation or invent a canvas submission.

For an existing project image, call `import_local_image` with its project-relative `sourcePath` (forward slashes). It returns `artifact.id`, preserves the original bytes, and creates an independent immutable artifact without a provider request. Import works with either configured authentication route.

Only PNG, JPEG, and WebP imports can be edited. GIF and static SVG imports support preview and original export only.

## Submit the edit

- For API Key edits, check that the selected profile supports `edit` and, if needed, `multi_reference`. Atlas does not support edits. Import additional local references separately and pass their IDs in `referenceImageIds`.
- Use `parentImageId` and the complete edit prompt except for direct Gemini upscaling, which omits the prompt. Submit an independent batch edit as an item in `batch_images`. For an individual API Key edit, call `edit_image` once with a fresh `submissionKey`. Follow **API Key jobs** in the Skill entry.
- For ChatGPT conversation edits, use `prepare_host_image_import` with `intent: "edit"`, `parentImageId`, the complete prompt, and a fresh `submissionKey`. Omit `submissionId` and `annotationId`. Use the clean parent returned by preparation and follow **ChatGPT handoff**. Never use `edit_image` on this route.
- Keep the child ID and parent relationship for **Results**. Show an imported reference only for inspection, comparison, or opening its canvas. Use `import_local_image` for existing files even when the selected route is ChatGPT.

## Export a file

When another skill or script needs a file, call `export_image_artifact` with the selected stable `imageId` and a project-relative `destinationPath`, such as `decoded/idle.png`. Use the returned relative path under the bound project root for subsequent local processing. Export copies the original bytes, creates missing parent directories, and returns byte length and SHA-256. It never overwrites files or transcodes formats. Match the filename extension to the artifact MIME type. Export the selected successful delivery derivative when the workflow needs a resized or transparent result.

## Path and format limits

Both paths must stay inside the bound project and outside its artifact repository. Absolute paths, traversal, symbolic links, junctions, and other reparse points are rejected. Imports are limited to 64 MiB and 100 million pixels. Static SVG has an additional 16 MiB limit. For files outside the project, explain this boundary instead of scanning or switching entry points. Do not use exported files to overwrite managed artifact storage. Import/export do not replace the required result rendering after generation, editing, or delivery.
