import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from app.controllers.chat_controller import handle_chat
from app.controllers.ingestion_controller import handle_ingest

WEB = Path(__file__).resolve().parent.parent / "web"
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
        url = urlsplit(self.path)
        if url.path == "/ingest":
            handle_ingest(self, url)
        elif url.path == "/chat":
            handle_chat(self)
        else:
            self.send_error(404)
