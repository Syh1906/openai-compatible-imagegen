import assert from "node:assert/strict";
import test from "node:test";
import { createHash } from "node:crypto";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { withClient, artifact, PNG_BASE64, assertToolErrorCode } from "../support/mcp-tool-client.mjs";
import { resolveModelSelection, bindCanvasSelection } from "../../mcp/model-selection.mjs";
import { parseEditorDraft } from "../../mcp/editor-draft-contract.mjs";
import { runImageTask } from "../../mcp/image-runtime.mjs";
import { safeImageSizeError } from "../../mcp/image-size-contract.mjs";
import { resolveImageConfigBinding } from "../../mcp/config-resolution.mjs";

const config = { config_version: 2, active_profile: "a", providers: { p: { protocol: "openai-compatible", base_url: "https://example.test/v1" } }, models: {
  a: { provider: "p", model: "same", aliases: ["first"], capabilities: { edit: true } },
  b: { provider: "p", model: "same", capabilities: { edit: true } },
} };
const context = { apiRuntimeConfig: config, activeProfile: "a" };

test("published Nano Banana configuration binds its model alias on the API Key route", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "gemini-profile-"));
  try {
    const guide = await readFile(new URL("../../docs/guides/models.md", import.meta.url), "utf8");
    const example = guide.replaceAll("\r\n", "\n").split("## Nano Banana 3\n")[1].split("```json\n")[1].split("\n```")[0];
    const binding = await resolveImageConfigBinding({
      projectRoot: root, userHome: root,
      readConfigFile: async (_file, { required }) => required ? Buffer.from(example) : null,
    });
    assert.equal(binding.defaultAuthMode, "apikey");
    assert.equal(resolveModelSelection(binding, "banana3").modelProfileId, "google/banana3");
    assert.equal(binding.apiRuntimeConfig.providers.google.api_key_env, "GEMINI_API_KEY");
  } finally { await rm(root, { recursive: true }); }
});

test("Gemini tasks survive durable submission and deliver the complete image group", async () => {
  const parent = artifact("img_01J00000000000000000000000");
  const children = [1, 2, 3].map(index => artifact(`img_01J0000000000000000000000${index}`, [parent.id]));
  const tasks = [];
  await withClient({
    runTask: async (task) => {
      tasks.push(task);
      return { ok: true, artifacts: task.geminiTask === "decompose" ? children : children.slice(0, 1) };
    },
    readArtifact: async (id) => ({ metadata: children.find(item => item.id === id) ?? parent, data: PNG_BASE64 }),
  }, async (client) => {
    const split = await client.callTool({ name: "edit_image", arguments: {
      parentImageId: parent.id, prompt: "Separate the background, title and cup", geminiTask: "decompose",
    } });
    assert.deepEqual(split.structuredContent.artifacts.map(item => item.id), children.map(item => item.id));
    const upscale = await client.callTool({ name: "edit_image", arguments: {
      parentImageId: parent.id, resolution: "4K", geminiTask: "upscale",
    } });
    assert.equal(upscale.isError, undefined, JSON.stringify(upscale));
    assert.deepEqual(tasks.map(task => task.geminiTask), ["decompose", "upscale"]);
    assert.equal(tasks[1].prompt, undefined);
    assert.equal(tasks[1].output.resolution, "4K");
  });
});

test("canvas markup stays bound to the selected capable model and edit task", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "markup-binding-"));
  const nativeConfig = structuredClone(config);
  nativeConfig.models.a.capabilities.markup = true;
  const parent = artifact("img_01J00000000000000000000000");
  const child = artifact("img_01J00000000000000000000001", [parent.id]);
  const annotationId = "ann_01J00000000000000000000000";
  const receipt = { status: "bound", projectBindingId: `pbind_${"0".repeat(64)}`, distribution: "plugin", defaultAuthMode: "apikey", canvasSubmissionMode: "auto", apiKeyConfigured: true, chatgptRequirement: "codex_app_imagegen_handoff" };
  let saved, task;
  try {
    await withClient({
      projectContext: { bind: async () => receipt, require: async () => ({ apiRuntimeConfig: nativeConfig, activeProfile: "a", projectRoot: root, artifactRoot: root, bindingKey: "0".repeat(64), effectiveConfigSha256: "0".repeat(64), effectiveConfigJson: JSON.stringify(nativeConfig) }) },
      runTask: async (value) => { task = value; return { ok: true, artifacts: [child] }; },
      readArtifact: async (id) => ({ metadata: id === parent.id ? parent : child, data: PNG_BASE64 }),
      saveAnnotations: async (value) => { saved = value; return { id: annotationId, imageId: parent.id, itemCount: 1, previewMimeType: "image/svg+xml", hasMask: false, hasMarkup: true, maskMimeType: null, maskPolicy: null }; },
      readAnnotation: async () => ({ id: annotationId, imageId: parent.id, markupPath: path.join(root, "markup.png") }),
    }, async (client) => {
      const arguments_ = { parentImageId: parent.id, items: [{ id: "rect", type: "rectangle", x: 0.1, y: 0.1, width: 0.2, height: 0.2 }], sourcePrompt: "blue", modelSelection: { authMode: "apikey", modelProfileId: "a" }, markupPngBase64: "cG5n" };
      const prepared = await client.callTool({ name: "prepare_image_edit_submission", arguments: arguments_ });
      assert.equal(prepared.isError, undefined, JSON.stringify(prepared));
      assert.equal(saved.markupPngBase64, "cG5n");
      const edited = await client.callTool({ name: "edit_image", arguments: { parentImageId: parent.id, submissionId: prepared.structuredContent.submission.id, annotationId, prompt: "blue" } });
      assert.equal(edited.isError, undefined, JSON.stringify(edited));
      assert.equal(task.markup, true);
      assert.equal(task.annotationId, annotationId);
      assert.equal(task.mask, undefined);
      const rejected = await client.callTool({ name: "prepare_image_edit_submission", arguments: { ...arguments_, modelSelection: { authMode: "apikey", modelProfileId: "b" } } });
      assertToolErrorCode(rejected, "unsupported_capability");
    });
  } finally { await rm(root, { recursive: true, force: true }); }
});

