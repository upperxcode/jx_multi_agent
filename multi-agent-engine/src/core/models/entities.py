from dataclasses import dataclass, field
from typing import Any, Dict, Optional, List
from datetime import datetime, timezone

@dataclass
class Task:
    id: str
    user_id: str
    prompt: str
    context: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass
class AgentResponse:
    task_id: str
    output: str
    thoughts: Optional[str] = None  # Raciocínio interno (Chain of Thought)
    extracted_facts: List[str] = field(default_factory=list)
    should_remember: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
