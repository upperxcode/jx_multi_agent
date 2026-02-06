from abc import ABC, abstractmethod
from typing import AsyncIterator
from src.core.models.completion_models import CompletionConfig

class IInfillProvider(ABC):
    """Interface para provedores de preenchimento (infill) de código."""
    
    @abstractmethod
    def infill(
        self, 
        prefix: str, 
        suffix: str, 
        config: CompletionConfig
    ) -> AsyncIterator[str]:
        """Gera o código que preenche o espaço entre prefix e suffix."""
        pass
