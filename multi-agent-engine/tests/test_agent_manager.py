import pytest
from unittest.mock import AsyncMock, MagicMock, ANY
from src.app.agent_manager import AgentManager
from src.core.models.entities import Task, AgentResponse
from src.core.models.agent import AgentDefinition, AgentPersona

@pytest.mark.asyncio
async def test_agent_manager_executes_workflow():
    # Mocks
    mock_orchestrator = MagicMock()
    mock_orchestrator.run = AsyncMock()
    
    mock_memory = AsyncMock()
    mock_memory.search.return_value = [{"text": "fato antigo"}]
    
    mock_knowledge = AsyncMock()
    mock_knowledge.read.return_value = "conhecimento extra"
    
    # Setup
    manager = AgentManager(
        orchestrator=mock_orchestrator,
        memory=mock_memory,
        knowledge_reader=mock_knowledge,
        tools_registry={}
    )
    
    agent_persona = AgentPersona(name="AI", role="Assistant", specialty="None", goal="Help")
    agent_def = AgentDefinition(id="ai", persona=agent_persona, knowledge_sources=[MagicMock()])
    
    # Mock return response
    mock_orchestrator.run.return_value = AgentResponse(
        task_id="123", 
        output="sucesso", 
        should_remember=True, 
        extracted_facts=["fato novo"]
    )
    
    # Execute
    response = await manager.execute_request(user_id="user1", prompt="ola", agent_def=agent_def)
    
    # Assertions
    assert response.output == "sucesso"
    mock_memory.search.assert_called_once()
    mock_knowledge.read.assert_called()
    mock_orchestrator.run.assert_called_once_with(ANY, tools=[])
    mock_memory.add.assert_called_with(data="fato novo", user_id="user1", metadata={"task_id": ANY})
