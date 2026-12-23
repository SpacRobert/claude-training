import json
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from app.chunking import ChunkingService
from app.embeddings import EmbeddingService
from app.vector_store import VectorStore


class IngestionService:
    def __init__(self, output_dir: Path | None = None):
        self.chunker = ChunkingService()
        self.embedder = EmbeddingService()
        self.vector_store = VectorStore()
        self.output_dir = output_dir or Path(__file__).parent / "result"

    def ingest_pdf(self, pdf: bytes, filename: str) -> dict:
        if not pdf.lstrip().startswith(b"%PDF-"):
            raise ValueError("Fișierul nu este un PDF.")

        with NamedTemporaryFile(suffix=".pdf") as temporary:
            temporary.write(pdf)
            temporary.flush()
            chunks = self.chunker.chunk_pdf(temporary.name, method="structure")

        if not chunks:
            raise ValueError("PDF-ul nu conține text extractibil. Poate necesita OCR.")

        print(f"[Chunking] {filename}: {len(chunks)} chunkuri", flush=True)
        for index, chunk in enumerate(chunks):
            print(f"\nChunk {index} | pagini {chunk.page_start}-{chunk.page_end} | {chunk.section}", flush=True)
            print(chunk.text, flush=True)

        print(f"\n[Embedding] Model {self.embedder.model}…", flush=True)
        embedded = self.embedder.embed_chunks([asdict(chunk) for chunk in chunks])
        result = {
            "id": uuid4().hex,
            "filename": filename,
            "model": self.embedder.model,
            "dimension": len(embedded[0]["embedding"]),
            "chunks": embedded,
        }
        self.vector_store.save_document(result)
        print(f"[PostgreSQL] Document salvat: {result['id']}", flush=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"{result['id']}.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        for chunk in embedded:
            print(f"Embedding {chunk['chunk_id']}: {chunk['embedding']}", flush=True)
        print(f"[Ingestion] Rezultat salvat în {path}", flush=True)
        return result
