from typing import Any, Literal

from pydantic import BaseModel


class ToolFunction(BaseModel):
    name: str
    arguments: dict[str, Any]


class ToolCall(BaseModel):
    function: ToolFunction
    type: str | None = None


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] | None = None
    tool_name: str | None = None
    thinking: str | None = None


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []
