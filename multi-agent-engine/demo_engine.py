import asyncio
import os
import sys
from dotenv import load_dotenv

# Conecta ao sistema de humanização
from src.core.utils.warning_handler import setup_warning_handler
setup_warning_handler()

from src.core.models.config_loader import ConfigLoader
from src.core.models.agent_registry import AgentRegistry
from src.infra.ai.providers.ollama_provider import OllamaProvider
from src.infra.ai.providers.openai_provider import OpenAIProvider
from src.infra.memory.in_memory_provider import InMemoryMemoryProvider
from src.infra.adapters.strands_tools import FileReadTool, ShellTool, BrowserTool
from src.infra.adapters.knowledge_reader_adapter import KnowledgeReaderAdapter
from src.infra.ai.langgraph.orchestrator import LangGraphOrchestrator
from src.app.agent_manager import AgentManager

async def run_demo():
    print("\n\033[96m=== MULTI-AGENT ENGINE DEMO ===\033[0m")
    load_dotenv()
    
    # 1. Setup
    config = ConfigLoader()
    registry = AgentRegistry(config_paths=config.priority_paths)
    
    # LLM Setup
    llm_name = config.active_llm
    llm_settings = config.get_provider_config("llm_providers", llm_name)
    if llm_name == "ollama": llm = OllamaProvider(llm_settings)
    elif llm_name == "openai": llm = OpenAIProvider(llm_settings)
    elif llm_name == "gemini": llm = GeminiProvider(llm_settings)
    else: raise NotImplementedError(f"Provedor {llm_name} não suportado.")
    
    print(f"[*] Usando LLM: {llm_name.upper()}")

    # Memory & Knowledge
    # Usando o provedor resiliency (In-Memory) para garantir a demo
    memory = InMemoryMemoryProvider()
    knowledge_reader = KnowledgeReaderAdapter()

    # Tools
    tools_registry = {
        "file_read": FileReadTool(),
        "shell": ShellTool(),
        "browser": BrowserTool()
    }

    # Orchestration
    orchestrator = LangGraphOrchestrator(llm=llm, agent_registry=registry, knowledge_reader=knowledge_reader)
    agent_manager = AgentManager(
        orchestrator=orchestrator,
        memory=memory,
        knowledge_reader=knowledge_reader,
        tools_registry=tools_registry
    )

    # 2. Execução da Tarefa
    user_id = "demo_user"
    # Uma tarefa que exige Supervisor -> Tech Lead -> Security
    prompt = "Analise a estrutura do projeto atual, verifique se existem vulnerabilidades de segurança óbvias e sugira melhorias na arquitetura."
    
    print(f"\n\033[94m[USER]: {prompt}\033[0m")
    print("\n\033[90mEscalando para o Supervisor...\033[0m")

    # Começamos com o Supervisor
    supervisor_def = registry.get_agent("supervisor")
    if not supervisor_def:
        print("\033[91mErro: Agente Supervisor não encontrado. Verifique config/agents/supervisor.json\033[0m")
        return

    try:
        response = await agent_manager.execute_request(user_id, prompt, supervisor_def)

        print("\n\033[92m=== RESPOSTA FINAL ===\033[0m")
        print(response.output)
        
        print("\n\033[90mEstatísticas da Rodada:\033[0m")
        print(f"- Iterações: {response.metadata.get('iterations')}")
        print(f"- Último Agente Ativo: {response.metadata.get('last_agent')}")
    except Exception as e:
        print(f"\n\033[91m[ERRO CRÍTICO]: {str(e)}\033[0m")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_demo())
