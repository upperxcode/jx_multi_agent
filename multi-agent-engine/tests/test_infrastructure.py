import pytest
import os
import httpx
from unittest.mock import AsyncMock, patch
from src.infra.adapters.knowledge_reader_adapter import KnowledgeReaderAdapter
from src.infra.memory.in_memory_provider import InMemoryMemoryProvider
from src.core.models.config_loader import ConfigLoader
from src.core.models.agent import KnowledgeSource

# --- Testes KnowledgeReaderAdapter ---

@pytest.mark.asyncio
async def test_knowledge_reader_file(tmp_path):
    """Testa leitura de arquivo local."""
    d = tmp_path / "sub"
    d.mkdir()
    f = d / "test.md"
    f.write_text("conteudo secreto", encoding="utf-8")
    
    reader = KnowledgeReaderAdapter()
    source = KnowledgeSource(type="file", path=str(f))
    
    content = await reader.read(source)
    assert content == "conteudo secreto"

@pytest.mark.asyncio
async def test_knowledge_reader_link():
    """Testa leitura de link via HTTP."""
    reader = KnowledgeReaderAdapter()
    source = KnowledgeSource(type="link", path="http://example.com")
    
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = "conteudo web"
        mock_get.return_value.raise_for_status = lambda: None
        
        content = await reader.read(source)
        assert "conteudo web" in content

# --- Testes InMemoryMemoryProvider ---

@pytest.mark.asyncio
async def test_in_memory_provider():
    """Testa adição e busca básica na memória volátil."""
    mem = InMemoryMemoryProvider()
    user_id = "user123"
    
    await mem.add("Python é vida", user_id)
    await mem.add("Java é verboso", user_id)
    
    # Busca por palavra-chave
    results = await mem.search("Python", user_id)
    assert len(results) >= 1
    assert "Python é vida" in results[0]["text"]
    
    # Busca por outro usuário (não deve retornar nada)
    results_other = await mem.search("Python", "outro_user")
    assert len(results_other) == 0

# --- Testes ConfigLoader ---

def test_config_loader(tmp_path):
    """Testa carregamento de configurações do JSON."""
    config_data = {
        "active_llm": "mock_llm",
        "llm_providers": {
            "mock_llm": {"model": "test-v1"}
        }
    }
    import json
    (tmp_path / "settings.json").write_text(json.dumps(config_data))
    
    loader = ConfigLoader(override_paths=[str(tmp_path)], run_bootstrap=False)
    assert loader.active_llm == "mock_llm"
    settings = loader.get_provider_config("llm_providers", "mock_llm")
    assert settings["model"] == "test-v1"
