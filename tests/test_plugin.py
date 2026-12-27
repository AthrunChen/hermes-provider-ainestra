"""Unit tests for the Ainestra Cloud Hermes Agent model-provider plugin."""

from __future__ import annotations

import importlib
import sys
import types
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _install_sdk_stubs(fetched_models: list[str] | None = None) -> None:
    """Install minimal hermes_sdk stubs when running tests outside a Hermes venv."""
    sdk_mod = types.ModuleType("hermes_sdk")
    providers_mod = types.ModuleType("hermes_sdk.providers")

    class StubPlugin:
        def __init__(self) -> None:
            self.providers: list[Any] = []

        def provider(self, instance: Any, *, optional: bool = False) -> None:
            self.providers.append(instance)

    @dataclass
    class StubProviderProfile:
        name: str
        api_mode: str = "chat_completions"
        aliases: tuple[str, ...] = ()
        display_name: str = ""
        description: str = ""
        signup_url: str = ""
        env_vars: tuple[str, ...] = ()
        base_url: str = ""
        hostname: str = ""
        auth_type: str = "api_key"
        supports_vision: bool = False
        supports_vision_tool_messages: bool = True
        aggregator: bool = False
        default_aux_model: str = ""
        fallback_models: tuple[str, ...] = ()
        model_capabilities: dict[str, dict[str, Any]] = field(default_factory=dict)

        def fetch_models(
            self,
            *,
            api_key: str | None = None,
            base_url: str | None = None,
            timeout: float = 8.0,
        ) -> list[str] | None:
            return fetched_models

    sdk_mod.Plugin = StubPlugin  # type: ignore[attr-defined]
    providers_mod.ProviderProfile = StubProviderProfile  # type: ignore[attr-defined]
    sys.modules["hermes_sdk"] = sdk_mod
    sys.modules["hermes_sdk.providers"] = providers_mod


class AinestraHermesPluginTests(unittest.TestCase):
    def _load_module(self, fetched_models: list[str] | None = None):
        sys.modules.pop("ainestra", None)
        _install_sdk_stubs(fetched_models=fetched_models)
        return importlib.import_module("ainestra")

    def test_plugin_registers_single_profile_with_expected_contract(self) -> None:
        mod = self._load_module()
        self.assertEqual(len(mod.plugin.providers), 1)
        profile = mod.plugin.providers[0]
        self.assertIs(profile, mod.ainestra)
        self.assertEqual(profile.name, "ainestra")
        self.assertEqual(profile.aliases, ("ainestracloud", "ainestra-cloud"))
        self.assertEqual(profile.base_url, "https://api.ainestracloud.com/v1")
        self.assertEqual(profile.hostname, "api.ainestracloud.com")
        self.assertEqual(profile.env_vars, ("AINESTRA_API_KEY", "AINESTRA_BASE_URL"))
        self.assertEqual(profile.auth_type, "api_key")
        self.assertEqual(profile.api_mode, "chat_completions")
        self.assertTrue(profile.supports_vision)
        self.assertTrue(profile.supports_vision_tool_messages)
        self.assertTrue(profile.aggregator)
        self.assertEqual(profile.default_aux_model, "deepseek-v4-pro")
        self.assertEqual(
            profile.fallback_models,
            ("deepseek-v4-pro", "gpt-5.6-sol", "gpt-5.6-terra", "glm-5.2", "kimi-k3"),
        )
        for model_id in profile.fallback_models:
            self.assertIn(model_id, profile.model_capabilities)
            self.assertGreater(profile.model_capabilities[model_id]["context_window"], 0)

    def test_route_slug_stripping_and_context_length_resolution(self) -> None:
        mod = self._load_module()
        self.assertEqual(mod.strip_route_slug("deepseek-v4-pro"), "deepseek-v4-pro")
        self.assertEqual(mod.strip_route_slug("glm/glm-5.2"), "glm-5.2")
        self.assertEqual(mod.strip_route_slug("org/team/gpt-5.6-sol"), "gpt-5.6-sol")

        self.assertEqual(mod.ainestra.get_model_context_length("deepseek-v4-pro"), 128_000)
        self.assertEqual(mod.ainestra.get_model_context_length("cn/deepseek-v4-pro"), 128_000)
        self.assertEqual(mod.ainestra.get_model_context_length("pro/gpt-5.6-sol"), 256_000)
        self.assertIsNone(mod.ainestra.get_model_context_length("unknown-model"))

    def test_chat_model_filtering_excludes_media_and_preserves_route_slugs(self) -> None:
        mod = self._load_module()
        kept = [
            "deepseek-v4-pro",
            "gpt-5.6-sol",
            "glm/glm-5.2",
            "3d/deepseek-v4-pro",
            "tts/gpt-5.6-sol",
            "audio/kimi-k3",
        ]
        excluded = [
            "kling-v3-pro",
            "video/seedance-2.0",
            "gpt-image-2.6",
            "img/seedream-4",
            "suno-v6",
            "flowmusic-v1",
            "tripo-p-p2",
            "trellis-2",
            "text-embedding-3-large",
            "bge-reranker-v2-m3",
            "whisper-1",
            "tts-1-hd",
            "omni-moderation-latest",
            "",
            "   ",
        ]
        for model_id in kept:
            self.assertTrue(mod.is_chat_model_id(model_id), f"should keep {model_id}")
        for model_id in excluded:
            self.assertFalse(mod.is_chat_model_id(model_id), f"should exclude {model_id}")

    def test_fetch_models_delegates_filters_and_deduplicates(self) -> None:
        raw = [
            "deepseek-v4-pro",
            "kling-v3-pro",
            "3d/deepseek-v4-pro",
            "deepseek-v4-pro",
            "gpt-image-2.6",
            "tts/gpt-5.6-sol",
            "suno-v6",
            "text-embedding-3-large",
        ]
        mod = self._load_module(fetched_models=raw)
        result = mod.ainestra.fetch_models(api_key="test-placeholder")
        self.assertEqual(result, ["deepseek-v4-pro", "3d/deepseek-v4-pro", "tts/gpt-5.6-sol"])

    def test_fetch_models_returns_none_on_failed_or_non_chat_only_response(self) -> None:
        mod_none = self._load_module(fetched_models=None)
        self.assertIsNone(mod_none.ainestra.fetch_models(api_key="test-placeholder"))

        mod_media = self._load_module(fetched_models=["kling-v3-pro", "suno-v6", "tripo-p-p2"])
        self.assertIsNone(mod_media.ainestra.fetch_models(api_key="test-placeholder"))

    def test_plugin_yaml_metadata_matches_module(self) -> None:
        manifest_text = (ROOT / "ainestra" / "plugin.yaml").read_text(encoding="utf-8")
        self.assertIn("name: ainestra", manifest_text)
        self.assertIn("kind: model-provider", manifest_text)
        self.assertIn("version: 1.0.1", manifest_text)
        self.assertIn("requires_hermes: \">=1.1.0\"", manifest_text)
        self.assertIn("name: AINESTRA_API_KEY", manifest_text)


if __name__ == "__main__":
    unittest.main()
