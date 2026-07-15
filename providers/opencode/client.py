"""OpenCode Zen provider implementation (OpenAI-compatible Chat Completions)."""

from __future__ import annotations

from typing import Any

import httpx

from providers.base import ProviderConfig
from providers.defaults import OPENCODE_DEFAULT_BASE
from providers.rotation import RotationConfig
from providers.transports.openai_chat import OpenAIChatTransport

from .request import build_request_body


class OpenCodeProvider(OpenAIChatTransport):
    """OpenCode Zen provider using ``https://opencode.ai/zen/v1/chat/completions``."""

    def __init__(
        self,
        config: ProviderConfig,
        provider_name: str = "OPENCODE",
        rotation_config: RotationConfig | None = None,
    ):
        super().__init__(
            config,
            provider_name=provider_name,
            base_url=config.base_url or OPENCODE_DEFAULT_BASE,
            api_key=config.api_key,
        )
        self._rotation_config = rotation_config or RotationConfig("[]")

    async def _create_stream(self, body: dict) -> tuple[Any, dict]:
        pool_size = (
            len(self._rotation_config._pool) if self._rotation_config.enabled else 1
        )
        last_error: Exception | None = None
        for _ in range(pool_size):
            step = (
                self._rotation_config.next_key()
                if self._rotation_config.enabled
                else None
            )
            if step is not None:
                self._client.api_key = step.api_key
            try:
                return await super()._create_stream(body)
            except Exception as exc:
                if step is not None:
                    if (
                        isinstance(exc, httpx.HTTPStatusError)
                        and exc.response is not None
                    ):
                        status_code = exc.response.status_code
                        self._rotation_config.log_attempt(
                            step,
                            model=body.get("model", ""),
                            provider=self._provider_name,
                            status=status_code,
                        )
                    elif isinstance(exc, httpx.RequestError):
                        self._rotation_config.log_attempt(
                            step,
                            model=body.get("model", ""),
                            provider=self._provider_name,
                            error="connection_error",
                        )
                    else:
                        self._rotation_config.log_attempt(
                            step,
                            model=body.get("model", ""),
                            provider=self._provider_name,
                            error=f"{type(exc).__name__}",
                        )
                last_error = exc
                continue
        if last_error is None:
            last_error = RuntimeError("all rotation attempts failed without exception")
        raise last_error

    def _build_request_body(
        self, request: Any, thinking_enabled: bool | None = None
    ) -> dict:
        return build_request_body(
            request,
            thinking_enabled=self._is_thinking_enabled(request, thinking_enabled),
        )
