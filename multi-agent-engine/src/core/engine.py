from typing import Dict, AsyncIterator
from src.core.interfaces.base import CodeInfillProvider, InfillResult

class CompletionEngine:
    """Gerenciador de Estado e Documento para solicitações de preenchimento."""
    
    def __init__(self, provider: CodeInfillProvider):
        self.provider = provider
        self.documents: Dict[str, str] = {}

    def update_document(self, uri: str, content: str):
        """Atualiza o conteúdo de um documento no cache local."""
        self.documents[uri] = content

    async def request_completion(
        self, 
        uri: str, 
        line: int, 
        character: int, 
        config: dict
    ) -> AsyncIterator[InfillResult]:
        """Calcula o prefix e suffix baseados na posição do cursor e solicita completação."""
        content = self.documents.get(uri, "")
        if not content:
            return

        lines = content.splitlines(keepends=True)
        
        # Lógica de fatiamento (simular line_to_char do Rust)
        before_lines = lines[:line]
        current_line_prefix = lines[line][:character] if line < len(lines) else ""
        
        prefix = "".join(before_lines) + current_line_prefix
        
        # O suffix começa do caractere atual na linha atual até o fim do arquivo
        suffix_first_line = lines[line][character:] if line < len(lines) else ""
        suffix_rest = "".join(lines[line+1:]) if line + 1 < len(lines) else ""
        suffix = suffix_first_line + suffix_rest

        async for result in self.provider.get_completions(prefix, suffix, config):
            yield result
