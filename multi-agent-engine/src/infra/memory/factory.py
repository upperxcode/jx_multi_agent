from typing import Dict, Type, Any
from src.core.interfaces.i_memory import IMemoryProvider
from src.infra.memory.mem0_adapter import Mem0Adapter
from src.infra.memory.in_memory_provider import InMemoryMemoryProvider

class MemoryProviderFactory:
    """
    Factory dinâmica para instanciar provedores de Memória.
    """
    _providers: Dict[str, Type[IMemoryProvider]] = {
        "mem0": Mem0Adapter,
        "in_memory": InMemoryMemoryProvider
    }

    @classmethod
    def get_provider(cls, name: str, settings: Dict[str, Any]) -> IMemoryProvider:
        provider_class = cls._providers.get(name.lower())
        
        # Fallback para in_memory se não encontrado ou disparar erro
        if not provider_class:
            if name.lower() != "in_memory":
                # Poderíamos logar um aviso aqui se tivéssemos acesso ao jx_log
                # mas vamos deixar para o chamador decidir o fallback
                raise NotImplementedError(f"Provedor de Memória '{name}' não está registrado.")
            provider_class = InMemoryMemoryProvider

        return provider_class(settings) if name.lower() == "mem0" else provider_class()

    @classmethod
    def register_provider(cls, name: str, provider_class: Type[IMemoryProvider]):
        cls._providers[name.lower()] = provider_class
