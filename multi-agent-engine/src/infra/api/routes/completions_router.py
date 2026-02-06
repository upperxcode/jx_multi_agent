import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from src.core.models.completion_models import CompletionConfig
from src.core.utils.engine_state import engine

router = APIRouter(prefix="/completions", tags=["Completions"])

class CompletionRequest(BaseModel):
    prefix: str
    suffix: str
    language: Optional[str] = None
    provider: Optional[str] = "Ollama"
    template: Optional[str] = None # Suporte no topo para conveniência
    config: Optional[CompletionConfig] = None

@router.post("")
async def completions(request: CompletionRequest):
    manager = engine["completions_manager"]
    
    # Mergimos o template do request com o do config se necessário
    request_template = request.template or (request.config.template if request.config else None)
    
    # Criamos o gerador async para o StreamingResponse
    async def stream_generator():
        # execute_completion retorna o AsyncIterator diretamente
        iterator = manager.execute_completion(
            prefix=request.prefix,
            suffix=request.suffix,
            language=request.language,
            provider_name=request.provider,
            config=request.config,
            template_override=request_template
        )
        async for chunk in iterator:
            yield chunk

    return StreamingResponse(stream_generator(), media_type="text/plain")
@router.get("/models/ollama")
async def get_ollama_models():
    """Proxy para buscar modelos do Ollama local e evitar CORS no front."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:11434/api/tags", timeout=5.0)
            if response.status_code == 200:
                return response.json()
    except Exception:
        pass
    return {"models": []}
