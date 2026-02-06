from abc import ABC, abstractmethod
from src.core.models.agent import KnowledgeSource

class IKnowledgeReader(ABC):
    @abstractmethod
    async def read(self, source: KnowledgeSource) -> str:
        """Lê o conteúdo de uma fonte de conhecimento (arquivo ou link)."""
        pass
