import asyncio
import json

from app.dtos.chat import ChatMessage, ChatRequest
from app.OllamaClient import OllamaClient
from app.main import SYSTEM_PROMPT, respond
from app.ollama_settings import load_settings


def handle_chat(self):
    try:
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 2_000_000:
            raise ValueError("Dimensiune invalidă a cererii.")
        data = json.loads(self.rfile.read(length))
        request = ChatRequest.model_validate(data)
        message = request.message
        if not message.strip():
            raise ValueError("Mesajul este gol.")
        history = request.history
        messages = [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            *history,
            ChatMessage(role="user", content=message),
        ]
    except (ValueError, KeyError, TypeError) as exc:
        self.send_json(400, {"error": str(exc)})
        return

    self.send_response(200)
    self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
    self.send_header("Cache-Control", "no-cache")
    self.send_header("Connection", "close")
    self.end_headers()
    self.close_connection = True

    async def emit(event: dict) -> None:
        self.send_event(event)

    try:
        answer = asyncio.run(respond(OllamaClient(load_settings()), messages, emit))
        self.send_event({
            "type": "done",
            "answer": answer,
            "history": [item.model_dump(exclude_none=True) for item in messages[1:]],
        })
    except (BrokenPipeError, ConnectionResetError):
        return
    except Exception as exc:
        try:
            self.send_event({"type": "error", "error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass

