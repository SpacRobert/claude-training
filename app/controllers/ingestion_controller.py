from urllib.parse import parse_qs

from app.dtos.ingestion import IngestionResponse
from app.ingestion.service import IngestionService
MAX_BYTES = 20 * 1024 * 1024


def handle_ingest(self, url):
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
        response = IngestionResponse(
            id=result["id"], chunks=len(result["chunks"]),
            dimension=result["dimension"], model=result["model"],
        )
        self.send_json(200, response.model_dump())
    except ValueError as exc:
        self.send_json(400, {"error": str(exc)})
    except Exception as exc:
        print(f"[Ingestion] Eroare: {exc}", flush=True)
        self.send_json(502, {"error": str(exc)})
