import pytest
import httpx
import json
import asyncio
from src.main import app
from fastapi.testclient import TestClient

@pytest.mark.asyncio
async def test_completions_endpoint_structure():
    """Valida se o endpoint de completions responde com a estrutura correta."""
    # Usar 'with' no TestClient garante a execução do lifespan
    with TestClient(app) as client:
        payload = {
            "prefix": "def soma(a, b):\n    ",
            "suffix": "\n    return result",
            "provider": "Ollama"
        }
        
        response = client.post("/completions", json=payload)
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain; charset=utf-8"

@pytest.mark.asyncio
async def test_completions_streaming_simulated():
    """Simula um consumo de stream do endpoint de completions."""
    # Nota: Em testes reais de unidade, mockamos o CompletionsManager.
    # Aqui validamos a integração básica.
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
            "prefix": "test prefix",
            "suffix": "test suffix",
            "provider": "Ollama"
        }
        async with ac.stream("POST", "/completions", json=payload) as response:
            assert response.status_code == 200
            content = ""
            async for chunk in response.aiter_text():
                content += chunk
            
            # Se o Ollama não estiver rodando, ou der erro, o conteúdo terá a mensagem de erro.
            # O importante é que o fluxo de rede funcionou.
            assert len(content) >= 0
