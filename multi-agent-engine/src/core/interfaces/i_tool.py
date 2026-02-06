from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

class ITool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @property
    @abstractmethod
    def args_schema(self) -> Dict[str, Any]:
        """Retorna o schema JSON dos argumentos (OpenAI/Ollama style)."""
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Executa a lógica da ferramenta."""
        pass
