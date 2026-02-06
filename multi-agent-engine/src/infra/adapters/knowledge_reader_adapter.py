import os
import httpx
from src.core.interfaces.i_knowledge import IKnowledgeReader
from src.core.models.agent import KnowledgeSource

class KnowledgeReaderAdapter(IKnowledgeReader):
    async def read(self, source: KnowledgeSource) -> str:
        if source.type == "file":
            return self._read_file(source.path)
        elif source.type == "link":
            return await self._read_link(source.path)
        return ""

    def _read_file(self, path: str) -> str:
        # Tenta ler o arquivo (assume o caminho relativo à raiz do projeto)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        return f"Erro: Arquivo não encontrado em {path}"

    async def _read_link(self, url: str) -> str:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=10.0)
                response.raise_for_status()
                # Simplificação: retorna o texto bruto do HTML/MD
                return response.text[:2000] # Limitamos para não estourar o contexto
        except Exception as e:
            return f"Erro ao ler link {url}: {str(e)}"
