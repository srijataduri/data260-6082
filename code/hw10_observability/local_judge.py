"""Local Ollama model adapter for DeepEval."""

from __future__ import annotations

import asyncio
import json
from typing import Any, TypeVar

import requests
from deepeval.models import DeepEvalBaseLLM
from pydantic import BaseModel

from hw10_observability.config import (
    JUDGE_TIMEOUT_SECONDS,
    MODEL_CONTEXT_SIZE,
    MODEL_TEMPERATURE,
    OLLAMA_MODEL,
    OLLAMA_URL,
    SEED,
)

SchemaType = TypeVar(
    "SchemaType",
    bound=BaseModel,
)


def _clean_json_text(
    content: str,
) -> str:
    """Remove optional Markdown JSON fences."""

    cleaned = content.strip()

    if cleaned.startswith("```"):
        lines = cleaned.splitlines()

        if lines:
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        cleaned = "\n".join(lines).strip()

    return cleaned


class OllamaDeepEvalJudge(DeepEvalBaseLLM):
    """Deterministic local qwen3 judge."""

    def __init__(
        self,
        *,
        model_name: str = OLLAMA_MODEL,
        timeout_seconds: float = (JUDGE_TIMEOUT_SECONDS),
    ) -> None:
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        super().__init__(model=model_name)

    def load_model(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> OllamaDeepEvalJudge:
        """Return this HTTP-backed adapter."""

        del args
        del kwargs
        return self

    def generate(
        self,
        prompt: str,
        *,
        schema: type[SchemaType] | None = None,
        **kwargs: Any,
    ) -> str | SchemaType:
        """Generate plain text or validated JSON."""

        del kwargs

        request_payload: dict[str, Any] = {
            "model": self.model_name,
            "stream": False,
            "think": False,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a careful evaluation "
                        "judge. Follow the requested "
                        "rubric exactly. Be consistent "
                        "and concise."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "options": {
                "temperature": (MODEL_TEMPERATURE),
                "num_ctx": MODEL_CONTEXT_SIZE,
                "seed": SEED,
            },
        }

        if schema is not None:
            request_payload["format"] = schema.model_json_schema()
            request_payload["messages"][0]["content"] += (
                " Return only valid JSON matching the supplied schema."
            )

        response = requests.post(
            OLLAMA_URL,
            json=request_payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()

        content = response.json().get("message", {}).get("content", "").strip()

        if not content:
            raise ValueError("Ollama judge returned an empty response")

        if schema is None:
            return content

        cleaned = _clean_json_text(content)

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as error:
            raise ValueError("Ollama judge returned invalid JSON") from error

        return schema.model_validate(parsed)

    async def a_generate(
        self,
        prompt: str,
        *,
        schema: type[SchemaType] | None = None,
        **kwargs: Any,
    ) -> str | SchemaType:
        """Run generation without blocking event loop."""

        return await asyncio.wait_for(
            asyncio.to_thread(
                self.generate,
                prompt,
                schema=schema,
                **kwargs,
            ),
            timeout=(self.timeout_seconds + 5.0),
        )

    def get_model_name(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> str:
        """Return documented local model name."""

        del args
        del kwargs
        return f"ollama/{self.model_name}"

    def supports_temperature(
        self,
    ) -> bool:
        """Report deterministic temperature support."""

        return True

    def supports_structured_outputs(
        self,
    ) -> bool:
        """Report JSON-schema support."""

        return True

    def supports_json_mode(
        self,
    ) -> bool:
        """Report Ollama JSON-mode support."""

        return True
