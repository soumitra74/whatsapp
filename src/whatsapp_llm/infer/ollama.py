"""Ollama HTTP client for local inference."""

from __future__ import annotations

import httpx

from whatsapp_llm.common.errors import WhatsAppLLMError


class OllamaError(WhatsAppLLMError):
    """Ollama request failed or returned an unexpected payload."""


def chat_completion(
    prompt: str,
    *,
    base_url: str,
    model: str,
    timeout: float = 120.0,
) -> str:
    """Generate a completion via Ollama ``/api/generate`` (non-streaming)."""
    url = f"{base_url.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise OllamaError(f"Ollama request failed: {exc}") from exc
    except ValueError as exc:
        raise OllamaError(f"Ollama returned invalid JSON: {exc}") from exc

    text = data.get("response") if isinstance(data, dict) else None
    if not isinstance(text, str):
        raise OllamaError("Ollama response missing string 'response' field")
    return text
