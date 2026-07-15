"""NVIDIA NIM provider implementation."""

from __future__ import annotations

import json
from typing import Any

import httpx
import openai
from loguru import logger

from config.nim import NimSettings
from providers.base import ProviderConfig
from providers.defaults import NVIDIA_NIM_DEFAULT_BASE
from providers.rotation import RotationConfig
from providers.transports.openai_chat import OpenAIChatTransport

from .request import (
    body_without_nim_tool_argument_aliases,
    build_request_body,
    clone_body_without_chat_template,
    clone_body_without_reasoning_budget,
    clone_body_without_reasoning_content,
    nim_tool_argument_aliases_from_body,
)


class NvidiaNimProvider(OpenAIChatTransport):
    """NVIDIA NIM provider using official OpenAI client."""

    def __init__(
        self,
        config: ProviderConfig,
        *,
        nim_settings: NimSettings,
        rotation_config: RotationConfig | None = None,
    ):
        super().__init__(
            config,
            provider_name="NIM",
            base_url=config.base_url or NVIDIA_NIM_DEFAULT_BASE,
            api_key=config.api_key,
        )
        self._nim_settings = nim_settings
        self._rotation_config = rotation_config or RotationConfig("[]")

    def _build_request_body(
        self, request: Any, thinking_enabled: bool | None = None
    ) -> dict:
        """Internal helper for tests and shared building."""
        return build_request_body(
            request,
            self._nim_settings,
            thinking_enabled=self._is_thinking_enabled(request, thinking_enabled),
        )

    def _prepare_create_body(self, body: dict[str, Any]) -> dict[str, Any]:
        """Strip private request metadata before calling NVIDIA NIM."""
        return body_without_nim_tool_argument_aliases(body)

    def _tool_argument_aliases(self, body: dict[str, Any]) -> dict[str, dict[str, str]]:
        """Return NIM tool argument aliases captured while building this request."""
        return nim_tool_argument_aliases_from_body(body)

    def _get_retry_request_body(self, error: Exception, body: dict) -> dict | None:
        """Retry once with a downgraded body when NIM rejects a known field."""
        status_code = getattr(error, "status_code", None)
        if not isinstance(error, openai.BadRequestError) and status_code != 400:
            return None

        error_text = str(error)
        error_body = getattr(error, "body", None)
        if error_body is not None:
            error_text = f"{error_text} {json.dumps(error_body, default=str)}"
        error_text = error_text.lower()

        if "reasoning_budget" in error_text:
            retry_body = clone_body_without_reasoning_budget(body)
            if retry_body is None:
                return None
            logger.warning(
                "NIM_STREAM: retrying without reasoning_budget after 400 error"
            )
            return retry_body

        if "chat_template" in error_text:
            retry_body = clone_body_without_chat_template(body)
            if retry_body is None:
                return None
            logger.warning("NIM_STREAM: retrying without chat_template after 400 error")
            return retry_body

        if "reasoning_content" in error_text:
            retry_body = clone_body_without_reasoning_content(body)
            if retry_body is None:
                return None
            logger.warning(
                "NIM_STREAM: retrying without reasoning_content after 400 error"
            )
            return retry_body

        return None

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
                            provider="NIM",
                            status=status_code,
                        )
                    elif isinstance(exc, httpx.RequestError):
                        self._rotation_config.log_attempt(
                            step,
                            model=body.get("model", ""),
                            provider="NIM",
                            error="connection_error",
                        )
                    else:
                        self._rotation_config.log_attempt(
                            step,
                            model=body.get("model", ""),
                            provider="NIM",
                            error=f"{type(exc).__name__}",
                        )
                last_error = exc
                continue
        if last_error is None:
            last_error = RuntimeError("all rotation attempts failed without exception")
        raise last_error
