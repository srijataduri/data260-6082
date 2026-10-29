"""Small deterministic Ollama client for HW8 agents."""

from __future__ import annotations

import os

import requests

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/chat",
)
OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:8b",
)


def ask_ollama(
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Return one concise local-model response."""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "stream": False,
            "think": False,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "options": {
                "temperature": 0.0,
                "num_ctx": 4096,
                "seed": 6082,
            },
        },
        timeout=180,
    )
    response.raise_for_status()

    content = response.json()["message"]["content"].strip()

    if not content:
        raise ValueError("Ollama returned an empty response")

    return content
