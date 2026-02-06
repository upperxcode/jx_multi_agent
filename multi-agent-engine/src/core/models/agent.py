from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class AgentPersona:
    name: str
    role: str
    specialty: str
    goal: str
    backstory: Optional[str] = None

@dataclass
class KnowledgeSource:
    type: str  # 'file', 'link', 'text'
    path: str
    description: Optional[str] = None

@dataclass
class AgentDefinition:
    id: str
    persona: AgentPersona
    knowledge_sources: List[KnowledgeSource] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)  # Lista de nomes de ferramentas
    llm_config_override: Optional[dict] = None
