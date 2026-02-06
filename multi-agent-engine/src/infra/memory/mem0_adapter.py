from typing import Optional, List, Any
from mem0 import Memory
from src.core.interfaces.i_memory import IMemoryProvider

class Mem0Adapter(IMemoryProvider):
    def __init__(self, config: dict):
        self.client = Memory.from_config(config)

    async def add(self, data: str, user_id: str, metadata: Optional[dict] = None):
        self.client.add(data, user_id=user_id, metadata=metadata)

    async def search(self, query: str, user_id: str, limit: int = 5):
        return self.client.search(query, user_id=user_id, limit=limit)

    async def get_all(self, user_id: str):
        return self.client.get_all(user_id=user_id)
