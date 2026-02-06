import pytest
from unittest.mock import AsyncMock, MagicMock
from src.infra.ai.langgraph.orchestrator import LangGraphOrchestrator
from src.core.models.entities import Task
from src.core.models.agent import AgentDefinition, AgentPersona

@pytest.mark.asyncio
async def test_orchestrator_context_injection():
    """Verifica se o task.context aparece no system_prompt enviado ao LLM."""
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(return_value="Final Answer")
    
    orchestrator = LangGraphOrchestrator(llm=mock_llm)
    
    task = Task(
        id="1", 
        user_id="u1", 
        prompt="hello",
        context="MEMORIA: O usuario gosta de Python."
    )
    
    agent = AgentDefinition(
        id="test_agent",
        persona=AgentPersona(name="A", role="R", specialty="S", goal="G", backstory="B"),
        tools=[]
    )
    
    # Mock do registry para retornar o agente
    orchestrator.agent_registry = MagicMock()
    orchestrator.agent_registry.get_all_agents.return_value = [agent]
    
    await orchestrator.run(task, tools=[])
    
    # Verifica a chamada do LLM
    args, kwargs = mock_llm.generate.call_args
    system_prompt = kwargs.get("system_prompt", "")
    assert "CONTEXTO DA TAREFA" in system_prompt
    assert "O usuario gosta de Python" in system_prompt

@pytest.mark.asyncio
async def test_orchestrator_iteration_limit():
    """Verifica se o orquestrador respeita o limite (agora 15)."""
    mock_llm = MagicMock()
    # Sempre retorna uma tool call para forçar iterações
    import json
    tool_call = {"tool_calls": [{"function": {"name": "test", "arguments": {}}}]}
    mock_llm.generate = AsyncMock(return_value=json.dumps(tool_call))
    
    orchestrator = LangGraphOrchestrator(llm=mock_llm)
    task = Task(id="1", user_id="u1", prompt="infinite")
    
    # Ferramenta mock para não dar erro na execução
    mock_tool = MagicMock()
    mock_tool.name = "test"
    mock_tool.execute = AsyncMock(return_value="res")
    
    response = await orchestrator.run(task, tools=[mock_tool])
    
    # Deve parar em 15 iterações (limite definido no router)
    assert response.metadata["iterations"] >= 10
    # O limite real no código é 15
    assert response.metadata["iterations"] <= 15
