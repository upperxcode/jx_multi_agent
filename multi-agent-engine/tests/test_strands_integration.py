import pytest
import sys
from unittest.mock import MagicMock, patch

# Tenta importar o módulo adaptado
try:
    from src.infra.adapters.strands_tools import BrowserTool, LocalChromiumBrowser
except ImportError:
    BrowserTool = None
    LocalChromiumBrowser = None

@pytest.mark.asyncio
async def test_browser_tool_graceful_missing_dependencies():
    """
    Simula o cenário onde as dependências (playwright/strands_tools) estão ausentes.
    O método execute deve retornar uma string de erro amigável, não lançar exceção.
    """
    # Forçamos LocalChromiumBrowser ser None para este teste
    with patch("src.infra.adapters.strands_tools.LocalChromiumBrowser", None):
        tool = BrowserTool()
        result = await tool.execute(url="http://example.com")
        assert "Error: strands-tools or playwright not installed" in result

@pytest.mark.asyncio
async def test_browser_tool_execution_flow():
    """
    Testa o fluxo de orquestração (Init -> Navigate -> GetText -> Close)
    usando Mocks para não abrir browser real durante teste unitário.
    """
    if BrowserTool is None:
        pytest.skip("Módulo src.infra.adapters.strands_tools não importável")

    # Mock do objeto browser retornado pelo LocalChromiumBrowser
    mock_browser_instance = MagicMock()
    
    # Simula respostas das ações
    mock_browser_instance.browser.side_effect = [
        {"status": "success", "content": [{"text": "Session initialized"}]}, # Init
        {"status": "success", "content": [{"text": "Navigated"}]},           # Navigate
        {"status": "success", "content": [{"text": "Page content"}]},        # GetText
        {"status": "success", "content": [{"text": "Closed"}]}               # Close
    ]

    # Mock da classe LocalChromiumBrowser
    with patch("src.infra.adapters.strands_tools.LocalChromiumBrowser") as MockClass:
        MockClass.return_value = mock_browser_instance
        
        tool = BrowserTool()
        result = await tool.execute(url="http://example.com")
        
        # Verifica se o resultado é o texto retornado pela ação get_text
        assert "Page content" in result
        
        # Verifica se as 4 ações foram chamadas
        assert mock_browser_instance.browser.call_count == 4
        
        # Verifica ordem das chamadas (opcional, mas bom pra garantir orquestração)
        calls = mock_browser_instance.browser.call_args_list
        assert calls[0][0][0]["action"]["type"] == "init_session"
        assert calls[1][0][0]["action"]["type"] == "navigate"
        assert calls[2][0][0]["action"]["type"] == "get_text"
        assert calls[3][0][0]["action"]["type"] == "close"
