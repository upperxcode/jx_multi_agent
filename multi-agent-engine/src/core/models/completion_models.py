from pydantic import BaseModel
from typing import List, Optional

class CompletionConfig(BaseModel):
    model: Optional[str] = None
    language: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    stop: Optional[List[str]] = None
    top_p: Optional[float] = None
    num_ctx: Optional[int] = None
    seed: Optional[int] = None
    template: Optional[str] = None # Para modelos sem FIM nativo
    remove_comments: Optional[bool] = False
    discovery_report: Optional[bool] = False
