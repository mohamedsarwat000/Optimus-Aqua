from fastapi import APIRouter

from app.agents.orchestrator_agent import chat_with_orchestrator_agent
from app.models import ChatRequest

router = APIRouter()


@router.post("")
async def chat_with_orchestrator(payload: ChatRequest) -> dict[str, str]:
    reply = await chat_with_orchestrator_agent(payload.message, payload.day_number)
    return {"reply": reply}
