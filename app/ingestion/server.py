import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app.controllers.ingestion_controller import handle_ingest

PAGE = Path(__file__).with_name("upload.html")


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return
        body = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        url = urlsplit(self.path)
        if url.path == "/ingest":
            handle_ingest(self, url)
        else:
            self.send_error(404)


def main() -> None:
    print("Upload PDF: http://127.0.0.1:8001", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", 8001), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
