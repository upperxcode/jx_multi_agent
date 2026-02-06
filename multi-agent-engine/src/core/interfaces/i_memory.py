from abc import ABC, abstractmethod
from typing import List, Optional, Any

class IMemoryProvider(ABC):
    @abstractmethod
    async def add(self, data: str, user_id: str, metadata: Optional[dict] = None) -> None:
        """Armazena uma nova informação ou fato."""
        pass

    @abstractmethod
    async def search(self, query: str, user_id: str, limit: int = 5) -> List[Any]:
        """Busca memórias relevantes baseadas em uma consulta semântica."""
        pass

    @abstractmethod
    async def get_all(self, user_id: str) -> List[Any]:
        """Retorna o histórico completo de fatos de um usuário."""
        pass
