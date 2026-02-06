import pytest
import json
from unittest.mock import AsyncMock, MagicMock
from src.infra.ai.langgraph.orchestrator import LangGraphOrchestrator
from src.core.models.entities import Task
from src.core.models.agent import AgentDefinition, AgentPersona

@pytest.mark.asyncio
async def test_multi_agent_handoff_flow():
    # 1. Setup de Agentes
    tech_lead = AgentDefinition(
        id="tech_lead",
        persona=AgentPersona(name="Alex", role="Lead", specialty="Dev", goal="Fix", backstory="Exp"),
        tools=["shell"]
    )
    devops = AgentDefinition(
        id="devops",
        persona=AgentPersona(name="Jordan", role="DevOps", specialty="Cloud", goal="Deploy", backstory="Exp"),
        tools=["shell"]
    )
    
    # Mock do Registry
    mock_registry = MagicMock()
    mock_registry.get_all_agents.return_value = [tech_lead, devops]
    
    # 2. Mock do LLM para o Fluxo de Handoff
    mock_llm = AsyncMock()
    
    # Primeira chamada (Alex): Pede handoff
    handoff_call = json.dumps({
        "tool_calls": [{
            "function": {
                "name": "transfer_to_agent",
                "arguments": {"agent_id": "devops", "reason": "Preciso de Docker"}
            }
        }]
    })
    
    # Segunda chamada (Jordan): Resposta final
    mock_llm.generate.side_effect = [handoff_call, "Vou criar o Dockerfile agora."]
    
    # 3. Orquestrador
    orchestrator = LangGraphOrchestrator(llm=mock_llm, agent_registry=mock_registry)
    task = Task(id="t_handoff", user_id="u1", prompt="Crie um dockerfile", metadata={"agent_id": "tech_lead"})
    
    # 4. Execução
    response = await orchestrator.run(task, tools=[])
    
    # 5. Asserções
    assert response.metadata["last_agent"] == "devops"
    assert response.output == "Vou criar o Dockerfile agora."
    assert mock_llm.generate.call_count == 2
    
    # Verifica se o segundo prompt mencionou a persona do Jordan
    second_call_sys_prompt = mock_llm.generate.call_args_list[1][1]["system_prompt"]
    assert "Jordan" in second_call_sys_prompt
    assert "DevOps" in second_call_sys_prompt
