from abc import ABC, abstractmethod
from typing import List
from src.core.models.entities import Task, AgentResponse
from src.core.interfaces.i_tool import ITool

class IGraphOrchestrator(ABC):
    @abstractmethod
    async def run(self, task: Task, tools: List[ITool] = []) -> AgentResponse:
        """Executa o fluxo do grafo de agentes baseado em uma Task e ferramentas disponíveis."""
        pass
