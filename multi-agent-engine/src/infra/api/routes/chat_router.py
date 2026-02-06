from fastapi import APIRouter
from pydantic import BaseModel
from src.core.utils.engine_state import engine

router = APIRouter(prefix="/chat", tags=["Chat"])

class ChatRequest(BaseModel):
    user_id: str
    prompt: str
    agent_id: str = "tech_lead"

@router.post("")
async def chat(request: ChatRequest):
    agent_def = engine["registry"].get_agent(request.agent_id)
    response = await engine["agent_manager"].execute_request(request.user_id, request.prompt, agent_def)
    return response
