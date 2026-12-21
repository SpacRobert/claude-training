import asyncio
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ChatMessage import ChatMessage
from OllamaClient import OllamaClient
from main import SYSTEM_PROMPT, respond
from ollama_settings import load_settings

WEB = Path(__file__).parent / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status: int, data: dict) -> None:
        self.send_data(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def send_event(self, event: dict) -> None:
        self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
        self.wfile.flush()

    def do_GET(self) -> None:
        asset = ASSETS.get(self.path)
        if not asset:
            self.send_error(404)
            return
        filename, content_type = asset
        self.send_data(200, (WEB / filename).read_bytes(), content_type)

    def do_POST(self) -> None:
        if self.path != "/chat":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2_000_000:
                raise ValueError("Dimensiune invalidă a cererii.")
            data = json.loads(self.rfile.read(length))
            message = data["message"]
            if not isinstance(message, str) or not message.strip():
                raise ValueError("Mesajul este gol.")
            history = [ChatMessage.model_validate(item) for item in data.get("history", [])]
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


if __name__ == "__main__":
    print("Deschide http://127.0.0.1:8000 în browser.")
    with ThreadingHTTPServer(("127.0.0.1", 8000), Handler) as server:
        server.serve_forever()
