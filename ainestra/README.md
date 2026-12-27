# Ainestra Cloud Provider for Hermes Agent

Official [Ainestra Cloud](https://ainestracloud.com) model-provider plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent), built on the public `hermes_sdk` plugin API.

Use DeepSeek V4 Pro, GPT-5.6 Sol/Terra, GLM-5.2, Kimi K3, and other OpenAI-compatible models — including multi-group `<route_slug>/<model>` routing — through one `AINESTRA_API_KEY`.

## Install

```bash
hermes plugins install ainestra
```

## Setup

1. Create an API key at [ainestracloud.com](https://ainestracloud.com).
2. Export your key:

```bash
export AINESTRA_API_KEY="sk-your-key"
```

3. Run `hermes model` and select **Ainestra Cloud**, or pass `--provider ainestra`:

```bash
hermes --provider ainestra --model deepseek-v4-pro
# Optional multi-group route prefix:
hermes --provider ainestra --model glm/glm-5.2
```

Documentation:
- Quickstart: [docs.ainestracloud.com](https://docs.ainestracloud.com/en/getting-started/overview/)
- Multi-group routing: [docs.ainestracloud.com/en/multi-group/overview/](https://docs.ainestracloud.com/en/multi-group/overview/)

## What This Plugin Adds

- **Route-slug-safe `/v1/models` chat filtering**: Delegates model listing to Hermes and hides non-chat media/embedding/audio routes (`kling`, `seedance`, `gpt-image`, `suno`, `flowmusic`, `tripo`, `whisper`, `text-embedding`) by matching only the model leaf after `<route_slug>/`, preserving chat routes regardless of group prefix.
- **Route-slug context resolution**: Resolves context windows for both bare model IDs and `<route_slug>/<model>` IDs.
- **Pure `hermes_sdk` declaration**: Zero external Python dependencies and zero core monkey-patches.

## Disclosure

- Registers one model provider profile (`ainestra`) and nothing else (no tools, hooks, middleware, commands, shell execution, local file access, or background daemons).
- Hermes sends prompts, conversation history, tool schemas/results, attached images, and `GET /v1/models` requests to `https://api.ainestracloud.com/v1` (or `AINESTRA_BASE_URL`) using `AINESTRA_API_KEY`.
- Usage is billed to your Ainestra Cloud account under the [Terms of Service](https://ainestracloud.com/terms/) and [Privacy Policy](https://ainestracloud.com/privacy/).
- The plugin makes no network calls of its own, collects no telemetry, and performs no self-updates. Maintained by the Ainestra Cloud team.

## License

MIT
