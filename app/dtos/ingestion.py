from pydantic import BaseModel


class IngestionResponse(BaseModel):
    id: str
    chunks: int
    dimension: int
    model: str
