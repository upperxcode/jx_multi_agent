import json
from typing import TypedDict, Annotated, List, Dict, Any, Union, Optional
from langgraph.graph import StateGraph, END
from src.core.interfaces.i_graph import IGraphOrchestrator
from src.core.interfaces.i_llm import ILLMProvider
from src.core.interfaces.i_tool import ITool
from src.core.models.entities import Task, AgentResponse
from src.core.models.agent import AgentDefinition, AgentPersona

class GraphState(TypedDict):
    task: Task
    current_agent: AgentDefinition
    available_agents: Dict[str, AgentDefinition]
    available_tools: Dict[str, ITool]
    history: List[Dict[str, Any]]
    tool_calls: List[Dict[str, Any]]
    tool_results: Optional[str]
    facts: List[str]
    should_remember: bool
    iterations: int
    final_output: str

class LangGraphOrchestrator(IGraphOrchestrator):
    def __init__(self, llm: ILLMProvider, agent_registry: Any = None, knowledge_reader: Any = None):
        self.llm = llm
        self.agent_registry = agent_registry
        self.knowledge_reader = knowledge_reader
        self.workflow = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(GraphState)
        
        # Nós
        builder.add_node("agent_think", self._agent_think_node)
        builder.add_node("execute_tools", self._execute_tools_node)
        builder.add_node("analyze_facts", self._analyze_facts_node)
        
        # Fluxo
        builder.set_entry_point("agent_think")
        
        builder.add_conditional_edges(
            "agent_think",
            self._router,
            {
                "tool_call": "execute_tools",
                "end": "analyze_facts"
            }
        )
        
        builder.add_edge("execute_tools", "agent_think")
        builder.add_edge("analyze_facts", END)
        
        return builder.compile()

    async def _agent_think_node(self, state: GraphState) -> Dict[str, Any]:
        agent = state["current_agent"]
        task = state["task"]
        
        # Prepara Ferramentas
        agent_tools = [
            state["available_tools"][name] 
            for name in agent.tools 
            if name in state["available_tools"]
        ]
        
        # Handoff virtual tool
        other_agents = [aid for aid in state["available_agents"].keys() if aid != agent.id]
        
        tool_schemas = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.args_schema
                }
            } for t in agent_tools
        ]
        
        if other_agents:
            tool_schemas.append({
                "type": "function",
                "function": {
                    "name": "transfer_to_agent",
                    "description": f"Transfere para outro especialista. Disponíveis: {', '.join(other_agents)}",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "agent_id": {"type": "string", "enum": other_agents},
                            "reason": {"type": "string"}
                        },
                        "required": ["agent_id"]
                    }
                }
            })

        # Carregamento Dinâmico de Conhecimento do Agente Atual
        agent_knowledge = ""
        if self.knowledge_reader and agent.knowledge_sources:
            for source in agent.knowledge_sources:
                content = await self.knowledge_reader.read(source)
                agent_knowledge += f"\n--- Fonte: {source.path} ---\n{content}\n"

        system_prompt = (
            f"Você é {agent.persona.name}, {agent.persona.role}.\n"
            f"Especialidade: {agent.persona.specialty}.\n"
            f"Objetivo: {agent.persona.goal}.\n"
            f"CONHECIMENTO ESPECÍFICO DO AGENTE:\n{agent_knowledge or 'Nenhum conhecimento extra.'}\n\n"
            f"CONTEXTO DA TAREFA (Histórico e Memórias):\n{task.context or 'Nenhum contexto adicional.'}\n\n"
            "Use ferramentas ou transfer_to_agent se necessário."
        )

        prompt = f"REQUISIÇÃO: {task.prompt}\n"
        if state.get("tool_results"):
            prompt += f"\nRESULTADOS:\n{state['tool_results']}"

        res_text = await self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            tools=tool_schemas if tool_schemas else None
        )

        try:
            data = json.loads(res_text)
            if "tool_calls" in data:
                return {
                    "tool_calls": data["tool_calls"], 
                    "iterations": state["iterations"] + 1,
                    "tool_results": None
                }
        except:
            pass

        return {
            "final_output": res_text, 
            "tool_calls": [], 
            "iterations": state["iterations"] + 1
        }

    def _router(self, state: GraphState):
        if state["iterations"] >= 15: return "end"
        if not state.get("tool_calls"): return "end"
        return "tool_call"

    async def _execute_tools_node(self, state: GraphState) -> Dict[str, Any]:
        tool_calls = state["tool_calls"]
        results = []
        new_agent = state["current_agent"]
        handoff_occurred = False

        for call in tool_calls:
            func_name = call["function"]["name"]
            args = call["function"].get("arguments", {})
            if isinstance(args, str): args = json.loads(args)
            
            # Caso especial: Handoff
            if func_name == "transfer_to_agent":
                new_agent_id = args.get("agent_id")
                if new_agent_id in state["available_agents"]:
                    new_agent = state["available_agents"][new_agent_id]
                    results.append(f"Transferido para você ({new_agent_id}). Motivo: {args.get('reason')}. Inicie sua análise AGORA.")
                    print(f"DEBUG: Handoff para {new_agent_id}")
                    handoff_occurred = True
                continue

            if func_name in state["available_tools"]:
                tool = state["available_tools"][func_name]
                res = await tool.execute(**args)
                results.append(f"Ferramenta {func_name} retornou: {res}")
            else:
                results.append(f"Erro: Ferramenta {func_name} não encontrada.")

        return {
            "tool_results": "\n".join(results), 
            "tool_calls": [],
            "current_agent": new_agent,
            "tool_results": "\n".join(results) if not handoff_occurred else f"Você agora assumiu a tarefa como {new_agent.id}. Prossiga."
        }

    async def _analyze_facts_node(self, state: GraphState) -> Dict[str, Any]:
        output = state.get("final_output", "")
        facts = [output] if "aprendi" in output.lower() else []
        return {"facts": facts, "should_remember": len(facts) > 0}

    async def run(self, task: Task, tools: List[ITool] = []) -> AgentResponse:
        available_agents = {}
        if self.agent_registry:
            for agent in self.agent_registry.get_all_agents():
                available_agents[agent.id] = agent
        
        # Fallback se o registro estiver vazio ou não existir (Garante robustez nos testes)
        if not available_agents:
            fallback = AgentDefinition(
                id="tech_lead",
                persona=AgentPersona(name="Agent", role="Assistant", specialty="None", goal="Help", backstory=""),
                tools=[]
            )
            available_agents[fallback.id] = fallback

        initial_agent_id = task.metadata.get("agent_id", "tech_lead")
        current_agent = available_agents.get(initial_agent_id) or list(available_agents.values())[0]

        initial_state = {
            "task": task,
            "current_agent": current_agent,
            "available_agents": available_agents,
            "available_tools": {t.name: t for t in tools},
            "history": [],
            "tool_calls": [],
            "tool_results": None,
            "facts": [],
            "should_remember": False,
            "iterations": 0,
            "final_output": ""
        }
        
        final_state = await self.workflow.ainvoke(initial_state)
        
        return AgentResponse(
            task_id=task.id,
            output=final_state.get("final_output", "Erro no processamento."),
            extracted_facts=final_state["facts"],
            should_remember=final_state["should_remember"],
            metadata={
                "orchestrator": "langgraph-multi-agent", 
                "iterations": final_state["iterations"],
                "last_agent": final_state["current_agent"].id
            }
        )
