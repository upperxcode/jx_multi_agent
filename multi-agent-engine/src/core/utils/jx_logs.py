import os
import sys
import logging
from datetime import datetime
from enum import IntEnum
from typing import Optional

class LogLevel(IntEnum):
    TRACE = 0
    DEBUG = 1
    INFO = 2
    WARN = 3
    ERROR = 4
    CRITICAL = 5
    LOG = 6  # LOG is a special level that is always shown for users

class ANSIColors:
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    BOLD = "\033[1m"
    RESET = "\033[0m"
    GRAY = "\033[90m"

class JxLogs:
    _instance = None
    _screen_level = LogLevel.INFO
    _is_verbose = False
    _logger = None

    def __init__(self):
        """Construtor. A inicialização real do logger de arquivo é preguiçosa (lazy)."""
        pass

    @classmethod
    def _ensure_logger(cls):
        """Garante que o logger de arquivo está configurado."""
        if cls._logger is None:
            cls._setup_logger()

    @classmethod
    def _setup_logger(cls):
        if cls._logger is not None:
            return
            
        # Determine standard OS log directory (Linux focus)
        base_dir = os.path.expanduser("~/.local/state/multi-agent-engine")
        log_dir = os.path.join(base_dir, "logs")
        
        try:
            os.makedirs(log_dir, exist_ok=True)
        except Exception:
            # Fallback to local directory if permissions fail
            log_dir = "logs"
            os.makedirs(log_dir, exist_ok=True)

        log_file = os.path.join(log_dir, f"engine_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        
        # Configure file logging (always TRACE level for file)
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s'))
        
        cls._logger = logging.getLogger("JxLogs")
        cls._logger.setLevel(logging.DEBUG)
        cls._logger.addHandler(file_handler)
        cls._logger.propagate = False 

    @classmethod
    def set_config(cls, level: str, is_verbose: bool = False):
        """Configures how logs appear on screen."""
        level_map = {
            "TRACE": LogLevel.TRACE,
            "DEBUG": LogLevel.DEBUG,
            "INFO": LogLevel.INFO,
            "WARN": LogLevel.WARN,
            "ERROR": LogLevel.ERROR,
            "CRITICAL": LogLevel.CRITICAL,
            "PROD": LogLevel.LOG
        }
        cls._screen_level = level_map.get(level.upper(), LogLevel.INFO)
        cls._is_verbose = is_verbose

    @classmethod
    def set_level(cls, level: str):
        """Alias para set_config para compatibilidade reversa."""
        cls.set_config(level)

    def _should_print(self, level: LogLevel) -> bool:
        if self._is_verbose:
            return True
        if level == LogLevel.LOG:
            return True
        return level >= self._screen_level

    def _format_message(self, level: LogLevel, message: str) -> str:
        color_map = {
            LogLevel.TRACE: ANSIColors.MAGENTA,
            LogLevel.DEBUG: ANSIColors.CYAN,
            LogLevel.INFO: ANSIColors.GREEN,
            LogLevel.WARN: ANSIColors.YELLOW,
            LogLevel.ERROR: ANSIColors.RED,
            LogLevel.CRITICAL: f"{ANSIColors.RED}{ANSIColors.BOLD}",
            LogLevel.LOG: ANSIColors.BLUE
        }
        color = color_map.get(level, ANSIColors.RESET)
        prefix = f"[{level.name}] " if level != LogLevel.LOG else ""
        return f"{color}{prefix}{message}{ANSIColors.RESET}"

    def trace(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.debug(f"[TRACE] {message}")
        if self._should_print(LogLevel.TRACE):
            print(self._format_message(LogLevel.TRACE, message))

    def debug(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.debug(message)
        if self._should_print(LogLevel.DEBUG):
            print(self._format_message(LogLevel.DEBUG, message))

    def info(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.info(message)
        if self._should_print(LogLevel.INFO):
            print(self._format_message(LogLevel.INFO, message))

    def warn(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.warning(message)
        if self._should_print(LogLevel.WARN):
            print(self._format_message(LogLevel.WARN, message))

    def error(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.error(message)
        if self._should_print(LogLevel.ERROR):
            print(self._format_message(LogLevel.ERROR, message))

    def critical(self, message: str):
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.critical(message)
        if self._should_print(LogLevel.CRITICAL):
            print(self._format_message(LogLevel.CRITICAL, message))

    def log(self, message: str):
        """Sempre exibido (relevante ao usuário)."""
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.info(f"[LOG] {message}")
        print(self._format_message(LogLevel.LOG, message))

    def print(self, message: str, color: Optional[str] = None):
        """Rich print for manual usage."""
        if color:
            color_code = getattr(ANSIColors, color.upper(), ANSIColors.RESET)
            print(f"{color_code}{message}{ANSIColors.RESET}")
        else:
            print(message)

    def banner(self, title: str):
        """Destaque visual."""
        self._ensure_logger()
        if JxLogs._logger:
            JxLogs._logger.info(f"BANNER: {title}")
        
        width = 60
        header = f"┏" + "━" * (width - 2) + "┓"
        content = f"┃ {title.center(width - 4)} ┃"
        footer = f"┗" + "━" * (width - 2) + "┛"
        
        banner_text = f"{ANSIColors.BLUE}{header}\n{content}\n{footer}{ANSIColors.RESET}"
        print(banner_text)

    @staticmethod
    def get_latest_log_path() -> Optional[str]:
        base_dir = os.path.expanduser("~/.local/state/multi-agent-engine/logs")
        if not os.path.exists(base_dir):
            base_dir = "logs"
        if not os.path.exists(base_dir): return None
        files = [os.path.join(base_dir, f) for f in os.listdir(base_dir) if f.endswith(".log")]
        return max(files, key=os.path.getmtime) if files else None

    @staticmethod
    def get_history(lines: int = 50) -> str:
        path = JxLogs.get_latest_log_path()
        if not path: return "Nenhum log encontrado."
        try:
            with open(path, "r") as f:
                content = f.readlines()
                return "".join(content[-lines:])
        except Exception as e: return f"Erro ao ler log: {e}"

jx_log = JxLogs()
