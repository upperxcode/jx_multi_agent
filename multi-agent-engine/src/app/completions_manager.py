import time
from typing import AsyncIterator, Dict, List, Optional, Any
from collections import OrderedDict
from src.core.interfaces.base import InfillResult
from src.core.models.completion_models import CompletionConfig
from src.core.utils.jx_logs import jx_log
from src.core.utils.language_utils import guess_language, get_default_stops
from src.core.utils.stream_filters import stop_after_max_processing_time
from src.core.engine import CompletionEngine

class CompletionsManager:
    """Gerencia múltiplos provedores de preenchimento de código (Infill) usando interface agnóstica."""
    
    def __init__(self):
        self.providers: Dict[str, Any] = {}
        self._factory = None
        self._config_loader = None
        self._cache = OrderedDict()
        self._max_cache_size = 10
        self.engine: Optional[CompletionEngine] = None
        
        # Estado para Reutilização por Fluxo (Result Reuse)
        self._last_prefix = ""
        self._last_suffix = ""
        self._last_result = ""
        self._last_provider = ""
        self._last_model = ""

    def set_dependencies(self, factory, config_loader):
        """Injeta dependências para criação dinâmica de provedores."""
        self._factory = factory
        self._config_loader = config_loader

    def register_provider(self, name: str, provider: Any):
        """Registra um novo provedor de infill."""
        self.providers[name] = provider

    def list_providers(self) -> List[str]:
        return list(self.providers.keys())

    async def execute_completion(
        self, 
        prefix: str, 
        suffix: str, 
        language: Optional[str] = None,
        provider_name: Optional[str] = None, 
        config: Optional[CompletionConfig] = None,
        template_override: Optional[str] = None
    ) -> AsyncIterator[str]:
        """Executa a completação suportando interfaces agnósticas e legadas."""
        start_time = time.time()
        try:
            p_name = provider_name or "Ollama"
            provider = self.providers.get(p_name)
            
            # Carregamento dinâmico
            if not provider and self._factory and self._config_loader:
                settings = self._config_loader.get_provider_config("llm_providers", p_name.lower())
                if settings:
                    provider = self._factory.create(p_name, settings)
                    if provider:
                        self.register_provider(p_name, provider)

            if not provider:
                if self.providers:
                    provider = self.providers.get("Ollama") or next(iter(self.providers.values()))
                else:
                    yield f"Erro: Provedor '{p_name}' não encontrado."
                    return

            c_config = config or CompletionConfig()
            if template_override:
                c_config.template = template_override
            
            # Idioma e Stops
            lang = language or c_config.language or guess_language(prefix)
            if not c_config.stop:
                c_config.stop = get_default_stops(lang)

            # --- LOG ENTRADA ---
            model_name = c_config.model or "default"
            input_log = prefix.replace("\n", "\\n")[-100:] + " <CURSOR> " + suffix.replace("\n", "\\n")[:100]
            jx_log.info(f"ENTRADA [{model_name}]: {input_log}")

            # --- CACHE & REUSE ---
            cache_key = (prefix, suffix, p_name, model_name)
            
            if p_name == self._last_provider and model_name == self._last_model:
                if prefix.startswith(self._last_prefix) and suffix == self._last_suffix:
                    delta = prefix[len(self._last_prefix):]
                    if self._last_result.startswith(delta):
                        reusable = self._last_result[len(delta):]
                        if reusable.strip():
                            duration_ms = (time.time() - start_time) * 1000
                            jx_log.info(f"SAIDA [{model_name}]: {reusable.replace('\n', '\\n')} (Tempo: {duration_ms:.2f}ms) [REUSE]")
                            yield reusable
                            return

            if cache_key in self._cache:
                result = self._cache.pop(cache_key)
                self._cache[cache_key] = result
                duration_ms = (time.time() - start_time) * 1000
                jx_log.info(f"SAIDA [{model_name}]: {result.replace('\n', '\\n')} (Tempo: {duration_ms:.2f}ms) [CACHE]")
                yield result
                return

            # --- EXECUÇÃO ---
            full_response = ""
            
            if hasattr(provider, "get_completions"):
                options = {
                    "model": model_name,
                    "temperature": c_config.temperature or 0.0,
                    "max_tokens": c_config.max_tokens or 128,
                    "stop": c_config.stop,
                    "stream": True 
                }
                
                async def stream_wrapper():
                    stream = provider.get_completions(prefix, suffix, options)
                    async for res in stream:
                        yield res.text
                
                raw_stream = stream_wrapper()
            else:
                raw_stream = provider.infill(prefix, suffix, c_config)

            # Callback para sinalizar cancelamento por timeout
            def on_timeout():
                jx_log.warn(f"⚠️ [Manager] Timeout de 20s atingido ({model_name}). Enviando sinal de interrupção.")

            max_ms = 20000 
            async for chunk in stop_after_max_processing_time(raw_stream, max_ms, on_stop=on_timeout):
                full_response += chunk
                yield chunk
            
            # --- POS-PROCESSAMENTO & LOG SAIDA ---
            duration_ms = (time.time() - start_time) * 1000
            if full_response.strip() and not ("Erro" in full_response[:10]):
                output_log = full_response.replace("\n", "\\n")
                jx_log.info(f"SAIDA [{model_name}]: {output_log} (Tempo: {duration_ms:.2f}ms)")
                
                self._cache[cache_key] = full_response
                self._last_prefix, self._last_suffix, self._last_result = prefix, suffix, full_response
                self._last_provider, self._last_model = p_name, model_name
                if len(self._cache) > self._max_cache_size:
                    self._cache.popitem(last=False)
                
        except Exception as e:
            jx_log.error(f"Erro no CompletionsManager: {str(e)}")
            yield f"Erro no CompletionsManager: {str(e)}"
