import os

class TemplateLoader:
    def __init__(self, templates_dir: str = "src/core/templates/html"):
        # Resolve path absoluto baseado na raiz do projeto
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        self.templates_dir = os.path.join(base_path, templates_dir)

    def load(self, template_name: str) -> str:
        """Carrega o conteúdo de um arquivo HTML."""
        file_path = os.path.join(self.templates_dir, template_name)
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Template não encontrado: {file_path}")
            
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
