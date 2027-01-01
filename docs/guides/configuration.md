# Configuration

> Parent: [User guides](./README.md)

Language: [简体中文](./configuration.zh-CN.md)

Configure only the package you installed. The Standalone Skill and Codex Plugin do not scan, merge, or fall back to each other's configuration.

For multiple providers, native xAI/Gemini protocols, aliases, and per-edit canvas parameters, see [v2 model configuration](./models.md). Existing single-provider and v1 configurations remain compatible; ChatGPT does not require API model configuration.

## Configure the Standalone Skill

The Standalone Skill reads `auth.json` from its installed directory.

1. Run the setup wizard from the installed Skill with the command for the current platform.

Windows PowerShell:

```powershell
python "C:/path/to/openai-compatible-imagegen/scripts/quick-init.py"
```

macOS or Linux shell:

```bash
python3 "/absolute/path/to/openai-compatible-imagegen/scripts/quick-init.py"
```

2. Or copy `examples/auth.example.json` to `<skill-root>/auth.json` and set:

| Field | Purpose |
| --- | --- |
| `protocol` | Explicit protocol; see [supported protocols](./models.md) |
| `base_url` | Base URL for the selected image service |
| `model` | Provider-specific image model ID; any non-empty ID accepted |
| `api_key_env` | Preferred environment variable containing the credential |
| `api_key` | Optional local plaintext credential when explicitly chosen |

For the OpenAI-compatible protocol, optional request fields are sent only when the request explicitly supplies them or the configured defaults contain them. A provider's published request schema should determine which optional defaults you set.

3. Inspect the redacted effective configuration with the same platform mapping.

Windows PowerShell:

```powershell
python "C:/path/to/openai-compatible-imagegen/scripts/imagegen.py" info
```

macOS or Linux shell:

```bash
python3 "/absolute/path/to/openai-compatible-imagegen/scripts/imagegen.py" info
```

Command flags override `auth.json` defaults. Per-row JSONL fields override shared batch flags.

### Configure a provider proxy

Leave `proxy` absent to keep the environment proxy behavior. To route this provider through a specific HTTP proxy and port, add this object to `auth.json`:

```json
{
  "proxy": {
    "url": "http://127.0.0.1:7890"
  }
}
```

The configured proxy handles generation requests, edit requests, and provider-returned image URL downloads. `proxy.url` must be a complete `http://` or `https://` URL with a host; an explicit port must be valid. SOCKS URLs, credentials, paths, queries, fragments, and control characters are rejected.

`url_download.proxy_mode` defaults to `environment`. In that mode, downloads use `proxy.url` when configured and otherwise use the environment proxy. If provider-returned image URLs repeatedly fail with TLS EOF, approve one direct download with `--allow-direct-url-download`. Set the persistent mode to `direct` only after approving that provider's URL route. Direct mode overrides the configured proxy only for returned image downloads; generation and edit requests continue through `proxy.url`.

A failed configured proxy request stops with its original network error. The runtime does not retry through the environment proxy or a direct connection, and it does not expose the proxy URL in the redacted configuration summary or public error details.

## Configure the Codex Plugin

The Plugin reads these fixed paths:

| Scope | Path | Required |
| --- | --- | --- |
| User baseline | `~/.codex/openai-compatible-imagegen/config.json` | Yes |
| Project overrides | `<project>/.codex/openai-compatible-imagegen/config.json` | No |

Start in the conversation, for example: “Configure OpenAI-Compatible Images for this project using the ChatGPT route.” For API Key, provide the service URL, model ID, and credential environment variable name, without sending the key value in chat. Codex creates missing configuration, preserves existing settings, and returns a redacted summary.

For manual setup, use `skills/openai-compatible-imagegen/references/config.example.json` in the installed Plugin. Its proxy is an example; remove `proxy` to retain environment proxy behavior.

An API Key user baseline declares the active profile, provider, provider-specific model ID, authentication, defaults, transparency policy, resource limits, and storage. A ChatGPT-only baseline may omit the active profile, providers, and models. Prefer an environment variable for API credentials.

Set `auth_mode` to choose the default image route:

```json
{
  "config_version": 1,
  "auth_mode": "chatgpt",
  "defaults": { "size": "1536x1024", "quality": "auto", "output_format": "png" },
  "postprocess": { "enabled": true },
  "storage": { "output_directory": "output/imagegen" }
}
```

Use `"apikey"` for the configured image API provider, or `"chatgpt"` for host generation, conversation edits, and semantic canvas edits through the Codex App. ChatGPT projects may omit provider and model fields. Both routes accept canvas mask annotations as edit guidance. API Key editing requires a model that supports edits; Atlas supports generation only. A dedicated mask parameter is used when the selected API model declares that capability; otherwise marked regions remain semantic guidance. The selected image model determines how closely the result follows the guidance. API Key projects can also request batches and multiple candidates. You select the route; it is not changed automatically without your authorization when a route is unavailable.

Conversation edits save a new version linked to the original without requiring a canvas submission ID. Canvas edits still validate the parent, annotation, and submission revision. Parameter errors, submission conflicts, and local import failures do not establish host model failure; existing image output is recovered locally. Changing routes requires your authorization and does not change default configuration. Reconcile unknown request outcomes before proceeding; do not regenerate them.

To route one Plugin provider through a specific proxy, add `proxy` to that provider in the user baseline:

```json
{
  "providers": {
    "primary": {
      "proxy": {
        "url": "http://127.0.0.1:7890"
      }
    }
  }
}
```

The same proxy validation and request routing apply to both packages. Plugin project configuration cannot declare or override `proxy`. After changing a user-level proxy, bind the project again so the runtime uses the new configuration digest. Configuration inspection reports only whether a proxy is configured, not its URL.

The project file may override only:

- `defaults.size`
- `defaults.quality`
- `defaults.output_format`
- `storage.output_directory`

The project file cannot replace the active profile, provider, model, endpoint, proxy, authentication source, credential environment variable, timeout, concurrency, or route permissions. A rejected override stops before a network request.

### Choose how canvas edits enter the conversation

Add `canvas_submission_mode` at the top level of the user configuration to control what happens after submitting an edit from the canvas. It supports v1 and v2 and applies to both API Key and ChatGPT routes. Project configuration cannot override it.

| Value | Behavior |
| --- | --- |
| `auto` (default when omitted) | Preserve the existing order: send directly when the host supports image/text messages and structured context; otherwise use deferred submission when full image/text context is supported. |
| `composer` | Stage image, text, and edit context for your next chat message. The Plugin does not send a message. How the composer displays that content depends on the host. |
| `message` | Send the image and edit request directly to the conversation. |

For example, add this field to your existing user configuration:

```json
{
  "canvas_submission_mode": "composer"
}
```

This is a configuration fragment; keep your existing fields. You can also ask Codex to set the canvas submission mode to `composer` so you can add instructions before sending. Rebind the project and reopen the canvas after changing it. An unsupported explicit mode stops with an explanation rather than switching modes. Set `auto` to restore automatic selection.

### Check and change configuration

