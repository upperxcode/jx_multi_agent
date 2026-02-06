from typing import Dict, Type, Any
from src.core.interfaces.i_llm import ILLMProvider
from src.infra.ai.providers.ollama_provider import OllamaProvider
from src.infra.ai.providers.openai_provider import OpenAIProvider
from src.infra.ai.providers.gemini_provider import GeminiProvider

class LLMProviderFactory:
    """
    Factory dinâmica para instanciar provedores de LLM.
    Permite adicionar novos provedores sem modificar a lógica principal.
    """
    _providers: Dict[str, Type[ILLMProvider]] = {
        "ollama": OllamaProvider,
        "openai": OpenAIProvider,
        "gemini": GeminiProvider
    }

    @classmethod
    def get_provider(cls, name: str, settings: Dict[str, Any]) -> ILLMProvider:
        provider_class = cls._providers.get(name.lower())
        if not provider_class:
            raise NotImplementedError(f"Provedor de LLM '{name}' não está registrado na factory.")
        
        return provider_class(settings)

    @classmethod
    def register_provider(cls, name: str, provider_class: Type[ILLMProvider]):
        """Permite registro dinâmico de novos provedores em tempo de execução."""
        cls._providers[name.lower()] = provider_class