test("size diagnostics reject untrusted fields and never reuse provider error messages", () => {
  const valid = { size: "3072x704", constraint: "max_aspect_ratio", limit: 3 };
  for (const details of [{ ...valid, size: "private value" }, { ...valid, limit: "private value" },
    { ...valid, secret: "private value" }, { size: "1024x1024", constraint: "allowed_sizes", limit: ["private value"] }]) {
    assert.equal(safeImageSizeError({ code: "image_size_unsupported", details, message: "private value" }), undefined);
  }
  const safe = safeImageSizeError({ code: "image_size_unsupported", details: valid, message: "private value" });
  assert.equal(JSON.stringify(safe).includes("private value"), false);
});

test("MCP lists real Python catalogs with empty limits and native output defaults", async () => {
  for (const native of [false, true]) {
    const defaults = native ? { aspect_ratio: "16:9", resolution: "2K" } : { size: "1024x1024" };
    const limits = native ? { max_input_images: 3 } : {};
    const effectiveConfigJson = JSON.stringify({
      config_version: native ? 2 : 1,
      active_profile: "primary/gpt-image-2",
      ...(native ? {} : { defaults }),
      providers: { primary: { protocol: native ? "xai-images" : "openai-compatible", base_url: "https://example.test/v1", api_key: "fixture-key" } },
      models: { "primary/gpt-image-2": { provider: "primary", model: native ? "grok-imagine-image-2.0" : "gpt-image-2", capabilities: { generate: true, edit: true }, ...(native ? { defaults, limits } : {}) } },
    });
    await withClient({
      runTask: (task, runtimeContext) => runImageTask(task, {
        ...runtimeContext, effectiveConfigJson,
        effectiveConfigSha256: createHash("sha256").update(effectiveConfigJson).digest("hex"),
      }),
    }, async (client) => {
      const result = await client.callTool({ name: "list_image_models", arguments: {} });
      assert.equal(result.isError, undefined, JSON.stringify(result.content));
      assert.equal(result.structuredContent.models.length, 1);
      const model = result.structuredContent.models[0];
      assert.deepEqual(model.limits, limits);
      for (const [key, value] of Object.entries(defaults)) assert.equal(model.defaults[key], value);
      assert.equal(model.protocol, native ? "xai-images" : "openai-compatible");
    });
  }
});

test("durable jobs retain distinct native refusal and empty-output errors without retrying", async () => {
  for (const code of ["image_content_blocked", "image_response_empty", "image_response_incomplete", "image_response_invalid_mime"]) {
    let calls = 0;
    await withClient({ runTask: async () => { calls += 1; return { ok: false, error: { code, message: "private provider detail" } }; } }, async (client) => {
      const result = await client.callTool({ name: "generate_image", arguments: { prompt: "cube" } });
      assertToolErrorCode(result, code);
      assert.equal(calls, 1);
      assert.equal(JSON.stringify(result).includes("private provider detail"), false);
    });
  }
});

test("size limits reach the catalog and durable errors retain only numeric constraint details", async () => {
  const limits = { output_size: { multiple_of: 16, max_aspect_ratio: 3 } };
  const details = { size: "3072x704", constraint: "max_aspect_ratio", limit: 3 };
  const effectiveConfigJson = JSON.stringify({ config_version: 1, active_profile: "primary/gpt-image-2",
    providers: { primary: { protocol: "openai-compatible", base_url: "https://example.test/v1" } },
    models: { "primary/gpt-image-2": { provider: "primary", model: "gpt-image-2", limits } } });
  let calls = 0;
  await withClient({ runTask: (task, runtimeContext) => {
    if (task.operation === "list_models") return runImageTask(task, { ...runtimeContext, effectiveConfigJson,
      effectiveConfigSha256: createHash("sha256").update(effectiveConfigJson).digest("hex") });
    calls += 1;
    return { ok: false, error: { code: "image_size_unsupported", message: "private provider detail", details } };
  } }, async (client) => {
    const catalog = await client.callTool({ name: "list_image_models", arguments: {} });
    assert.equal(catalog.isError, undefined, JSON.stringify(catalog.content));
    assert.deepEqual(catalog.structuredContent.models[0].limits, limits);
    const generated = await client.callTool({ name: "generate_image", arguments: { prompt: "cube", size: details.size } });
    assertToolErrorCode(generated, "image_size_unsupported");
    assert.match(generated.content[0].text, /3072x704.*4\.36.*3/);
    assert.equal(JSON.stringify(generated).includes("private provider detail"), false);
    assert.equal(calls, 1);
    const batch = await client.callTool({ name: "batch_images", arguments: { items: [
      { requestId: "wide", operation: "generate", prompt: "cube", size: details.size },
    ] } });
    assert.deepEqual(batch.structuredContent.results[0].error.details, details);
    assert.match(batch.structuredContent.results[0].error.message, /4\.36/);
  });
});

test("selection resolves exact profiles and aliases without guessing ambiguous model IDs", () => {
  assert.equal(resolveModelSelection(context, "first").modelProfileId, "a");
  assert.equal(resolveModelSelection(context, "b").modelProfileId, "b");
  assert.throws(() => resolveModelSelection(context, "same"), /ambiguous/);
  assert.throws(() => resolveModelSelection(context, "missing"), /configured/);
});

test("canvas freezes API selection and rejects overrides or changed profile config", () => {
  const selection = resolveModelSelection(context, "b");
  const request = bindCanvasSelection(context, { prompt: "edit" }, { authMode: "apikey", ...selection, parameters: { seed: 7 } });
  assert.equal(request.modelProfileId, "b");
  assert.deepEqual(request.parameters, { seed: 7 });
  assert.throws(() => bindCanvasSelection(context, { modelProfileId: "a" }, { authMode: "apikey", ...selection }), /match/);
  assert.throws(() => bindCanvasSelection(context, {}, { authMode: "chatgpt" }), /ChatGPT/);
  assert.throws(() => bindCanvasSelection(context, { quality: "high" }, { authMode: "apikey", ...selection, output: { quality: "low" } }), /match/);
  const changed = structuredClone(context);
  changed.apiRuntimeConfig.models.b.model = "new-model";
  assert.throws(() => bindCanvasSelection(changed, {}, { authMode: "apikey", ...selection }), /changed/);
});

test("model-only drafts survive without manufacturing an edit intent", () => {
  assert.deepEqual(parseEditorDraft({ annotations: [], prompt: "", modelSelection: { authMode: "apikey", modelProfileId: "b" } })?.modelSelection,
    { authMode: "apikey", modelProfileId: "b" });
  assert.equal(parseEditorDraft({ annotations: [], prompt: "" }), null);
});

test("MCP preparation binds a non-default profile through the durable edit job", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "model-binding-"));
  const parent = artifact("img_01J00000000000000000000000");
  const child = artifact("img_01J00000000000000000000001", [parent.id]);
  const calls = [];
  const receipt = { status: "bound", projectBindingId: `pbind_${"0".repeat(64)}`, distribution: "plugin", defaultAuthMode: "apikey", canvasSubmissionMode: "auto", apiKeyConfigured: true, chatgptRequirement: "codex_app_imagegen_handoff" };
  try {
    await withClient({
      projectContext: { bind: async () => receipt, require: async () => ({ ...context, projectRoot: root, artifactRoot: root, bindingKey: "0".repeat(64), effectiveConfigSha256: "0".repeat(64), effectiveConfigJson: JSON.stringify(config) }) },
      runTask: async (task) => { calls.push(task); return { ok: true, artifacts: [child] }; },
      readArtifact: async (id) => ({ metadata: id === parent.id ? parent : child, data: PNG_BASE64 }),
    }, async (client) => {
      const prepared = await client.callTool({ name: "prepare_image_edit_submission", arguments: { parentImageId: parent.id, items: [], sourcePrompt: "blue", modelSelection: { authMode: "apikey", modelProfileId: "b", parameters: { seed: 7 } } } });
      assert.equal(prepared.isError, undefined);
      const submissionId = prepared.structuredContent.submission.id;
      const mismatch = await client.callTool({ name: "edit_image", arguments: { parentImageId: parent.id, submissionId, prompt: "blue", modelProfileId: "a" } });
      assertToolErrorCode(mismatch, "edit_submission_mismatch");
      assert.equal(calls.length, 0);
      const edited = await client.callTool({ name: "edit_image", arguments: { parentImageId: parent.id, submissionId, prompt: "blue" } });
      assert.equal(edited.isError, undefined);
      assert.equal(calls[0].modelProfileId, "b");
      assert.deepEqual(calls[0].output.parameters, { seed: 7 });
    });
  } finally { await rm(root, { recursive: true, force: true }); }
});
