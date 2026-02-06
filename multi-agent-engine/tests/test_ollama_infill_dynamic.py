import asyncio
import json
import os
import sys
from typing import AsyncIterator
from unittest.mock import MagicMock, patch, AsyncMock

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.infra.ai.completions.ollama_infill import OllamaInfillProvider
from src.core.models.completion_models import CompletionConfig
from src.infra.ai.completions.model_capabilities_registry import ModelCapabilitiesRegistry

async def test_registry_persistence():
    registry_path = "test_model_capabilities.json"
    if os.path.exists(registry_path):
        os.remove(registry_path)
    
    registry = ModelCapabilitiesRegistry(storage_path=registry_path)
    
    # Initial state
    assert registry.get_supports_insert("model-1") is None
    
    # Update
    registry.set_supports_insert("model-1", True)
    assert registry.get_supports_insert("model-1") is True
    
    # Persistence check
    registry2 = ModelCapabilitiesRegistry(storage_path=registry_path)
    assert registry2.get_supports_insert("model-1") is True
    
    os.remove(registry_path)
    print("✅ test_registry_persistence passed")

async def test_ollama_fallback_logic():
    # Setup
    registry_path = "test_model_capabilities_fallback.json"
    if os.path.exists(registry_path):
        os.remove(registry_path)
        
    config = {"base_url": "http://mock-url", "model": "test-model"}
    provider = OllamaInfillProvider(config)
    provider.registry.storage_path = registry_path # Use our test registry path
    
    # Mock responses
    mock_response_fail = MagicMock()
    mock_response_fail.status_code = 400
    mock_response_fail.aread = AsyncMock(return_value=b'does not support insert')
    
    mock_response_success = MagicMock()
    mock_response_success.status_code = 200
    
    async def mock_iter_lines():
        yield json.dumps({"response": "completion content"}).encode()
    
    mock_response_success.aiter_lines = MagicMock(return_value=mock_iter_lines())

    prefix = "def hello():"
    suffix = "return 'world'"
    comp_config = CompletionConfig(model="test-model")

    # PATCH: httpx.AsyncClient.stream e httpx.AsyncClient.post
    
    mock_post_resp = MagicMock()
    mock_post_resp.status_code = 200
    mock_post_resp.json = MagicMock(return_value={
        "capabilities": ["completion", "insert"],
        "parameters": 'stop "<|file_separator|>"\nstop "<|endoftext|>"',
        "details": {"families": ["gemma"]}
    })

    with patch("httpx.AsyncClient.post", AsyncMock(return_value=mock_post_resp)), \
         patch("httpx.AsyncClient.stream") as mock_stream:
        # Step 1: Initial call (unknown model) -> fails with 400 -> fallback -> success
        
        # Define context manager behavior
        class MockAsyncContextManager:
            def __init__(self, response):
                self.response = response
            async def __aenter__(self):
                return self.response
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass
        
        mock_stream.side_effect = [
            MockAsyncContextManager(mock_response_fail),
            MockAsyncContextManager(mock_response_success)
        ]
        
        results = []
        async for chunk in provider.infill(prefix, suffix, comp_config):
            results.append(chunk)
        
        assert results == ["completion content"]
        assert provider.registry.get_supports_insert("test-model") is False
        print("✅ Fallback triggered and registry updated correctly")

    # Step 2: Second call (known unsupported) -> transpile direct -> success
    with patch("httpx.AsyncClient.post", AsyncMock(return_value=mock_post_resp)), \
         patch("httpx.AsyncClient.stream") as mock_stream:
        mock_stream.return_value = MockAsyncContextManager(mock_response_success)
        
        # Reset iterator for second run
        async def mock_iter_lines_2():
            yield json.dumps({"response": "completion content"}).encode()
        mock_response_success.aiter_lines.return_value = mock_iter_lines_2()
        
        results = []
        async for chunk in provider.infill(prefix, suffix, comp_config):
            results.append(chunk)
            
        assert results == ["completion content"]
        # Ensure only one request was made (direct transpilation)
        assert mock_stream.call_count == 1
        print("✅ Direct transpilation for known unsupported model passed")

    if os.path.exists(registry_path):
        os.remove(registry_path)

if __name__ == "__main__":
    asyncio.run(test_registry_persistence())
    asyncio.run(test_ollama_fallback_logic())
