import os
from pathlib import Path
from uuid import UUID

import psycopg

SCHEMA = Path(__file__).resolve().parent.parent / "vector_store" / "schema.sql"
DIMENSION = 768


class VectorRepository:
    def __init__(self, dsn: str | None = None):
        self.dsn = dsn or os.getenv(
            "DATABASE_URL", "postgresql://rag:local_rag@localhost:5433/rag"
        )

    def initialize(self) -> None:
        with psycopg.connect(self.dsn) as connection:
            connection.execute(SCHEMA.read_text(encoding="utf-8"))

    def clear_documents(self) -> None:
        with psycopg.connect(self.dsn) as connection:
            connection.execute("DELETE FROM documents")

    def save_document(self, document: dict) -> None:
        chunks = document["chunks"]
        if not chunks or any(len(c["embedding"]) != DIMENSION for c in chunks):
            raise ValueError(f"Expected nonempty embeddings of dimension {DIMENSION}")
        with psycopg.connect(self.dsn) as connection:
            connection.execute(
                "INSERT INTO documents (id, filename, embedding_model) VALUES (%s, %s, %s)",
                (UUID(document["id"]), document["filename"], document["model"]),
            )
            with connection.cursor() as cursor:
                cursor.executemany(
                    """INSERT INTO chunks
                       (document_id, chunk_id, content, section, page_start, page_end, embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s::vector)""",
                    [
                        (UUID(document["id"]), c["chunk_id"], c["text"], c.get("section"),
                         c["page_start"], c["page_end"],
                         "[" + ",".join(str(float(v)) for v in c["embedding"]) + "]")
                        for c in chunks
                    ],
                )

    def search(self, embedding: list[float], model: str, limit: int = 5) -> list[dict]:
        if len(embedding) != DIMENSION or limit < 1:
            raise ValueError("Invalid embedding dimension or limit")
        vector = "[" + ",".join(str(float(v)) for v in embedding) + "]"
        with psycopg.connect(self.dsn) as connection:
            rows = connection.execute(
                """SELECT c.document_id, d.filename, c.chunk_id, c.content, c.section,
                          c.page_start, c.page_end, c.embedding <=> %s::vector AS distance
                   FROM chunks c JOIN documents d ON d.id = c.document_id
                   WHERE d.embedding_model = %s
                   ORDER BY c.embedding <=> %s::vector LIMIT %s""",
                (vector, model, vector, limit),
            ).fetchall()
        keys = ("document_id", "filename", "chunk_id", "text", "section",
                "page_start", "page_end", "distance")
        return [dict(zip(keys, row)) for row in rows]

    def delete_document(self, document_id: str) -> None:
        with psycopg.connect(self.dsn) as connection:
            connection.execute("DELETE FROM documents WHERE id = %s", (UUID(document_id),))
