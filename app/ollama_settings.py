import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: float
    ollama_think: bool | str | None = True


def load_settings() -> Settings:
    timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))
    if timeout <= 0:
        raise ValueError("OLLAMA_TIMEOUT_SECONDS must be greater than zero")

    think_value = os.getenv("OLLAMA_THINK", "true").lower()
    think_options = {"true": True, "false": False, "default": None,
                     "low": "low", "medium": "medium", "high": "high"}
    if think_value not in think_options:
        raise ValueError("OLLAMA_THINK must be true, false, default, low, medium or high")
    return Settings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3"),
        ollama_timeout_seconds=timeout,
        ollama_think=think_options[think_value],
    )


settings = load_settings()
