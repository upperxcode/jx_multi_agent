import json
import os
from typing import List
from src.core.models.agent import AgentDefinition, AgentPersona, KnowledgeSource

class AgentRegistry:
    def __init__(self, config_paths: List[str] = None):
        # Se não vier do ConfigLoader, usa os padrões chumbados
        self.priority_paths = config_paths or [
            os.path.join(os.getcwd(), "jx-mae"),              # 1. Local
            os.path.expanduser("~/.config/jx-mae"),          # 2. Global
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config") # 3. Interno
        ]
        self.agents: List[AgentDefinition] = self._load_agents()

    def _load_agents(self) -> List[AgentDefinition]:
        agents_map = {} # Usamos um mapa para garantir que o ID local sobrescreva o global/interno

        # Carrega do menos prioritário para o mais prioritário
        for base_path in reversed(self.priority_paths):
            agents_dir = os.path.join(base_path, "agents")
            if not os.path.exists(agents_dir):
                continue

            for filename in os.listdir(agents_dir):
                if filename.endswith(".json"):
                    try:
                        with open(os.path.join(agents_dir, filename), 'r') as f:
                            data = json.load(f)
                            
                            persona = AgentPersona(**data['persona'])
                            knowledge = [KnowledgeSource(**k) for k in data.get('knowledge_sources', [])]
                            
                            agent_def = AgentDefinition(
                                id=data['id'],
                                persona=persona,
                                knowledge_sources=knowledge,
                                tools=data.get('tools', []),
                                llm_config_override=data.get('llm_config_override')
                            )
                            agents_map[agent_def.id] = agent_def
                    except Exception as e:
                        print(f"\033[93m[AVISO]\033[0m Falha ao carregar agente {filename} em {agents_dir}: {e}")
        
        return list(agents_map.values())

    def get_agent(self, agent_id: str) -> AgentDefinition:
        for agent in self.agents:
            if agent.id == agent_id:
                return agent
        raise ValueError(f"Agente {agent_id} não encontrado.")

    def get_all_agents(self) -> List[AgentDefinition]:
        return self.agents
