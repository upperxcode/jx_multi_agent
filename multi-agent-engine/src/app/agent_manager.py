import uuid
from typing import List
from src.core.interfaces.i_memory import IMemoryProvider
from src.core.interfaces.i_graph import IGraphOrchestrator
from src.core.interfaces.i_knowledge import IKnowledgeReader
from src.core.interfaces.i_tool import ITool
from src.core.models.entities import Task, AgentResponse
from src.core.models.agent import AgentDefinition

class AgentManager:
    def __init__(
        self, 
        orchestrator: IGraphOrchestrator, 
        memory: IMemoryProvider,
        knowledge_reader: IKnowledgeReader,
        tools_registry: Dict[str, ITool] = None
    ):
        """
        Orquestra o ciclo de vida da tarefa conforme AGENT.md.
        Mantém desacoplamento total via Injeção de Dependência.
        """
        self.orchestrator = orchestrator
        self.memory = memory
        self.knowledge_reader = knowledge_reader
        self.tools_registry = tools_registry or {}

    async def execute_request(self, user_id: str, prompt: str, agent_def: AgentDefinition) -> AgentResponse:
        # 1. Interceptação: Criar entidade Task
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id, 
            user_id=user_id, 
            prompt=prompt,
            metadata={"agent_id": agent_def.id} # Define agente inicial
        )

        # 2. Enriquecimento: Memória (Fatos passados)
        # 2. Enriquecimento: Memória (Fatos passados)
        memories = await self.memory.search(query=prompt, user_id=user_id)
        
        def extract_text(m):
            if isinstance(m, dict):
                return m.get("text", str(m))
            return str(m)
            
        memory_context = "\n".join([extract_text(m) for m in memories]) if memories else ""

        # 3. Enriquecimento: Conhecimento do Agente (Markdown/Links)
        knowledge_context = ""
        for source in agent_def.knowledge_sources:
            content = await self.knowledge_reader.read(source)
            knowledge_context += f"\n--- Fonte: {source.path} ---\n{content}\n"

        # Montagem do contexto consolidado para a Task
        task.context = (
            f"PERSONA DO AGENTE:\nNome: {agent_def.persona.name}\n"
            f"Papel: {agent_def.persona.role}\n"
            f"Especialidade: {agent_def.persona.specialty}\n"
            f"Objetivo: {agent_def.persona.goal}\n\n"
            f"MEMÓRIAS DO USUÁRIO:\n{memory_context}\n\n"
            f"CONHECIMENTO ADICIONAL:\n{knowledge_context}"
        )

        # 4. Raciocínio: Chamar o Orquestrador com as ferramentas disponíveis
        # O orquestrador agora filtra as ferramentas internamente baseado no agente ativo
        all_tools = list(self.tools_registry.values())
        
        response: AgentResponse = await self.orchestrator.run(task, tools=all_tools)

        # 5. Persistência: Aprendizado contínuo
        if response.should_remember and response.extracted_facts:
            for fact in response.extracted_facts:
                await self.memory.add(data=fact, user_id=user_id, metadata={"task_id": task.id})

        return response
