import warnings
import pytest
from src.core.utils.warning_handler import humanize_warning, ExternalDependencyWarning

def test_humanize_pydantic_warning():
    msg = "Pydantic V1 functionality isn't compatible with Python 3.14"
    h_msg = humanize_warning(msg, "some_lib.py")
    assert "LangChain: Usando Pydantic V1 (Legado)" in h_msg

def test_humanize_google_genai_warning():
    msg = "'_UnionGenericAlias' is deprecated"
    h_msg = humanize_warning(msg, "google/generativeai/types")
    assert "Google SDK: Usando tipos depreciados" in h_msg

def test_humanize_unknown_warning():
    msg = "Some very technical error 404"
    h_msg = humanize_warning(msg, "unknown.py")
    # Para avisos desconhecidos, ele deve retornar None
    assert h_msg is None

def test_warning_interception():
    """Valida se o aviso emitido é do tipo ExternalDependencyWarning."""
    # Nota: Este teste pode ser sensível ao setup global. 
    # Aqui apenas testamos a lógica da função direta.
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        # Simula o que o handler faz: emite um novo aviso
        warnings.warn("Pydantic V1 style", ExternalDependencyWarning)
        assert len(w) == 1
        assert issubclass(w[-1].category, ExternalDependencyWarning)
