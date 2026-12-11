"""Minimal Groq chat client. The key is read from the environment or the local .env file."""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests
from dotenv import dotenv_values

URL = "https://api.groq.com/openai/v1/chat/completions"
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
KEY_NAMES = ("GROQ_API_KEY", "groq_api")


class LLMError(RuntimeError):
    """The provider could not be used. This says nothing about the agent's ability."""


class BadReply(RuntimeError):
    """The model produced a reply the provider rejected, such as a malformed tool call."""


def api_key() -> str:
    values = {**dotenv_values(ENV_FILE), **os.environ}
    for name in KEY_NAMES:
        if values.get(name):
            return values[name].strip()
    raise LLMError(f"no Groq key: set one of {KEY_NAMES} in {ENV_FILE}")


class GroqClient:
    def __init__(self, model: str, temperature: float = 0.0, reasoning_effort: str | None = "medium",
                 max_wait: float = 120.0, attempts: int = 8):
        self.model = model
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self.max_wait = max_wait
        self.attempts = attempts
        self._key = api_key()

    def chat(self, messages: list, tools: list) -> tuple:
        """Return (assistant message, total tokens). Waits through short rate limits."""
        body = {"model": self.model, "messages": messages, "tools": tools, "temperature": self.temperature}
        if self.reasoning_effort:
            body["reasoning_effort"] = self.reasoning_effort
        problem = "no attempt made"
        for attempt in range(self.attempts):
            try:
                reply = requests.post(URL, json=body, timeout=120,
                                      headers={"Authorization": f"Bearer {self._key}"})
            except requests.RequestException as exc:
                problem = type(exc).__name__
                time.sleep(2 ** min(attempt, 5))
                continue
            if reply.ok:
                data = reply.json()
                return data["choices"][0]["message"], data.get("usage", {}).get("total_tokens", 0)
            problem = f"HTTP {reply.status_code}: {reply.text[:300]}"
            if reply.status_code == 429:
                wait = float(reply.headers.get("retry-after", 30))
                if wait > self.max_wait:
                    raise LLMError(f"rate limit: retry in {wait:.0f} s. Run again later to resume.")
                time.sleep(wait + 1)
            elif reply.status_code >= 500:
                time.sleep(2 ** min(attempt, 5))
            elif reply.status_code == 400 and "tool_use_failed" in reply.text:
                raise BadReply(problem)
            else:
                raise LLMError(problem)
        raise LLMError(f"gave up after {self.attempts} attempts: {problem}")
