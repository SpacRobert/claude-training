import httpx

from ChatMessage import ChatMessage
from ollama_settings import Settings


class OllamaClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def chat(self, messages: list[ChatMessage], tools: list[dict]) -> ChatMessage:
        url = f"{self._settings.ollama_base_url}/api/chat"
        payload = {
            "model": self._settings.ollama_model,
            "messages": [message.model_dump(exclude_none=True) for message in messages],
            "tools": tools,
            "stream": False,
            "options": {"temperature": 0.3},
        }
        async with httpx.AsyncClient(timeout=self._settings.ollama_timeout_seconds) as client:
            response = await client.post(url, json=payload)
            if response.is_error:
                try:
                    detail = response.json().get("error", response.text)
                except ValueError:
                    detail = response.text
                raise RuntimeError(
                    f"HTTP {response.status_code}, model {self._settings.ollama_model}: {detail}"
                )
            response.raise_for_status()
        return ChatMessage.model_validate(response.json()["message"])
