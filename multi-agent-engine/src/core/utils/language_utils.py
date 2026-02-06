import re
from typing import List, Optional

LANGUAGE_STOPS = {
    "dart": ["\nClass", "\nvoid", "\nFuture", "}\n", "\nclass", "\nabstract class", "\nstatic"],
    "python": ["\ndef ", "\nclass ", "\nif __name__", "\nprint", "\nimport", "\nfrom"],
    "javascript": ["\nfunction ", "\nclass ", "\nconst ", "\nlet ", "\nvar ", "\nexport ", "\nimport "],
    "typescript": ["\nfunction ", "\nclass ", "\nconst ", "\nlet ", "\nvar ", "\nexport ", "\nimport ", "\ninterface ", "\ntype "],
    "rust": ["\nfn ", "\nstruct ", "\nenum ", "\nimpl ", "\ntrait ", "\npub fn ", "}\n"],
    "go": ["\nfunc ", "\ntype ", "\npackage ", "\nimport "],
    "java": ["\npublic ", "\nprivate ", "\nclass ", "\ninterface ", "\n@Override"],
    "kotlin": ["\nfun ", "\nclass ", "\nval ", "\nvar "],
    "csharp": ["\npublic ", "\nprivate ", "\nclass ", "\nnamespace "],
    "c": ["\nvoid ", "\nint ", "\n#include"],
    "cpp": ["\nvoid ", "\nint ", "\nclass ", "\npublic:", "\nnamespace "],
    "css": ["\n.", "\n#", "\n@", "}\n", "\nbody", "\nhtml", "\ndiv", "\nspan", "\nsection", "\narticle"],
}

def guess_language(prefix: str) -> Optional[str]:
    """Tenta adivinhar a linguagem baseado em palavras-chave no prefixo."""
    patterns = {
        "dart": [r"import 'package:", r"void main\(", r"@override", r"Future<"],
        "python": [r"import ", r"from \w+ import", r"def \w+\(self", r"if __name__ == ", r"class \w+: "],
        "rust": [r"fn \w+\(", r"use \w+::", r"pub fn ", r"impl \w+ ", r"match \w+ \{", r"let mut "],
        "javascript": [r"import .* from", r"const \w+ =", r"function \w+\(", r"export default ", r"console\.log\("],
        "typescript": [r"interface \w+", r"type \w+ =", r"import .* from", r"private \w+:", r"public \w+\("],
        "go": [r"func \w+\(", r"package \w+", r"type \w+ struct"],
        "css": [r"[\.\#][\w-]+\s*\{", r"display:\s*\w+;", r"@media\s+", r"margin:\s*\d+", r"padding:\s*\d+"],
    }
    
    for lang, regexes in patterns.items():
        if any(re.search(regex, prefix) for regex in regexes):
            return lang
            
    return None

def get_default_stops(language: Optional[str]) -> List[str]:
    """Retorna os stop sequences padrão para a linguagem."""
    if not language:
        return []
    return LANGUAGE_STOPS.get(language.lower(), [])

def remove_code_comments(code: str) -> str:
    """
    Remove comentários de código de forma abrangente para diversas linguagens.
    Inclui suporte a:
    - Linha única: #, //, --, %, ;
    - Multi-linha: /* */, ''' ''', \"\"\" \"\"\", <!-- -->
    """
    # 1. Comentários de bloco (Multi-linha)
    # /* */ (C, Java, JS, CSS, Dart, etc.)
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    
    # Docstrings e blocos multi-linha (Python)
    # Primeiro os triplos duplos, depois os triplos simples
    code = re.sub(r'"""(.*?)"""', '', code, flags=re.DOTALL)
    code = re.sub(r"'''(.*?)'''", '', code, flags=re.DOTALL)
    
    # <!-- --> (HTML/XML)
    code = re.sub(r'<!--.*?-->', '', code, flags=re.DOTALL)
    
    # 2. Comentários de linha única
    # Note: A ordem importa para não confundir // com parte de outra coisa
    # // (C-style, JS, Go, Rust, Dart, etc.)
    code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
    # # (Python, Shell, Ruby, etc.)
    code = re.sub(r'#.*$', '', code, flags=re.MULTILINE)
    code = re.sub(r'# .*$', '', code, flags=re.MULTILINE)
    # -- (SQL, Lua, Haskell, etc.)
    code = re.sub(r'--.*$', '', code, flags=re.MULTILINE)
    # ; (Assembly, Lisp, Clojure, etc.)
    code = re.sub(r';.*$', '', code, flags=re.MULTILINE)
    # % (Matlab, LaTeX, Erlang)
    code = re.sub(r'%.*$', '', code, flags=re.MULTILINE)

    return code
