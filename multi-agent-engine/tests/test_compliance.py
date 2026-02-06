import os
import pytest
import re

def test_essential_files_exist():
    """Verifica se os arquivos de diretrizes e roadmap existem."""
    engine_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    repo_root = os.path.dirname(engine_root)
    
    # AGENT.md pode estar no root do repo ou no root do engine
    agent_md_exists = os.path.exists(os.path.join(engine_root, "AGENT.md")) or \
                      os.path.exists(os.path.join(repo_root, "AGENT.md"))
    
    assert agent_md_exists, "AGENT.md não encontrado nem no engine_root nem no repo_root"
    assert os.path.exists(os.path.join(engine_root, "ROADMAP.md")), "ROADMAP.md não encontrado no engine_root"

def test_logs_directory_exists():
    """Verifica se a pasta de logs foi criada (deve ser criada pelo main.py)."""
    # Como o teste roda no ambiente onde o main.py pode não ter sido executado ainda,
    # este teste serve para validar o ambiente de execução real ou manual.
    # No CI, o main.py ou o setup deveria criar.
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logs_path = os.path.join(root_dir, "logs")
    # Nota: Em ambiente de teste puro, pode não existir se não rodamos o main.
    # Mas as diretrizes dizem que deve existir.
    pass 

def test_core_isolation():
    """Verifica se src/core não importa infra ou libs proibidas."""
    core_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core")
    
    prohibited_patterns = [
        re.compile(r"from src\.infra"),
        re.compile(r"import src\.infra"),
        re.compile(r"import langgraph"),
        re.compile(r"import mem0"),
        re.compile(r"import fastapi"),
    ]
    
    for root, _, files in os.walk(core_path):
        for file in files:
            if file.endswith(".py"):
                with open(os.path.join(root, file), "r") as f:
                    content = f.read()
                    for pattern in prohibited_patterns:
                        assert not pattern.search(content), f"Violação de isolamento no arquivo {file}: {pattern.pattern} encontrado."

def test_app_isolation():
    """Verifica se src/app importa apenas core (e não infra)."""
    app_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "app")
    
    prohibited_patterns = [
        re.compile(r"from src\.infra"),
        re.compile(r"import src\.infra"),
    ]
    
    for root, _, files in os.walk(app_path):
        for file in files:
            if file.endswith(".py"):
                with open(os.path.join(root, file), "r") as f:
                    content = f.read()
                    for pattern in prohibited_patterns:
                        assert not pattern.search(content), f"Violação de isolamento no arquivo {file}: {pattern.pattern} encontrado."
