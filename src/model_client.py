"""Reusable Ollama model adapter for DATA 260 Homework 1."""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_MODEL = "qwen3:8b"
DEFAULT_BASE_URL = "http://localhost:11434"


class ModelClientError(RuntimeError):
    """Raised when a request to the local Ollama server fails."""


class ModelClient:
    """Stable adapter used for all Ollama model calls."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        base_url: str = DEFAULT_BASE_URL,
        temperature: float = 0.0,
        num_ctx: int = 4096,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.num_ctx = num_ctx

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float | None = None,
        json_format: bool = False,
    ) -> dict[str, Any]:
        """
        Send a conversation to Ollama and return text and token counts.

        The returned dictionary contains:
        - content
        - input_tokens
        - output_tokens
        - total_tokens
        - latency_ms
        - raw_response
        """

        if not messages:
            raise ValueError("messages must contain at least one message")

        request_temperature = (
            self.temperature
            if temperature is None
            else temperature
        )

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": request_temperature,
                "num_ctx": self.num_ctx,
            },
        }

        if tools:
            payload["tools"] = tools

        if json_format:
            payload["format"] = "json"

        request = Request(
            url=f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        started = time.perf_counter()

        try:
            with urlopen(request, timeout=300) as response:
                response_data = json.loads(
                    response.read().decode("utf-8")
                )
        except HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")

            raise ModelClientError(
                f"Ollama returned HTTP {error.code}: {details}"
            ) from error
        except URLError as error:
            raise ModelClientError(
                "Could not connect to Ollama. Open the Ollama "
                "application and verify http://localhost:11434."
            ) from error

        latency_ms = round(
            (time.perf_counter() - started) * 1000,
            2,
        )

        content = (
            response_data
            .get("message", {})
            .get("content", "")
            .strip()
        )

        input_tokens = int(
            response_data.get("prompt_eval_count", 0)
        )

        output_tokens = int(
            response_data.get("eval_count", 0)
        )

        return {
            "content": content,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "latency_ms": latency_ms,
            "raw_response": response_data,
        }


def complete(
    messages: list[dict[str, str]],
    tools: list[dict[str, Any]] | None = None,
    *,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    temperature: float = 0.0,
    json_format: bool = False,
) -> dict[str, Any]:
    """Convenience interface matching complete(messages, tools=None)."""

    client = ModelClient(
        model=model,
        base_url=base_url,
        temperature=temperature,
    )

    return client.complete(
        messages,
        tools=tools,
        json_format=json_format,
    )