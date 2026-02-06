import pytest
import warnings
from src.core.utils.warning_handler import setup_warning_handler, humanize_warning

def pytest_configure(config):
    setup_warning_handler()

def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """
    Substitui o sumário técnico do Pytest por um reporte humanizado.
    Como usamos --disable-warnings, o Pytest não emitirá o sumário padrão,
    então nós assumimos a responsabilidade de reportar TUDO.
    """
    if "warnings" in terminalreporter.stats:
        warnings_stats = terminalreporter.stats["warnings"]
        
        known_friendly = []
        unknown_technical = []
        
        # Filtramos o que conhecemos e o que não conhecemos
        for w in warnings_stats:
            msg_str = str(w.message)
            filename = getattr(w, "filename", "")
            
            friendly = humanize_warning(msg_str, filename)
            if friendly:
                if friendly not in known_friendly:
                    known_friendly.append(friendly)
            else:
                unknown_technical.append(w)
        
        # 1. Avisos Mapeados (Bonitos)
        if known_friendly:
            terminalreporter.section("Avisos Externos (Humanizados)", yellow=True, bold=True)
            for msg in known_friendly:
                terminalreporter.write_line(f" \033[93m{msg}\033[0m")
            terminalreporter.write_line(" \033[90m(Estas mensagens referem-se a dependências externas no Python 3.14)\033[0m")
            terminalreporter.write_line("")

        # 2. Avisos Não Mapeados (Transparência Total - NUNCA SUPRIMIR)
        if unknown_technical:
            terminalreporter.section("Outros Avisos Detectados (Não Suprimidos)", red=True, bold=True)
            for w in unknown_technical:
                # O objeto WarningReport do Pytest tem a mensagem e o local de forma diferente
                msg = str(w.message)
                # Tenta pegar a localização se disponível
                location = getattr(w, "fslocation", "desconhecido")
                terminalreporter.write_line(f" \033[91m[{location}]\033[0m {msg}")
            terminalreporter.write_line("")
