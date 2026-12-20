from fastapi import APIRouter, HTTPException

from app.models.schemas import AgentChatRequest, AgentChatResponse
from app.services.agent import ask_frostguard

router = APIRouter(
    prefix="/api/v1/agent",
    tags=["FrostGuard AI"],
)


@router.post("/chat", response_model=AgentChatResponse)
def chat(data: AgentChatRequest):
    try:
        response = ask_frostguard(data.message, data.context)

        return AgentChatResponse(response=response)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Agent processing failed: {str(exc)}",
        )