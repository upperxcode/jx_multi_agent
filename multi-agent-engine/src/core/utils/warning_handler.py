import warnings
import sys

# Categoria customizada para nossos avisos humanizados
class ExternalDependencyWarning(UserWarning):
    pass

def humanize_warning(message, filename=""):
    """
    Traduz a mensagem técnica de um aviso para uma versão amigável.
    Retorna a mensagem traduzida ou None se não for um aviso conhecido.
    """
    msg_str = str(message)
    
    if "Pydantic V1 functionality isn't compatible with Python 3.14" in msg_str:
        return "[AVISO EXTERNO] LangChain: Usando Pydantic V1 (Legado) no Python 3.14. (Aguardando atualização da lib)"

    if "'_UnionGenericAlias' is deprecated" in msg_str:
        return "[AVISO EXTERNO] Google SDK: Usando tipos depreciados no Python 3.14. (Aguardando atualização da lib)"

    if "_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET" in msg_str:
        return "[AVISO EXTERNO] Pytest-Asyncio: O escopo do loop de eventos será alterado em versões futuras."
    
    return None

# Controle global para exibir apenas uma vez a mensagem de avisos suprimidos
_suppressed_count = 0

def setup_warning_handler():
    """
    Configura o interceptor de avisos para suprimir ruídos de bibliotecas externas.
    """
    global _suppressed_count
    _original_showwarning = warnings.showwarning

    def _humanized_showwarning(message, category, filename, lineno, file=None, line=None):
        global _suppressed_count
        from src.core.utils.jx_logs import jx_log
        
        # Filtros de supressão (Avisos de pacotes externos)
        is_external = "site-packages" in filename or "venv" in filename
        is_deprecation = issubclass(category, (DeprecationWarning, PendingDeprecationWarning))

        if is_external and is_deprecation:
            if _suppressed_count == 0:
                jx_log.print("[INFO] Notas técnicas de bibliotecas externas foram suprimidas para limpeza do terminal.", color="gray")
            _suppressed_count += 1
            return

        # Busca humanização específica se não for suprimido
        friendly = humanize_warning(message, filename)
        if friendly:
            jx_log.warn(friendly)
            return

        # Se não for externo ou não for depreciação, mostra normalmente
        _original_showwarning(message, category, filename, lineno, file, line)

    warnings.showwarning = _humanized_showwarning
    # Silencia também via filtros globais para garantir algumas libs que ignoram o showwarning
    warnings.filterwarnings("ignore", category=DeprecationWarning, module="websockets")
    warnings.filterwarnings("ignore", category=DeprecationWarning, module="uvicorn")
    warnings.filterwarnings("ignore", category=DeprecationWarning, module="backoff")
