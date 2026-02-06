import pytest
import os
import json
from src.core.models.config_loader import ConfigLoader
from src.core.models.agent_registry import AgentRegistry

def test_config_loader_loads_settings(tmp_path):
    # Setup: Simulando uma pasta de config
    settings_data = {
        "active_llm": "mock_llm",
        "llm_providers": {
            "mock_llm": {"key": "val"}
        }
    }
    (tmp_path / "settings.json").write_text(json.dumps(settings_data))
    
    # Test: Passamos o tmp_path como único caminho de prioridade e pulamos bootstrap
    loader = ConfigLoader(override_paths=[str(tmp_path)], run_bootstrap=False)
    assert loader.active_llm == "mock_llm"
    assert loader.get_provider_config("llm_providers", "mock_llm") == {"key": "val"}

def test_agent_registry_loads_agents(tmp_path):
    # Setup: Simulando estrutura [base]/agents/[agente].json
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    agent_data = {
        "id": "test_id",
        "persona": {
            "name": "Test",
            "role": "Tester",
            "specialty": "Testing",
            "goal": "Test everything"
        },
        "knowledge_sources": []
    }
    (agents_dir / "test_agent.json").write_text(json.dumps(agent_data))
    
    # Test
    registry = AgentRegistry(config_paths=[str(tmp_path)])
    agent = registry.get_agent("test_id")
    assert agent.persona.name == "Test"
    assert agent.id == "test_id"
