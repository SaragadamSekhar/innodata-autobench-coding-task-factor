"""Minimal OpenAI-compatible chat client using the Python standard library."""
import json
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    pass


class ChatClient:
    def __init__(self, api_key: str | None, base_url: str, model: str):
        self.api_key, self.base_url, self.model = api_key, base_url, model

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def complete(self, system: str, user: str, temperature: float = 0.2) -> str:
        if not self.enabled:
            raise LLMError("OPENAI_API_KEY is not configured")
        body = json.dumps({
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                payload = json.loads(response.read().decode())
            return payload["choices"][0]["message"]["content"]
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc
