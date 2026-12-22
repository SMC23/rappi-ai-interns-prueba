"""Endpoints de IA: chat con herramientas e insights automáticos."""
from fastapi import APIRouter, HTTPException

from ..agent import AgentError, generate_insights, run_agent
from ..schemas import ChatRequest, ChatResponse, InsightsResponse

router = APIRouter(prefix="/api", tags=["ai"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        return run_agent(req.message, [m.model_dump() for m in req.history])
    except AgentError as e:
        raise HTTPException(status_code=e.status, detail=str(e)) from e


@router.post("/insights", response_model=InsightsResponse)
def insights():
    try:
        return generate_insights()
    except AgentError as e:
        raise HTTPException(status_code=e.status, detail=str(e)) from e
