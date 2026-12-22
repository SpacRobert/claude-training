import json
import os
from urllib.request import Request, urlopen


class EmbeddingService:
    def __init__(self, model: str | None = None, base_url: str | None = None):
        self.model = model or os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")

    def embed_chunks(self, chunks: list[dict], batch_size: int = 16) -> list[dict]:
        if batch_size < 1:
            raise ValueError("batch_size must be positive")
        results = []
        dimension = None
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]
            texts = [chunk["text"] for chunk in batch]
            if any(not isinstance(text, str) or not text.strip() for text in texts):
                raise ValueError("Each chunk must contain nonempty text")
            payload = json.dumps({
                "model": self.model, "input": texts, "truncate": False,
            }).encode()
            request = Request(self.base_url + "/api/embed", data=payload,
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=180) as response:
                vectors = json.load(response)["embeddings"]
            if len(vectors) != len(batch):
                raise ValueError("Ollama returned an unexpected number of embeddings")
            for index, (chunk, vector) in enumerate(zip(batch, vectors), start):
                if not vector or (dimension is not None and len(vector) != dimension):
                    raise ValueError("Ollama returned inconsistent embedding dimensions")
                dimension = len(vector)
                results.append({**chunk, "chunk_id": index, "embedding": vector})
        return results
