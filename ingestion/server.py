import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .service import IngestionService

MAX_BYTES = 20 * 1024 * 1024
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
        if url.path != "/ingest":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BYTES:
                self.send_json(413, {"error": "PDF-ul trebuie să aibă cel mult 20 MB."})
                return
            filename = parse_qs(url.query).get("filename", ["document.pdf"])[0]
            pdf = self.rfile.read(length)
            if len(pdf) != length:
                raise ValueError("Upload incomplet.")
            result = IngestionService().ingest_pdf(pdf, filename)
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
            return
        except Exception as exc:
            print(f"[Ingestion] Eroare: {exc}", flush=True)
            self.send_json(502, {"error": str(exc)})
            return
        self.send_json(200, {
            "id": result["id"],
            "chunks": len(result["chunks"]),
            "dimension": result["dimension"],
            "model": result["model"],
        })


def main() -> None:
    print("Upload PDF: http://127.0.0.1:8001", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", 8001), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
