import argparse
import asyncio
import sys
import os

# Garante que o diretório raiz está no path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Core Utils & Humanized Warnings
from src.core.utils.warning_handler import setup_warning_handler
setup_warning_handler()

# 0. Inicialização de Observabilidade (JxLogs)
from src.core.utils.jx_logs import jx_log
from contextlib import asynccontextmanager

# --- GLOBAL STATE ---
from src.core.utils.engine_state import engine

def parse_early_args():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-vb", "--verbose", action="store_true")
    parser.add_argument("-lf", "--logfile", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args, _ = parser.parse_known_args()
    return args

early_args = parse_early_args()

if early_args.logfile:
    print(jx_log.get_history(100))
    sys.exit(0)

# Configura o nível do console baseado nos flags
# PROD = apenas logs essenciais ao usuário (Banners, Marcos)
# DEBUG = iterações + logs de produção
# TRACE = tudo
log_mode = "DEBUG" if early_args.debug else "PROD"
jx_log.set_config(level=log_mode, is_verbose=early_args.verbose)

from fastapi import FastAPI
from dotenv import load_dotenv

# Core & App
from src.core.models.config_loader import ConfigLoader
from src.core.models.agent_registry import AgentRegistry
from src.app.agent_manager import AgentManager

# Infra Adapters
# Infra Adapters
from src.infra.ai.providers.factory import LLMProviderFactory
from src.infra.memory.factory import MemoryProviderFactory
from src.infra.adapters.knowledge_reader_adapter import KnowledgeReaderAdapter
from src.infra.ai.langgraph.orchestrator import LangGraphOrchestrator
from src.infra.adapters.strands_tools import FileReadTool, ShellTool, BrowserTool
from src.core.utils.template_loader import TemplateLoader
from src.infra.ai.completions.factory import InfillProviderFactory
from src.app.completions_manager import CompletionsManager

load_dotenv()

async def initialize_engine():
    """Inicializa os componentes do motor (LLM, Memória, Ferramentas, Gerente)."""
    if engine["agent_manager"]:
        return

    jx_log.banner("MULTI-AGENT ENGINE - INITIALIZING...")

    jx_log.info("Carregando configurações...")
    engine["config"] = ConfigLoader()
    engine["registry"] = AgentRegistry(config_paths=engine["config"].priority_paths)
    engine["templates"] = TemplateLoader()

    # 1. Instancia LLM
    llm_name = engine["config"].active_llm
    engine["llm_name"] = llm_name
    jx_log.info(f"Configurando LLM ({llm_name})...")
    llm_settings = engine["config"].get_provider_config("llm_providers", llm_name)

    try:
        llm = LLMProviderFactory.get_provider(llm_name, llm_settings)
        jx_log.log(f"LLM {llm_name} pronto.")
    except Exception as e:
        jx_log.critical(f"Falha ao iniciar '{llm_name}': {e}")
        jx_log.print("Verifique seu arquivo .env ou settings.json.\n", color="yellow")
        sys.exit(1)

    # 2. Instancia Memória
    active_mem = engine["config"].active_memory
    jx_log.info(f"Configurando Memória ({active_mem})...")
    mem_settings = engine["config"].get_provider_config("memory_providers", active_mem)

    try:
        memory = MemoryProviderFactory.get_provider(active_mem, mem_settings)
        jx_log.log(f"Memória {active_mem} pronta.")
    except Exception as e:
        jx_log.warn(f"Memória {active_mem} falhou: {e}")
        jx_log.print("Fallback: Ativando 'InMemoryMemoryProvider'.\n", color="yellow")
        memory = MemoryProviderFactory.get_provider("in_memory", {})

    # 3. Instancia Ferramentas
    jx_log.info("Carregando Ferramentas...")
    tools_registry = {
        "file_read": FileReadTool(),
        "shell": ShellTool(),
        "browser": BrowserTool()
    }
    jx_log.log("Ferramentas carregadas.")

    # 4. Instancia Orquestrador
    jx_log.info("Montando Orquestrador...")
    knowledge_reader = KnowledgeReaderAdapter()
    engine["orchestrator"] = LangGraphOrchestrator(llm=llm, agent_registry=engine["registry"], knowledge_reader=knowledge_reader)
    jx_log.log("Orquestrador pronto.")

    # 5. AgentManager
    engine["agent_manager"] = AgentManager(
        orchestrator=engine["orchestrator"],
        memory=memory,
        knowledge_reader=knowledge_reader,
        tools_registry=tools_registry
    )
    
    # 6. CompletionsManager (Para tarefas de preenchimento/infill)
    comp_manager = CompletionsManager()
    comp_manager.set_dependencies(InfillProviderFactory, engine["config"])
    
    # Registro estático dos principais (para carregar segredos e configurações iniciais)
    for p_type in ["ollama", "mistral", "llamacpp", "openai"]:
        settings = engine["config"].get_provider_config("llm_providers", p_type)
        if settings:
            provider = InfillProviderFactory.create(p_type, settings)
            if provider:
                # Usa o nome capitalizado para o registro padrão
                name = p_type.capitalize()
                if p_type == "llamacpp": name = "LlamaCpp"
                if p_type == "openai": name = "OpenAI"
                comp_manager.register_provider(name, provider)

    engine["completions_manager"] = comp_manager

    jx_log.log("Sistema pronto para operação.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_engine()
    yield

# --- INTERFACES (API) ---
from src.infra.api.routes.chat_router import router as chat_router
from src.infra.api.routes.completions_router import router as completions_router

app = FastAPI(title="Multi-Agent Engine API", lifespan=lifespan)
app.include_router(chat_router)
app.include_router(completions_router)

from fastapi.responses import HTMLResponse
@app.get("/", response_class=HTMLResponse)
async def root():
    if engine["templates"]:
        return engine["templates"].load("welcome.html")
    return "Engine is initializing..."

async def run_cli():
    await initialize_engine()
    print(f"\n--- Multi-Agent Engine CLI (LLM: {engine['llm_name']}) ---")
    print("Digite 'sair' para encerrar.\n")
    
    agent_def = engine["registry"].get_agent("tech_lead")
    
    while True:
        try:
            user_input = input("Você: ")
            if user_input.lower() in ['sair', 'exit', 'quit']:
                break
            
            response = await engine["agent_manager"].execute_request(
                user_id="cli_user", 
                prompt=user_input, 
                agent_def=agent_def
            )
            
            print(f"\n[{agent_def.persona.name}]: {response.output}\n")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Erro: {str(e)}")

def main():
    parser = argparse.ArgumentParser(description="Multi-Agent Engine Runner")
    parser.add_argument("--mode", choices=["server", "cli"], default="server", help="Modo de execução")
    parser.add_argument("--host", default=None, help="Host do servidor (sobrescreve config)")
    parser.add_argument("-p", "--port", type=int, default=None, help="Porta do servidor (sobrescreve config)")
    parser.add_argument("--debug", action="store_true", help="Ativa hot-reload e logs de debug")
    parser.add_argument("-vb", "--verbose", action="store_true", help="Exibe todos os logs detalhados na tela")
    parser.add_argument("-lf", "--logfile", action="store_true", help="Exibe o conteúdo do último arquivo de log")

    args, unknown = parser.parse_known_args()
    
    if args.mode == "cli":
        asyncio.run(run_cli())
    else:
        # Carrega configs para saber porta/host antes de iniciar o uvicorn
        tmp_config = ConfigLoader()
        server_conf = tmp_config.server_config
        host = args.host or server_conf.get("host", "0.0.0.0")
        port = args.port or server_conf.get("port", 8000)
        
        jx_log.log(f"Iniciando Servidor API em http://{host}:{port}...")
        
        import uvicorn
        if args.debug:
            uvicorn.run("src.main:app", host=host, port=port, reload=True)
        else:
            uvicorn.run("src.main:app", host=host, port=port, workers=4)

if __name__ == "__main__":
    main()
