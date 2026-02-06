from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime

class FimTokens(BaseModel):
    prefix: str
    suffix: str
    middle: str

class ModelProfile(BaseModel):
    model_name: str
    capacity: str  # NATIVE_INSERT, RAW_FIM, FALLBACK_COMPLETION
    dialect: str
    stop_tokens: List[str] = Field(default_factory=list)
    fim_tokens: Optional[FimTokens] = None
    context_length: int = 4096
    last_updated: str = Field(default_factory=lambda: datetime.now().isoformat())