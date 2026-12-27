# Ainestra Cloud Provider for Hermes Agent

Official [Ainestra Cloud](https://ainestracloud.com) model-provider plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent), built on the public `hermes_sdk` plugin API.

Use DeepSeek V4 Pro, GPT-5.6 Sol/Terra, GLM-5.2, Kimi K3, and other OpenAI-compatible models — including multi-group `<route_slug>/<model>` routing — through one `AINESTRA_API_KEY`.

## Install

### Official Hermes Plugin Catalog

```bash
hermes plugins install ainestra
```

### Drop-in Local Install

```bash
git clone https://github.com/AthrunChen/hermes-provider-ainestra.git
mkdir -p ~/.hermes/plugins/model-providers
cp -r hermes-provider-ainestra/ainestra ~/.hermes/plugins/model-providers/ainestra
```

## Setup

1. Create an API key at [ainestracloud.com](https://ainestracloud.com).
2. Export your key (and optional custom base URL):

```bash
export AINESTRA_API_KEY="sk-your-key"
# Optional override (defaults to https://api.ainestracloud.com/v1):
# export AINESTRA_BASE_URL="https://api.ainestracloud.com/v1"
```

3. Select **Ainestra Cloud** interactively with `hermes model`, or launch directly:

```bash
hermes --provider ainestra --model deepseek-v4-pro
# Multi-group routing (optional route slug prefix):
hermes --provider ainestra --model glm/glm-5.2
```

Documentation & public pricing catalog:
- Docs: [docs.ainestracloud.com](https://docs.ainestracloud.com/en/getting-started/overview/)
- Multi-group routing guide: [docs.ainestracloud.com/en/multi-group/overview/](https://docs.ainestracloud.com/en/multi-group/overview/)
- Public pricing JSON: `https://api.ainestracloud.com/api/v1/pricing/public`

## What This Plugin Adds

- **Smart `/v1/models` chat filtering**: Delegates model discovery to Hermes and filters out non-chat media/embedding/rerank/audio routes (`kling`, `seedance`, `gpt-image`, `suno`, `flowmusic`, `tripo`, `whisper`, `text-embedding`, etc.) by inspecting only the model leaf after `<route_slug>/`, so multi-group chat routes (for example `3d/deepseek-v4-pro` or `tts/gpt-5.6-sol`) are never falsely excluded.
- **Route-slug context resolution**: Resolves context windows for both bare model IDs (`deepseek-v4-pro`) and prefixed route IDs (`cn/deepseek-v4-pro`).
- **Pure `hermes_sdk` declaration**: Uses only `hermes_sdk.Plugin` and `hermes_sdk.providers.ProviderProfile` with zero third-party Python dependencies.

## Disclosure

- Registers one model provider profile (`ainestra`, aliases `ainestracloud`, `ainestra-cloud`) and nothing else: no tools, hooks, middleware, slash commands, background daemons, shell execution, or local file reads/writes.
- Hermes itself reads `AINESTRA_API_KEY` (and optional `AINESTRA_BASE_URL`) and sends chat prompts, conversation history, tool definitions/results, attached images, and `GET /v1/models` requests to `https://api.ainestracloud.com/v1` (or your configured `AINESTRA_BASE_URL`).
- Usage is billed to your Ainestra Cloud account according to the published [Terms of Service](https://ainestracloud.com/terms/) and [Privacy Policy](https://ainestracloud.com/privacy/).
- This plugin opens no network connections of its own, collects no telemetry, and performs no self-updates. Maintained by the Ainestra Cloud team.

## License

MIT