For flat Standalone and v1 configurations, the OpenAI-compatible route accepts `auto`, `low`, `medium`, `high`, `xhigh`, and `max` for `defaults.quality` and explicit request quality. The official GPT Image 2.5 [Sunburst](https://developers.openai.com/api/docs/models/gpt-image-2.5-sunburst) and [Flare](https://developers.openai.com/api/docs/models/gpt-image-2.5-flare) references list the last two levels; availability through a third-party service depends on that service. Older models may reject them. v2 profiles can declare other provider-supported quality values. Atlas retains `low`, `medium`, and `high`. Unsupported requests do not automatically change quality or models.

To use an available GPT Image 2.5 model, set the Standalone `model` or the Plugin's `models[active_profile].model` to the exact ID supplied by your provider, such as `gpt-image-2.5-sunburst` or `gpt-image-2.5-flare`. A profile ID is a local configuration key and does not need to match the actual model ID. Rebind the Plugin project after changes. These settings apply to API Key requests; they do not select the model or quality used by ChatGPT host generation.

After initialization, API Key users set the variable named by `api_key_env` in the environment used to launch Codex; ChatGPT needs no API credential. Ask Codex to check the configuration with `inspect_image_config` and bind this project. To change settings, describe the new values; Codex applies them with `update_image_config` and refreshes the project binding. A new task is not required.

Configuration tools never return keys. Writes protect user and project configuration directories with a `.gitignore` containing only `*`, without changing the project root ignore file. Local plaintext credentials can be stored only in user configuration when explicitly chosen.

`storage.output_directory` is a relative directory inside the project. The default is `output/imagegen/`. Project binding creates or verifies a `.gitignore` containing only `*` in the resolved output directory, so images, prompts, annotations, and metadata remain local. An incompatible ignore rule stops binding without being overwritten. Absolute paths, project-root output, outside paths, files, symbolic links, junctions, and other reparse points are rejected.

## Configure MuAPI

MuAPI provides an OpenAI-compatible image-generation endpoint. Configure it with the `openai-compatible` protocol and stop `base_url` at `/v1`; the runtime appends `/images/generations`. The example below uses the `flux-schnell` model and declares the route as generation-only because this integration does not provide image edits, masks, or multi-reference inputs.

A Standalone `auth.json` can use:

```json
{
  "protocol": "openai-compatible",
  "base_url": "https://api.muapi.ai/v1",
  "api_key_env": "MUAPI_API_KEY",
  "model": "flux-schnell",
  "capabilities": {
    "generate": true,
    "edit": false,
    "mask": false,
    "multi_reference": false
  },
  "defaults": {
    "size": "1024x1024"
  }
}
```

For the Codex Plugin, configure the same endpoint in the user baseline:

```json
{
  "config_version": 1,
  "auth_mode": "apikey",
  "active_profile": "primary/flux-schnell",
  "providers": {
    "primary": {
      "protocol": "openai-compatible",
      "base_url": "https://api.muapi.ai/v1",
      "api_key_env": "MUAPI_API_KEY"
    }
  },
  "models": {
    "primary/flux-schnell": {
      "provider": "primary",
      "model": "flux-schnell",
      "capabilities": {
        "generate": true,
        "edit": false,
        "mask": false,
        "multi_reference": false
      }
    }
  },
  "defaults": { "size": "1024x1024" },
  "postprocess": { "enabled": true },
  "transparency": { "default_route": "chroma-matting" },
  "storage": { "output_directory": "output/imagegen" }
}
```

Set `MUAPI_API_KEY` in the environment before generation. The MuAPI OpenAI-compatible contract documents `model`, `prompt`, `n`, and `size`; leave `quality` and `output_format` absent unless the provider publishes support for them. The image route returns provider-generated image URLs; the runtime downloads those URLs without forwarding the API key. Use the local transparency route when transparent output is needed. See the [MuAPI image API](https://muapi.ai/ai-image-api) and [OpenAI-compatible endpoint reference](https://muapi.ai/docs/openai-compatible) for current endpoint and model details.

## Configure Atlas Cloud

Atlas Cloud is an optional API Key provider for text-to-image generation. A Standalone `auth.json` can use:

```json
{
  "protocol": "atlas",
  "base_url": "https://api.atlascloud.ai",
  "api_key_env": "ATLASCLOUD_API_KEY",
  "model": "openai/gpt-image-2/text-to-image",
  "capabilities": {
    "generate": true,
    "edit": false,
    "mask": false,
    "multi_reference": false
  },
  "defaults": {
    "size": "1024x1024",
    "quality": "medium",
    "output_format": "png"
  }
}
```

For the Codex Plugin, configure the same provider and model in the user baseline:

```json
{
  "config_version": 1,
  "auth_mode": "apikey",
  "active_profile": "primary/gpt-image-2",
  "providers": {
    "primary": {
      "protocol": "atlas",
      "base_url": "https://api.atlascloud.ai",
      "api_key_env": "ATLASCLOUD_API_KEY"
    }
  },
  "models": {
    "primary/gpt-image-2": {
      "provider": "primary",
      "model": "openai/gpt-image-2/text-to-image",
      "capabilities": {
        "generate": true,
        "edit": false,
        "mask": false,
        "multi_reference": false
      }
    }
  },
  "defaults": { "size": "1024x1024", "quality": "medium", "output_format": "png" },
  "postprocess": { "enabled": false },
  "transparency": { "default_route": "chroma-matting" },
  "storage": { "output_directory": "output/imagegen" }
}
```

Set `ATLASCLOUD_API_KEY` in the environment before generation.

## Configure MartLLM

MartLLM provides an OpenAI-compatible image-generation endpoint for many image models behind one API key. Configure it with the `openai-compatible` protocol and stop `base_url` at `/v1`; the runtime appends `/images/generations`. The example below uses the `black-forest-labs/flux-3-1-image-fast` model and declares the route as generation-only. MartLLM also serves `/v1/images/edits`, but this example does not declare edits, masks, or multi-reference inputs.

A Standalone `auth.json` can use the v2 profile format:

```json
{
  "config_version": 2,
  "active_profile": "primary/flux-3-1-fast",
  "providers": {
    "primary": {
      "protocol": "openai-compatible",
      "base_url": "https://api.martllm.com/v1",
      "api_key_env": "MARTLLM_API_KEY"
    }
  },
  "models": {
    "primary/flux-3-1-fast": {
      "provider": "primary",
      "model": "black-forest-labs/flux-3-1-image-fast",
      "capabilities": {
        "generate": true,
        "edit": false,
        "mask": false,
        "multi_reference": false
      },
      "defaults": {
        "size": "1024x1024"
      },
      "parameters": {
        "response_format": "b64_json"
      }
    }
  }
}
```

For the Codex Plugin, configure the same provider and model profile in the user baseline:

```json
{
  "config_version": 2,
  "auth_mode": "apikey",
  "active_profile": "primary/flux-3-1-fast",
  "providers": {
    "primary": {
      "protocol": "openai-compatible",
      "base_url": "https://api.martllm.com/v1",
      "api_key_env": "MARTLLM_API_KEY"
    }
  },
  "models": {
    "primary/flux-3-1-fast": {
      "provider": "primary",
      "model": "black-forest-labs/flux-3-1-image-fast",
      "capabilities": {
        "generate": true,
        "edit": false,
        "mask": false,
        "multi_reference": false
      },
      "defaults": {
        "size": "1024x1024"
      },
      "transparency": {
        "default_route": "chroma-matting"
      },
      "parameters": {
        "response_format": "b64_json"
      }
    }
  },
  "postprocess": {
    "enabled": true
  },
  "storage": {
    "output_directory": "output/imagegen"
  }
}
```

Set `MARTLLM_API_KEY` in the environment before generation. The image route takes `model`, `prompt`, `n`, `size`, and `response_format`. By default MartLLM returns `data[].url`, and those links download only with the same API key, while the runtime downloads URLs without forwarding the API key. Both examples therefore set `"response_format": "b64_json"` in the model profile's `parameters`, so the image arrives inside the response. The flat `auth.json` format and `config_version: 1` do not accept `parameters`, which is why both examples use `config_version: 2`, with `size` in the profile's `defaults` and the transparency route on the profile. Other model IDs and the options each model accepts are listed by `GET https://api.martllm.com/v1/models/{id}`. Use the local transparency route when transparent output is needed. See the [MartLLM media guide](https://martllm.com/docs/media?ref=agent:openai-compatible-imagegen) for current endpoint and model details.

## Image service requirements

For `openai-compatible` with a `base_url` ending in `/v1`, the default paths resolve as follows. Other base paths and complete endpoint overrides are described in [model configuration](./models.md). The service and selected model must support the operations you need:

- `POST /v1/images/generations` — generation
- `POST /v1/images/edits` — editing, when needed

Responses may return `data[].b64_json` or `data[].url`. The runtime does not forward the image API credential when it downloads a returned URL.

The Atlas protocol supports text-to-image generation with JPEG or PNG output. It does not support edits or native transparency; choose local transparency processing when needed.

## Transparency settings

The snippet below uses the top-level policy of flat Standalone and v1 configurations. For v2 API requests, put its `transparency` object inside the selected `models[profileId]`; top-level `transparency` remains the Plugin host/local policy. OpenAI-compatible and compatible Gemini models support native transparency. See the [Nano Banana 3 profile](./models.md#nano-banana-3).

New Plugin OpenAI-compatible API Key templates enable native transparency. The Standalone example and setup wizard retain their local transparency policy; enable native transparency explicitly when needed. Installation and updates preserve existing configuration. To enable it in an older configuration, ask Codex to merge these settings. ChatGPT does not use these provider parameters; Atlas requires a local transparency route.

```json
{
  "transparency": {
    "default_route": "native-alpha",
    "native": {
      "enabled": true,
      "retry_without_parameter": true,
      "fallback_route": "chroma-matting"
    }
  }
}
```

Ordinary API requests omit `background` by default. You can explicitly request `auto` or `opaque` if your provider supports that option. If the provider rejects it, the request stops; you can then ask Codex to submit a new request without the option. A timeout does not trigger this change. Native transparency uses the separate retry policy below.

Transparency is delivery intent. For `native-alpha`, the runtime sends `background=transparent` and PNG output only when transparency is requested, with a real-alpha prompt contract. The optional `transparency.native.model_ids` list is a capability declaration, not a code whitelist; an explicit native route is sent to the configured model even when the list is empty or does not contain that ID. A transparency-related provider HTTP 400/422 is retried once without the parameter by default, using the same model and endpoint. Set `retry_without_parameter` to `false` to disable this retry. Results explain rejection, retry, final route, and QA. Legacy `transparent_background` configuration is rejected during migration.

The retry preserves your local processing choice. When processing is allowed, it uses `fallback_route` and keeps both the original and any validated processed image. With `postprocess.enabled=false`, or Standalone's explicit `--no-postprocess`, it only checks the returned alpha; an opaque image remains available with unmet transparency. Standalone's explicit `--postprocess` enables local processing for that run. These processing switches do not change the API retry setting.

Standalone still reports unmet transparency when the initial native request succeeds but returns an opaque image. Plugin generation can attempt local fallback in this case when processing is allowed.

## Configuration result

- Plugin: ask Codex to inspect the redacted summary and refresh the project binding in the current task. Confirm the route, API model when applicable, delivery settings, and output directory.
- Standalone: the `info` command above reports the configured model and settings from the installed Skill directory.

Use [troubleshooting](./troubleshooting.md) if a check fails.
