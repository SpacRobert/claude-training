import json
import os
from urllib.request import Request, urlopen


class EmbeddingService:
    def __init__(self, model: str | None = None, base_url: str | None = None):
        self.model = model or os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")

    def embed_texts(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        if batch_size < 1:
            raise ValueError("batch_size must be positive")
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Each text must be nonempty")

        vectors = []
        dimension = None
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            payload = json.dumps({
                "model": self.model, "input": batch, "truncate": False,
            }).encode()
            request = Request(self.base_url + "/api/embed", data=payload,
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=180) as response:
                batch_vectors = json.load(response)["embeddings"]
            if len(batch_vectors) != len(batch):
                raise ValueError("Ollama returned an unexpected number of embeddings")
            for vector in batch_vectors:
                if not vector or (dimension is not None and len(vector) != dimension):
                    raise ValueError("Ollama returned inconsistent embedding dimensions")
                dimension = len(vector)
                vectors.append(vector)
        return vectors

    def embed_chunks(self, chunks: list[dict], batch_size: int = 16) -> list[dict]:
        vectors = self.embed_texts([chunk["text"] for chunk in chunks], batch_size)
        return [
            {**chunk, "chunk_id": index, "embedding": vector}
            for index, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]
