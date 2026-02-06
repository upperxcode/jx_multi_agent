import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from src.infra.ai.providers.ollama_provider import OllamaProvider

@pytest.fixture
def provider():
    return OllamaProvider({"model": "test-model", "base_url": "http://test-url"})

@pytest.mark.asyncio
async def test_ollama_generate_text(provider):
    """Testa geração de texto simples."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"message": {"content": "Hello world"}}
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        res = await provider.generate("hi")
        assert res == "Hello world"

@pytest.mark.asyncio
async def test_ollama_generate_native_tool_call(provider):
    """Testa detecção e normalização de tool_calls nativas (formato plano)."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {
            "tool_calls": [
                {"name": "test_tool", "arguments": {"arg1": 1}}
            ]
        }
    }
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        res = await provider.generate("use tool")
        data = json.loads(res)
        assert "tool_calls" in data
        assert data["tool_calls"][0]["function"]["name"] == "test_tool"
        assert data["tool_calls"][0]["function"]["arguments"]["arg1"] == 1

@pytest.mark.asyncio
async def test_ollama_generate_heuristic_json_tool_call(provider):
    """Testa a heurística para detectar JSON de tool call no content."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {
            "content": '{"name": "heuristic_tool", "arguments": {"key": "val"}}'
        }
    }
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        res = await provider.generate("run heuristic")
        data = json.loads(res)
        assert "tool_calls" in data
        assert data["tool_calls"][0]["function"]["name"] == "heuristic_tool"
        assert data["tool_calls"][0]["function"]["arguments"]["key"] == "val"

@pytest.mark.asyncio
async def test_ollama_generate_normal_openai_format(provider):
    """Garante que se já vier no formato OpenAI, ele não quebra."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {
            "tool_calls": [
                {
                    "type": "function",
                    "function": {"name": "clean_tool", "arguments": {}}
                }
            ]
        }
    }
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        res = await provider.generate("clean")
        data = json.loads(res)
        assert data["tool_calls"][0]["function"]["name"] == "clean_tool"
