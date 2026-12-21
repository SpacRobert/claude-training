import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: float


def load_settings() -> Settings:
    timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))
    if timeout <= 0:
        raise ValueError("OLLAMA_TIMEOUT_SECONDS must be greater than zero")

    return Settings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3"),
        ollama_timeout_seconds=timeout,
    )


settings = load_settings()