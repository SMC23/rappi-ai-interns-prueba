"""Modelos Pydantic de request/response de la API."""
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)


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
