"""HTTP implementation of the OpenAI chat client."""

import json
import urllib.error
import urllib.request
from typing import Any, override

from agents_platform.clients.openai.protocol import OpenAiChat


class HttpOpenAi(OpenAiChat):
    """Calls OpenAI chat completions over HTTPS."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 30,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_seconds = timeout_seconds

    @override
    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
        }
        if tools:
            body["tools"] = tools
        payload = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url="https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=self._timeout_seconds,
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            raise RuntimeError(
                f"OpenAI chat failed with {error.code}"
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise RuntimeError("OpenAI chat is unavailable") from error
        parsed = json.loads(raw)
        choices = parsed.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("OpenAI chat returned no choices")
        message = choices[0].get("message")
        if not isinstance(message, dict):
            raise RuntimeError("OpenAI chat returned no message")
        return message


def provide_http_openai(*, api_key: str) -> OpenAiChat:
    """An OpenAI chat client for this API key."""
    return HttpOpenAi(api_key=api_key)
