import base64
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "support"))
from python_fixtures import load_imagegen, make_png


class GeminiImageTasks(unittest.TestCase):
    def setUp(self):
        self.runtime = load_imagegen()
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = self.root / "images"
        self.repo = self.runtime.ArtifactRepository(self.root, self.data)
        self.png = make_png(32, 32, 0)
        self.parent = self.repo.store_local_image(self.png, "image/png").metadata["id"]
        self.cfg = self.runtime.Config(
            base_url="https://example.test/v1beta", api_key="fixture", api_key_source="fixture",
            model="gemini-nano-banana-3", config_version=2, defaults={}, postprocess={},
            capabilities={"edit": True, "generate": True, "multi_reference": True, "mask": True},
        )

    def call(self, protocol, mode, outputs, *, generate=False, options=None, extra=None, success=True):
        content = []
        for mime, raw in outputs:
            encoded = base64.b64encode(raw).decode()
            content.append({"type": "image", "mime_type": mime, "data": encoded} if protocol == "gemini-interactions"
                           else {"inlineData": {"mimeType": mime, "data": encoded}})
        response = ({"status": "completed", "steps": [{"type": "model_output", "content": content}]}
                    if protocol == "gemini-interactions" else {"candidates": [{"content": {"parts": content}}]})
        task = dict(operation="generate" if generate else "edit", modelProfileId=self.cfg.profile_id,
                    inputArtifactIds=[] if generate else [self.parent], output=options or {})
        if mode:
            task["geminiTask"] = mode
        if mode != "upscale":
            task["prompt"] = "Decompose the poster into its background, title and illustration."
        task.update(extra or {})
        with patch.object(self.runtime.image_transport, "request_json", return_value=response) as send:
            result = self.runtime.run_machine_task(task, self.root, self.data, replace(self.cfg, protocol=protocol))
        self.assertEqual(result["ok"], success, result)
        send.assert_called_once()
        return send.call_args.kwargs["payload"], result.get("artifacts", [])

    def test_documented_profiles_request_native_alpha(self):
        examples = []
        for guide in ("models.md", "models.zh-CN.md"):
            section = (ROOT / "docs" / "guides" / guide).read_text(encoding="utf-8").split("## Nano Banana 3\n")[1]
            examples.append(json.loads(section.split("```json\n", 1)[1].split("\n```", 1)[0]))
        self.assertEqual(*examples)
        raw = examples[0]
        profile = raw["active_profile"]
        for protocol in ("gemini-interactions", "gemini-generate-content"):
            raw["providers"]["google"]["protocol"] = protocol
            with patch.dict(os.environ, {"GEMINI_API_KEY": "offline-fixture"}):
                self.cfg = self.runtime.parse_plugin_config(raw, require_api_key=True, model_profile_id=profile)
            self.assertEqual(self.cfg.base_url, "https://generativelanguage.googleapis.com/v1beta")
            self.assertEqual(self.cfg.model, "gemini-nano-banana-3")
            payload, artifacts = self.call(protocol, None, [("image/png", self.png)], generate=True,
                                          extra={"transparency": {"route": "native-alpha"}})
            if protocol == "gemini-interactions":
                self.assertEqual(payload["response_format"], {"type": "image", "background": "transparent", "mime_type": "image/png"})
            else:
                self.assertEqual(payload["generationConfig"]["imageConfig"]["background"], "TRANSPARENT")
                self.assertEqual(payload["generationConfig"]["responseFormat"]["image"]["mimeType"], "IMAGE_PNG")
            self.assertEqual(artifacts[0]["parameters"]["transparency"]["native_parameter"], "sent")

    def test_incomplete_set_publishes_no_new_originals(self):
        before = set((self.data / "artifacts").iterdir())
        for task, outputs in [("decompose", [("image/png", self.png)] * 2),
                              ("svg_layering", [("image/png", self.png)] * 2),
                              ("decompose", [("image/png", self.png)] * 2 + [("image/png", make_png(5, 5))])]:
            self.call("gemini-interactions", task, outputs, success=False)
            self.assertEqual(set((self.data / "artifacts").iterdir()), before)

    def test_multi_image_upscale_preserves_each_parent(self):
        second = self.repo.store_local_image(make_png(18, 20), "image/png").metadata["id"]
        parents = [self.parent, second]
        body, images = self.call("gemini-generate-content", "upscale", [("image/png", self.png)] * 2,
                                 extra={"inputArtifactIds": parents}, options={"resolution": "4K"})
        self.assertEqual(len(body["contents"][0]["parts"]), 2)
        self.assertEqual([item["parentIds"] for item in images], [[parent] for parent in parents])

    def test_upscale_invalid_inputs_fail_before_transport(self):
        task = dict(operation="edit", modelProfileId=self.cfg.profile_id, geminiTask="upscale",
                    inputArtifactIds=[self.parent])
        cfg = replace(self.cfg, protocol="gemini-interactions")
        for fields in ({"prompt": "Sharpen"}, {"output": {"aspectRatio": "1:1"}},
                       {"output": {"resolution": "8K"}}, {"output": {"resolution": "1K"}}, {"output": {"count": 2}}):
            with self.subTest(fields=fields), patch.object(self.runtime.image_transport, "request_json") as send:
                result = self.runtime.run_machine_task({**task, **fields}, self.root, self.data, cfg)
                self.assertEqual(result["error"]["code"], "invalid_task")
                send.assert_not_called()

    def test_native_upscale_resolution_checks_the_source(self):
        for protocol, parameters in [
            ("gemini-interactions", {"response_format": {"image_size": "8K"}}),
            ("gemini-generate-content", {"generationConfig": {"imageConfig": {"imageSize": "8K"}}}),
        ]:
            cfg = replace(self.cfg, protocol=protocol, parameters=parameters)
            task = dict(operation="edit", modelProfileId=cfg.profile_id, geminiTask="upscale", inputArtifactIds=[self.parent])
            with self.subTest(protocol=protocol), patch.object(self.runtime.image_transport, "request_json") as send:
                result = self.runtime.run_machine_task(task, self.root, self.data, cfg)
                self.assertEqual(result["error"]["code"], "invalid_task")
                send.assert_not_called()

    def test_alpha_retry_omits_native_profile_background_and_preserves_other_fields(self):
        for interactions in (True, False):
            protocol = "gemini-interactions" if interactions else "gemini-generate-content"
            native = ({"response_format": {"background": "transparent", "aspect_ratio": "1:1"}} if interactions else
                      {"generationConfig": {"imageConfig": {"background": "TRANSPARENT", "aspectRatio": "1:1"}}})
            cfg = replace(self.cfg, protocol=protocol, parameters=native, transparency=self.runtime.TransparencyPolicy(
                default_route="native-alpha", native=self.runtime.NativeTransparencyPolicy(enabled=True)))
            task = dict(operation="generate", modelProfileId=cfg.profile_id, prompt="a cup", transparency={"route": "native-alpha"})
            rejected = self.runtime.ProviderRequestError("background transparent unsupported", status_code=400)
            with self.subTest(protocol=protocol), patch.object(self.runtime.image_transport, "request_json", side_effect=rejected) as send:
                result = self.runtime.run_machine_task(task, self.root, self.data, cfg)
                self.assertFalse(result["ok"])
                self.assertEqual(send.call_count, 2)
                bodies = [call.kwargs["payload"] for call in send.call_args_list]
                settings = [(body["response_format"] if interactions else body["generationConfig"]["imageConfig"]) for body in bodies]
                self.assertIn("background", settings[0])
                self.assertNotIn("background", settings[1])
                self.assertEqual(settings[1]["aspect_ratio" if interactions else "aspectRatio"], "1:1")

    def test_png_above_alpha_inspection_budget_is_not_reported_opaque(self):
        with patch("scripts.mask_policy.MAX_PNG_PIXELS", 1):
            self.assertIsNone(self.runtime.image_has_alpha(self.png))

    def test_official_requests_and_grouped_originals(self):
        plate = base64.b64encode(self.png)
        svg = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
               b'<image width="32" height="32" href="data:image/png;base64,' + plate +
               b'"/><g><text>Title</text></g></svg>')
        for protocol in ("gemini-interactions", "gemini-generate-content"):
            interactions = protocol == "gemini-interactions"
            with self.subTest(protocol=protocol, mode="decompose"):
                body, layers = self.call(protocol, "decompose", [("image/png", self.png)] * 3)
                self.assertEqual([layer["parameters"]["layerIndex"] for layer in layers], [0, 1, 2])
                self.assertTrue(all(layer["parentIds"] == [self.parent] for layer in layers))
            with self.subTest(protocol=protocol, mode="svg_layering"):
                body, pair = self.call(protocol, "svg_layering", [("image/svg+xml", svg), ("image/png", self.png)], generate=True)
                config = body["generation_config"]["image_config"] if interactions else body["generationConfig"]["imageConfig"]
                self.assertEqual(config["task"], "svg_layering" if interactions else "SVG_LAYERING")
                self.assertEqual([self.repo.get_artifact(item["id"]).image_bytes for item in pair], [svg, self.png])
                body, pair = self.call(protocol, None, [("image/svg+xml", svg), ("image/png", self.png)],
                                       generate=True, options={"format": "svg"})
                self.assertEqual(pair[0]["parameters"]["geminiTask"], "svg_layering")
            with self.subTest(protocol=protocol, mode="upscale"):
                body, images = self.call(protocol, "upscale", [("image/png", self.png)], options={"resolution": "4K"})
                parts = body["input"] if interactions else body["contents"][0]["parts"]
                self.assertEqual(len(parts), 1)
                self.assertNotIn("text", parts[0])
                if interactions:
                    self.assertEqual(body["generation_config"]["image_config"], {"task": "upscale"})
                    self.assertEqual(body["response_format"]["image_size"], "4K")
                else:
                    self.assertEqual(body["generationConfig"]["imageConfig"], {"task": "UPSCALE", "imageSize": "4K"})
                    self.assertEqual(body["generationConfig"]["responseModalities"], ["IMAGE"])
                self.assertEqual(images[0]["parentIds"], [self.parent])
