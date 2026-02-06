import pytest
import json
from unittest.mock import AsyncMock, MagicMock
from src.infra.ai.langgraph.orchestrator import LangGraphOrchestrator
from src.core.models.entities import Task
from src.core.interfaces.i_tool import ITool

@pytest.mark.asyncio
async def test_langgraph_executes_tool_call():
    # 1. Mock do LLM que simula um pedido de ferramenta
    mock_llm = AsyncMock()
    
    # Primeira chamada: pede a ferramenta
    tool_call_json = json.dumps({
        "tool_calls": [{
            "function": {
                "name": "test_tool",
                "arguments": {"arg1": "val1"}
            }
        }]
    })
    
    # Segunda chamada: dá a resposta final
    mock_llm.generate.side_effect = [tool_call_json, "Resposta final baseada na ferramenta"]
    
    # 2. Mock da Ferramenta
    mock_tool = MagicMock(spec=ITool)
    mock_tool.name = "test_tool"
    mock_tool.description = "Test Tool"
    mock_tool.args_schema = {}
    mock_tool.execute = AsyncMock(return_value="Resultado da Ferramenta")
    
    # 3. Setup do Orquestrador
    orchestrator = LangGraphOrchestrator(llm=mock_llm)
    task = Task(id="t1", user_id="u1", prompt="use a ferramenta", context="")
    
    # 4. Execução
    response = await orchestrator.run(task, tools=[mock_tool])
    
    # 5. Asserções
    assert response.output == "Resposta final baseada na ferramenta"
    assert mock_tool.execute.called
    assert mock_llm.generate.call_count == 2
    # Verifica se o resultado da ferramenta foi passado no segundo prompt
    second_prompt = mock_llm.generate.call_args_list[1][1]["prompt"]
    assert "Resultado da Ferramenta" in second_prompt
