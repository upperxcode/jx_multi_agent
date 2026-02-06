import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from src.infra.ai.providers.openai_provider import OpenAIProvider

@pytest.mark.asyncio
async def test_openai_provider_generate():
    config = {"api_key": "test_key", "model": "gpt-4o"}
    provider = OpenAIProvider(config)
    
    # Mock do cliente OpenAI
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()
    mock_message.content = "Olá do OpenAI"
    mock_message.tool_calls = None
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    
    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        
        result = await provider.generate("Oi")
        
        assert result == "Olá do OpenAI"
        mock_create.assert_called_once()

@pytest.mark.asyncio
async def test_openai_provider_tool_calls():
    config = {"api_key": "test_key", "model": "gpt-4o"}
    provider = OpenAIProvider(config)
    
    # Mock de tool call
    mock_tool_call = MagicMock()
    mock_tool_call.function.name = "get_weather"
    mock_tool_call.function.arguments = '{"city": "SP"}'
    
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()
    mock_message.content = None
    mock_message.tool_calls = [mock_tool_call]
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    
    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        
        result = await provider.generate("Qual o clima?")
        
        data = json.loads(result)
        assert "tool_calls" in data
        assert data["tool_calls"][0]["function"]["name"] == "get_weather"
