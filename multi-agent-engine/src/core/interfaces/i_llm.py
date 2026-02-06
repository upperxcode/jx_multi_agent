from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class ILLMProvider(ABC):
    @abstractmethod
    async def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """Gera uma resposta textual, opcionalmente usando ferramentas."""
        pass

    @abstractmethod
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """Mantém uma conversa baseada em um histórico de mensagens."""
        pass
