import json
from collections.abc import Awaitable, Callable

import httpx

from app.dtos.chat import ChatMessage
from app.ollama_settings import Settings

EventCallback = Callable[[dict], Awaitable[None]]


class OllamaClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def chat(
        self, messages: list[ChatMessage], tools: list[dict],
        on_event: EventCallback | None = None,
    ) -> ChatMessage:
        url = f"{self._settings.ollama_base_url}/api/chat"
        payload = {
            "model": self._settings.ollama_model,
            "messages": [message.model_dump(exclude_none=True) for message in messages],
            "tools": tools,
            "stream": True,
            "options": {"temperature": 0.3},
        }
        if self._settings.ollama_think is not None:
            payload["think"] = self._settings.ollama_think
        content = []
        thinking = []
        tool_calls = []
        completed = False
        async with httpx.AsyncClient(timeout=self._settings.ollama_timeout_seconds) as client:
            async with client.stream("POST", url, json=payload) as response:
                if response.is_error:
                    await response.aread()
                    try:
                        detail = response.json().get("error", response.text)
                    except ValueError:
                        detail = response.text
                    raise RuntimeError(
                        f"HTTP {response.status_code}, model {self._settings.ollama_model}: {detail}"
                    )
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line)
                    if "error" in chunk:
                        raise RuntimeError(chunk["error"])
                    message = chunk.get("message", {})
                    for field, parts in (("content", content), ("thinking", thinking)):
                        delta = message.get(field)
                        if delta:
                            parts.append(delta)
                            if on_event:
                                await on_event({"type": field, "text": delta})
                    tool_calls.extend(message.get("tool_calls") or [])
                    if chunk.get("done"):
                        completed = True
                        break
        if not completed:
            raise RuntimeError("Fluxul Ollama s-a încheiat înainte de răspunsul complet.")
        return ChatMessage.model_validate({
            "role": "assistant",
            "content": "".join(content),
            "thinking": "".join(thinking) or None,
            "tool_calls": tool_calls or None,
        })
