# Plugin configuration

## Scope and precedence

Use only these locations for Plugin configuration.

1. User settings live in `~/.codex/openai-compatible-imagegen/config.json`
2. Optional project overrides live in `<project-root>/.codex/openai-compatible-imagegen/config.json`

The user configuration must exist and provides the trusted baseline with `config_version: 1` or `2`, `auth_mode`, defaults, post-processing, and storage. API Key configuration also declares an active profile, provider, user-selected model ID, and transparency policy. ChatGPT-only configuration may omit those API fields. V2 image defaults belong to each model. `host_defaults` preserves host/local preferences.

The project file is validated independently before reading the user file. It may override only `defaults.size`, `defaults.quality`, `defaults.output_format`, and `storage.output_directory`. It cannot declare or indirectly change profiles, models, provider, endpoint, authentication, credential environment variables, timeout, concurrency, or route permissions. Invalid or excessive project configuration fails without being ignored or falling back, and before user credentials or network requests are accessed.

Effective priority is explicit tool arguments, then allowlisted project overrides, user defaults, and built-in defaults. When user configuration is missing, stop image requests and use the configuration tools below to initialize the selected route. For manual setup use the [configuration example](config.example.json). Legacy `auth.json` and older Plugin configuration are never read, copied, merged, deleted, or overwritten automatically. Migration requires an explicit user command and never reveals API keys.

## Initialize, inspect, or change settings

Use MCP configuration tools for the complete Plugin flow. Call `initialize_image_config` to create the fixed user template when missing. It always creates a `.gitignore` containing only `*` in the user configuration directory and, when given a project root, protects the project configuration directory without changing the project root `.gitignore`. Use `inspect_image_config` to read configuration and `update_image_config` to change it, which adds the same directory protection before writing.

Prefer `api_key_env`. When the user explicitly requests local plaintext credentials, user-level `api_key` may be written but never returned. Project scope forbids credentials and remains limited to size, quality, output format, and `storage.output_directory`. Rebind the image project after updates.

The optional user-level `canvas_submission_mode` controls canvas-to-chat handoff. The default `auto` selects the first supported mode, preferring direct messages. `composer` stages full edit context for the user's next message without sending. `message` sends directly. Explicit unsupported modes stop instead of switching. This preference is independent of image authentication, cannot be overridden by project configuration, and does not guarantee how the host displays staged content in its composer. Change it only when requested, then rebind and reopen the canvas.

## Provider proxy

An optional user-level provider `proxy.url` routes generation, edit, and provider-returned image URL requests through one HTTP proxy. It must be a complete `http://` or `https://` URL without credentials, path, query, or fragment. SOCKS proxies are unsupported. Project configuration cannot declare or override it. Configuration tools and runtime errors may report that a proxy is configured but must not expose its URL. After a proxy change, rebind the project so the new configuration digest becomes effective.

Without provider `proxy.url`, image API requests and URL downloads retain the environment proxy behavior. With it, all three request types use the configured proxy. Set provider `url_download.proxy_mode` to `direct` only after explicit user approval. This overrides the configured or environment proxy only for provider-returned image URL downloads. Never change proxy settings or retry through another network route after TLS, proxy, or network failure.

## Artifact storage

Optional `storage.output_directory` must be a safe project-relative path. When absent, use `<project-root>/output/imagegen/`. Reject the project root itself, paths outside the project, files, symbolic links, junctions, and other reparse points. Project binding creates or verifies a `.gitignore` containing only `*` in the artifact directory. Add a missing rule. Stop without overwriting when the rule is wrong or the path unsafe. Binding freezes configuration. Rebind the same project explicitly after changes.

The artifact root selects one active repository. Once an override is effective, images, versions, annotations, masks, submission recovery, and **Show in folder** read only that directory. Never scan, merge, migrate, or copy older artifacts from the default directory. After removing the override and rebinding, older artifacts in the default directory become available again.

## Platform runtime

The Plugin supports Windows, macOS, and Linux from one archive. Its Python bridge selects `python` on Windows and `python3` on macOS/Linux and requires Python 3.12 or newer. To choose one explicit executable, set `OPENAI_COMPATIBLE_IMAGEGEN_PYTHON`. An invalid override or failed preflight stops the operation. Never probe another command or silently switch runtimes.

Repository safety uses a platform adapter behind `scripts/repository_fs.py`. Windows uses the Windows adapter, while macOS/Linux use the POSIX adapter. This adapter is Plugin-only and is not part of the Standalone Skill. macOS/Linux do not provide **Show in folder**. This does not block image generation, editing, artifact reads, annotations, or canvas work.
