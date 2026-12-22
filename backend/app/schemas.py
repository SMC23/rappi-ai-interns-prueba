"""Modelos Pydantic de request/response de la API."""
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


MAX_MESSAGE_CHARS = 500


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=6000)  # las respuestas del asistente pueden ser largas


class ChatRequest(BaseModel):
    message: str = Field(max_length=MAX_MESSAGE_CHARS)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El mensaje está vacío.")
        return v


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any]
    result: Any
    ok: bool


class Verification(BaseModel):
    """Cifras de la respuesta que no aparecen en ningún resultado de herramienta."""
    verified: bool
    numbers_checked: int = 0  # 0 = la respuesta no tiene cifras
    unverified_numbers: list[str]


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCall]
    verification: Verification
    model: str  # modelo que respondió realmente
    fallback_used: bool = False


class InsightItem(BaseModel):
    title: str
    detail: str


class InsightsResponse(BaseModel):
    findings: list[InsightItem]
    actions: list[InsightItem]
    tool_calls: list[ToolCall]
    verification: Verification
    raw: str | None = None  # texto crudo si el modelo no devolvió JSON válido
    model: str  # modelo que respondió realmente
    fallback_used: bool = False
