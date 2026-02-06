from abc import ABC, abstractmethod
from typing import AsyncIterator, List, Optional
from pydantic import BaseModel

class InfillResult(BaseModel):
    """Representação de um token ou fragmento de resposta do modelo."""
    text: str
    done: bool = False

class CodeInfillProvider(ABC):
    """Interface agnóstica para provedores de completação (Infill)."""
    
    @abstractmethod
    def get_completions(
        self, 
        prefix: str, 
        suffix: str, 
        options: dict
    ) -> AsyncIterator[InfillResult]:
        """Gera sugestões baseadas no contexto antes e depois do cursor."""
        pass
