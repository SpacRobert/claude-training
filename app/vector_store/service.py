from app.repositories.vector_repository import DIMENSION, VectorRepository


class VectorStore:
    def __init__(self, dsn: str | None = None):
        self.repository = VectorRepository(dsn)

    def initialize(self) -> None:
        self.repository.initialize()

    def clear_documents(self) -> None:
        self.repository.clear_documents()

    def save_document(self, document: dict) -> None:
        self.repository.save_document(document)

    def search(self, embedding: list[float], model: str, limit: int = 5) -> list[dict]:
        return self.repository.search(embedding, model, limit)

    def delete_document(self, document_id: str) -> None:
        self.repository.delete_document(document_id)
