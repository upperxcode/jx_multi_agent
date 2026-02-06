from typing import Optional, List, Any
from src.core.interfaces.i_memory import IMemoryProvider

class InMemoryMemoryProvider(IMemoryProvider):
    """
    Uma implementação simples em memória para demonstração e testes,
    evitando dependências de Qdrant ou Ollama Embeddings.
    """
    def __init__(self, config: dict = None):
        self.storage = [] # Lista de dicionários {'text': str, 'user_id': str}

    async def add(self, data: str, user_id: str, metadata: Optional[dict] = None):
        self.storage.append({"text": data, "user_id": user_id, "metadata": metadata})

    async def search(self, query: str, user_id: str, limit: int = 5):
        # Busca simples por palavra-chave (mock de busca vetorial)
        results = [m for m in self.storage if user_id == m["user_id"]]
        # Simula ranking básico
        q = query.lower()
        results.sort(key=lambda x: q in x["text"].lower(), reverse=True)
        return results[:limit]

    async def get_all(self, user_id: str):
        return [m for m in self.storage if m["user_id"] == user_id]
