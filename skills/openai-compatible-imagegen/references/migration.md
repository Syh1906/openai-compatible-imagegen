# Explicit configuration migration

Proceed only when the user explicitly requests migration and provides the source path and source type. Resolve `<plugin-root>` two levels above the directory containing the entry `skills/openai-compatible-imagegen/SKILL.md`. The entry directory is `skills/openai-compatible-imagegen/` under the Plugin root. Never count from the `references/` directory, MCP `cwd`, a project Git root, or another installation cache.

## Select the source and target

For an explicit current v1-to-v2 upgrade, use `--source-kind plugin-v1` and a user-selected empty `--user-home` staging root in both commands. The target is `.codex/openai-compatible-imagegen/config.json` beneath that root. Preserve the source and existing target, inspect the preview, and do not replace the actual user configuration without authorization. Image defaults and API transparency move to the original active profile. Host defaults and local policy remain separate.

For an older Plugin configuration, use the retained compatibility value `--source-kind development-plugin`. Add `--include-project-overrides --project-root "<project-root>"` to both dry-run and write only when the user explicitly wants allowlisted defaults and output directory written to the current project.

## Preview without writing

The examples use a legacy Standalone source. Apply the selected source kind and any required arguments to both preview and write commands.

### Windows PowerShell

```text
python "<plugin-root>/dist/scripts/migrate_image_config.py" --source "<legacy-config>" --source-kind standalone
```

### macOS and Linux

```bash
python3 "<plugin-root>/dist/scripts/migrate_image_config.py" --source "<legacy-config>" --source-kind standalone
```

## Write the previewed configuration

Report `sourceKind`, `sourceSha256`, `userTarget`, `projectTarget`, `readyToWrite`, and the redacted preview. If `readyToWrite=false` requests plaintext-key authorization, stop. Add `--allow-plaintext-api-key` only after the user separately approves plaintext-key migration.

After user confirmation, preserve the source path, source type, user directory, and project override arguments, then run the matching platform command.

### Windows PowerShell

```text
python "<plugin-root>/dist/scripts/migrate_image_config.py" --source "<legacy-config>" --source-kind standalone --write --expected-source-sha256 "<sourceSha256>"
```

### macOS and Linux

```bash
python3 "<plugin-root>/dist/scripts/migrate_image_config.py" --source "<legacy-config>" --source-kind standalone --write --expected-source-sha256 "<sourceSha256>"
```

## Check the outcome

On digest mismatch, existing target, incompatible schema, or write failure, report the original migration error and stop. Do not change source, target, route, or authentication method. Preserve the source file after success. Never delete or rename it automatically.

If the active configuration changed, rebind the same project with its existing `projectBindingId` to refresh configuration.
