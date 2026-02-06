import asyncio
from typing import Any, Dict
from src.core.interfaces.i_tool import ITool

# Importações condicionais
try:
    from strands_tools.file_read import file_read as strands_file_read
    from strands_tools.file_write import file_write as strands_file_write
    from strands_tools.shell import shell as strands_shell
    from strands_tools.browser.local_chromium_browser import LocalChromiumBrowser
    from strands_tools.browser.models import BrowserInput, ActionType
except ImportError:
    strands_file_read = strands_file_write = strands_shell = LocalChromiumBrowser = None

# ... (o resto da classe Base e outras ferramentas permanecem, vou focar no BrowserTool)

class StrandsBaseTool(ITool):
    def _format_result(self, result: dict) -> str:
        if result.get("status") == "success":
            content_list = result.get("content", [])
            return "\n".join([item.get("text", "") for item in content_list])
        return f"Error: {result.get('content', [{'text': 'Unknown'}])[0].get('text')}"

class FileReadTool(StrandsBaseTool):
    @property
    def name(self) -> str: return "file_read"
    
    @property
    def description(self) -> str: 
        return "Lê arquivos ou compara (diff). Args: path, mode='view'|'diff'"

    @property
    def args_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "mode": {"type": "string", "enum": ["view", "diff", "search"]},
            },
            "required": ["path"]
        }

    async def execute(self, **kwargs) -> Any:
        # Strands ferramentas costumam ser síncronas, rodamos em thread para não bloquear o loop async
        tool_use = {"toolUseId": "call", "input": kwargs}
        result = await asyncio.to_thread(strands_file_read, tool_use)
        return self._format_result(result)

class ShellTool(StrandsBaseTool):
    @property
    def name(self) -> str: return "shell"
    
    @property
    def description(self) -> str: 
        return "Executa comandos shell (git, ls, grep). Args: command"

    @property
    def args_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {"type": "string"}
            },
            "required": ["command"]
        }

    async def execute(self, **kwargs) -> Any:
        result = await asyncio.to_thread(strands_shell, command=kwargs.get("command"), non_interactive=True)
        return self._format_result(result)

class BrowserTool(StrandsBaseTool):
    @property
    def name(self) -> str: return "browser"
    
    @property
    def description(self) -> str: 
        return "Navega na web para ler páginas. Args: url"

    @property
    def args_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL para ler"}
            },
            "required": ["url"]
        }

    async def execute(self, **kwargs) -> Any:
        if LocalChromiumBrowser is None:
            return "Error: strands-tools or playwright not installed."

        url = kwargs.get("url") or kwargs.get("query")
        if not url: return "Error: No URL provided."
        
        # Orquestração simplificada: Init -> Navigate -> Get Text -> Close
        # Nota: Instanciar browser por request é ineficiente para muitos requests,
        # mas seguro para tasks esporádicas.
        browser_tool = LocalChromiumBrowser()
        session_name = "temp_session"
        
        try:
            # 1. Init Session
            await asyncio.to_thread(
                browser_tool.browser, 
                {"action": {"type": "init_session", "session_name": session_name, "description": "Reading task"}}
            )
            
            # 2. Navigate
            nav_result = await asyncio.to_thread(
                browser_tool.browser,
                {"action": {"type": "navigate", "url": url, "session_name": session_name}}
            )
            
            if nav_result.get("status") != "success":
                return self._format_result(nav_result)

            # 3. Get Text
            text_result = await asyncio.to_thread(
                browser_tool.browser,
                {"action": {"type": "get_text", "selector": "body", "session_name": session_name}}
            )
            
            return self._format_result(text_result)
            
        finally:
            # 4. Cleanup
            await asyncio.to_thread(
                browser_tool.browser,
                {"action": {"type": "close", "session_name": session_name}}
            )
