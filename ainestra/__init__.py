"""Ainestra Cloud model-provider plugin for Hermes Agent.

Registers Ainestra Cloud (``--provider ainestra``) over its OpenAI-compatible
Chat Completions endpoint (``https://api.ainestracloud.com/v1``).

What this plugin adds over configuring a raw custom endpoint:
- **Multi-group route preservation**: supports both bare model IDs
  (``deepseek-v4-pro``) and route-prefixed IDs (``<route_slug>/<model>``) while
  filtering out non-chat media/embedding/audio endpoints from the live
  ``/v1/models`` picker without misclassifying route prefixes such as ``3d/`` or
  ``tts/``.
- **Verified frontier fallback catalog**: declares live-verified
  OpenAI-compatible models and context lengths for immediate use even when a
  live catalog probe is unavailable.
- **Pure ``hermes_sdk`` declaration**: zero external dependencies, zero core
  monkey-patches, zero custom network sockets, zero file I/O, and zero
  telemetry. Hermes reads ``AINESTRA_API_KEY`` (and optional
  ``AINESTRA_BASE_URL``) and performs all API requests itself.
"""

from __future__ import annotations

from typing import Any

from hermes_sdk import Plugin
from hermes_sdk.providers import ProviderProfile

PROVIDER_NAME = "ainestra"
PROVIDER_ALIASES = ("ainestracloud", "ainestra-cloud")
API_KEY_ENV = "AINESTRA_API_KEY"
BASE_URL_ENV = "AINESTRA_BASE_URL"
DEFAULT_BASE_URL = "https://api.ainestracloud.com/v1"
DEFAULT_HOSTNAME = "api.ainestracloud.com"
SIGNUP_URL = "https://ainestracloud.com"

# Live-verified OpenAI-compatible models (platform=openai on
# https://api.ainestracloud.com/api/v1/pricing/public).
# Maps canonical model leaf ID -> context window tokens.
FALLBACK_MODEL_CONTEXTS: dict[str, int] = {
    "deepseek-v4-pro": 128_000,
    "gpt-5.6-sol": 256_000,
    "gpt-5.6-terra": 256_000,
    "glm-5.2": 128_000,
    "kimi-k3": 256_000,
}

FALLBACK_MODELS: tuple[str, ...] = tuple(FALLBACK_MODEL_CONTEXTS)

# Non-chat model-leaf markers excluded from the Hermes chat /model picker.
# Matching runs ONLY against the leaf segment after stripping an optional
# ``<route_slug>/`` prefix so route slugs like ``3d/`` or ``tts/`` never hide
# chat models.
_NON_CHAT_EXACT_PREFIXES = (
    "text-embedding",
    "embedding-",
    "embed-",
    "bge-",
    "rerank",
    "whisper",
    "dall-e",
    "gpt-image",
    "imagen",
    "flux",
    "midjourney",
    "ideogram",
    "seedream",
    "kling",
    "seedance",
    "veo",
    "sora",
    "runway",
    "luma",
    "hailuo",
    "minimax-h",
    "wan-",
    "wan2",
    "suno",
    "udio",
    "flowmusic",
    "minimax-music",
    "tripo",
    "meshy",
    "rodin",
    "hunyuan3d",
    "trellis",
    "tts-",
    "asr-",
    "omni-moderation",
    "text-moderation",
)

_NON_CHAT_LEAF_TOKENS = (
    "embedding",
    "rerank",
    "whisper",
    "-image",
    "image-gen",
    "-video",
    "t2v",
    "i2v",
    "music",
    "trellis",
    "tripo",
    "-tts",
    "tts-",
    "-asr",
    "asr-",
    "moderation",
    "transcribe",
)


def strip_route_slug(model_id: str) -> str:
    """Return the model leaf after stripping an optional ``<route_slug>/`` prefix."""
    cleaned = model_id.strip()
    if "/" not in cleaned:
        return cleaned
    _, leaf = cleaned.rsplit("/", 1)
    return leaf or cleaned


def is_chat_model_id(model_id: Any) -> bool:
    """Return True when *model_id* looks like a chat-capable model rather than a media/embed route."""
    if not isinstance(model_id, str):
        return False
    cleaned = model_id.strip()
    if not cleaned:
        return False
    leaf = strip_route_slug(cleaned).lower()
    if any(leaf.startswith(prefix) for prefix in _NON_CHAT_EXACT_PREFIXES):
        return False
    if any(token in leaf for token in _NON_CHAT_LEAF_TOKENS):
        return False
    return True


def filter_chat_models(models: list[str] | None) -> list[str] | None:
    """Filter non-chat media/embedding IDs while preserving order and deduplicating."""
    if models is None:
        return None
    seen: set[str] = set()
    filtered: list[str] = []
    for raw in models:
        if not isinstance(raw, str):
            continue
        model_id = raw.strip()
        if not model_id or model_id in seen:
            continue
        if is_chat_model_id(model_id):
            seen.add(model_id)
            filtered.append(model_id)
    return filtered or None


class AinestraProfile(ProviderProfile):
    """Ainestra Cloud OpenAI-compatible multi-model gateway profile."""

    def get_model_context_length(self, model: str) -> int | None:
        """Resolve context window for both bare and ``<route_slug>/<model>`` IDs."""
        if not isinstance(model, str):
            return None
        cleaned = model.strip()
        if cleaned in FALLBACK_MODEL_CONTEXTS:
            return FALLBACK_MODEL_CONTEXTS[cleaned]
        leaf = strip_route_slug(cleaned)
        return FALLBACK_MODEL_CONTEXTS.get(leaf)

    def fetch_models(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 8.0,
    ) -> list[str] | None:
        """Delegate ``/v1/models`` fetch to Hermes and filter out non-chat media routes."""
        raw_models = super().fetch_models(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )
        return filter_chat_models(raw_models)


ainestra = AinestraProfile(
    name=PROVIDER_NAME,
    aliases=PROVIDER_ALIASES,
    display_name="Ainestra Cloud",
    description="Ainestra Cloud — OpenAI-compatible multi-model gateway with multi-group routing",
    signup_url=SIGNUP_URL,
    env_vars=(API_KEY_ENV, BASE_URL_ENV),
    base_url=DEFAULT_BASE_URL,
    hostname=DEFAULT_HOSTNAME,
    auth_type="api_key",
    supports_vision=True,
    supports_vision_tool_messages=True,
    aggregator=True,
    default_aux_model="deepseek-v4-pro",
    fallback_models=FALLBACK_MODELS,
    model_capabilities={
        model_id: {"context_window": ctx_len}
        for model_id, ctx_len in FALLBACK_MODEL_CONTEXTS.items()
    },
)

plugin = Plugin()
plugin.provider(ainestra)
