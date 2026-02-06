from typing import Dict, Any, Optional
from src.infra.ai.completions.ollama_infill import OllamaInfillProvider
from src.infra.ai.completions.mistral_infill import MistralInfillProvider
from src.infra.ai.completions.llamacpp_infill import LlamaCppInfillProvider
from src.infra.ai.completions.openai_infill import OpenAIInfillProvider

class InfillProviderFactory:
    """Factory para criar instâncias de provedores de infill (CodeInfillProvider ou IInfillProvider)."""
    
    @staticmethod
    def create(provider_type: str, settings: Dict[str, Any]) -> Optional[Any]:
        """Cria um provedor de infill baseado no tipo solicitado."""
        p_type = provider_type.lower()
        if p_type == "ollama":
            # Novo Provedor Agnóstico & Legado (Consolidado)
            return OllamaInfillProvider(settings)
        elif p_type == "mistral":
            return MistralInfillProvider(settings)
        elif p_type == "llamacpp":
            return LlamaCppInfillProvider(settings)
        elif "openai" in p_type:
            return OpenAIInfillProvider(settings)
        
        return None
