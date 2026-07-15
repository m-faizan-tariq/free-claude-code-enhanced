"""Tests for multi-key rotation settings in config/settings.py."""

import json

import pytest
from pydantic import ValidationError

from config.settings import Settings


class TestGeminiMultiKeySettings:
    def test_gemini_api_keys_roundtrip(self, monkeypatch):
        keys_json = json.dumps(
            [
                {"label": "Project A", "api_key": "AIza-test-key-a"},
                {"label": "Project B", "api_key": "AIza-test-key-b"},
            ]
        )
        monkeypatch.setenv("GEMINI_API_KEYS", keys_json)
        settings = Settings()
        parsed = json.loads(settings.gemini_api_keys)
        assert parsed == [
            {"label": "Project A", "api_key": "AIza-test-key-a"},
            {"label": "Project B", "api_key": "AIza-test-key-b"},
        ]

    def test_missing_gemini_api_keys_no_error(self, monkeypatch):
        monkeypatch.delenv("GEMINI_API_KEYS", raising=False)
        settings = Settings()
        assert json.loads(settings.gemini_api_keys) == []

    def test_invalid_json_gemini_api_keys_raises(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEYS", "not-valid-json")
        with pytest.raises(ValidationError):
            Settings()

    def test_gemini_api_keys_missing_label_raises(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEYS", json.dumps([{"api_key": "test"}]))
        with pytest.raises(ValidationError):
            Settings()

    def test_gemini_api_keys_missing_api_key_raises(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEYS", json.dumps([{"label": "Test"}]))
        with pytest.raises(ValidationError):
            Settings()


class TestOpenRouterMultiKeySettings:
    def test_openrouter_api_keys_roundtrip(self, monkeypatch):
        keys_json = json.dumps(
            [
                {"label": "Account 1", "api_key": "sk-or-v1-test-key"},
            ]
        )
        monkeypatch.setenv("OPENROUTER_API_KEYS", keys_json)
        settings = Settings()
        parsed = json.loads(settings.openrouter_api_keys)
        assert parsed == [{"label": "Account 1", "api_key": "sk-or-v1-test-key"}]

    def test_missing_openrouter_api_keys_no_error(self, monkeypatch):
        monkeypatch.delenv("OPENROUTER_API_KEYS", raising=False)
        settings = Settings()
        assert json.loads(settings.openrouter_api_keys) == []

    def test_invalid_json_openrouter_settings_raises(self, monkeypatch):
        monkeypatch.setenv("OPENROUTER_API_KEYS", "bad json")
        with pytest.raises(ValidationError):
            Settings()

    def test_openrouter_api_keys_empty_label_raises(self, monkeypatch):
        monkeypatch.setenv(
            "OPENROUTER_API_KEYS",
            json.dumps([{"label": "", "api_key": "sk-or-v1-test"}]),
        )
        with pytest.raises(ValidationError):
            Settings()


class TestNvidiaNimMultiKeySettings:
    def test_nvidia_nim_api_keys_roundtrip(self, monkeypatch):
        keys_json = json.dumps([{"label": "Key 1", "api_key": "nvapi-test-key-1"}])
        monkeypatch.setenv("NVIDIA_NIM_API_KEYS", keys_json)
        settings = Settings()
        parsed = json.loads(settings.nvidia_nim_api_keys)
        assert parsed == [{"label": "Key 1", "api_key": "nvapi-test-key-1"}]

    def test_missing_nvidia_nim_api_keys_no_error(self, monkeypatch):
        monkeypatch.delenv("NVIDIA_NIM_API_KEYS", raising=False)
        settings = Settings()
        assert json.loads(settings.nvidia_nim_api_keys) == []

    def test_invalid_json_nvidia_nim_api_keys_raises(self, monkeypatch):
        monkeypatch.setenv("NVIDIA_NIM_API_KEYS", "bad-json")
        with pytest.raises(ValidationError):
            Settings()


class TestOpenCodeMultiKeySettings:
    def test_opencode_api_keys_roundtrip(self, monkeypatch):
        keys_json = json.dumps([{"label": "Token 1", "api_key": "oc-test-key-1"}])
        monkeypatch.setenv("OPENCODE_API_KEYS", keys_json)
        settings = Settings()
        parsed = json.loads(settings.opencode_api_keys)
        assert parsed == [{"label": "Token 1", "api_key": "oc-test-key-1"}]

    def test_missing_opencode_api_keys_no_error(self, monkeypatch):
        monkeypatch.delenv("OPENCODE_API_KEYS", raising=False)
        settings = Settings()
        assert json.loads(settings.opencode_api_keys) == []

    def test_invalid_json_opencode_api_keys_raises(self, monkeypatch):
        monkeypatch.setenv("OPENCODE_API_KEYS", "bad-json")
        with pytest.raises(ValidationError):
            Settings()
