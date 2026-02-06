import pytest
import json
from unittest.mock import MagicMock, patch
from src.infra.ai.providers.gemini_provider import GeminiProvider

@pytest.mark.asyncio
async def test_gemini_provider_generate_basic():
    # Mock do genai.Client
    with patch("google.genai.Client") as MockClient:
        client_instance = MockClient.return_value
        mock_response = MagicMock()
        mock_response.text = "Resposta do Gemini"
        mock_response.candidates = [] # Simula sem candidates para simplificar ou sem function calls
        client_instance.models.generate_content.return_value = mock_response
        
        config = {"api_key": "fake_key", "model": "gemini-1.5-pro"}
        provider = GeminiProvider(config)
        
        result = await provider.generate("Oi")
        assert result == "Resposta do Gemini"

@pytest.mark.asyncio
async def test_gemini_provider_tool_handoff():
    # Valida se o Hand-off para o Security Auditor aparece no contexto
    with patch("google.genai.Client") as MockClient:
        client_instance = MockClient.return_value
        mock_response = MagicMock()
        
        # Simula uma function call retornada pelo Gemini (novo SDK formato)
        mock_part = MagicMock()
        mock_part.function_call.name = "transfer_to_agent"
        mock_part.function_call.args = {"agent_id": "security_auditor", "reason": "Analise o código"}
        
        mock_candidate = MagicMock()
        mock_candidate.content.parts = [mock_part]
        mock_response.candidates = [mock_candidate]
        
        client_instance.models.generate_content.return_value = mock_response
        
        config = {"api_key": "fake_key", "model": "gemini-1.5-pro"}
        provider = GeminiProvider(config)
        
        tools = [{
            "type": "function",
            "function": {
                "name": "transfer_to_agent",
                "description": "Transfere",
                "parameters": {}
            }
        }]
        
        result = await provider.generate("Analise segurança", tools=tools)
        data = json.loads(result)
        
        assert "tool_calls" in data
        assert data["tool_calls"][0]["function"]["name"] == "transfer_to_agent"
        assert data["tool_calls"][0]["function"]["arguments"]["agent_id"] == "security_auditor"
