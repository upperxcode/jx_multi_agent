import sys
import traceback

print(f"Python Executable: {sys.executable}")
print("Tentando importar strands-agents-tools...")

try:
    from strands_tools.file_read import file_read
    print("[OK] strands_tools.file_read")
except ImportError:
    print("[FAIL] strands_tools.file_read")
    traceback.print_exc()

try:
    from strands_tools.use_browser import use_browser
    print("[OK] strands_tools.use_browser")
except ImportError:
    print("[FAIL] strands_tools.use_browser")
    traceback.print_exc()
except Exception:
    print("[FAIL] Outro erro em use_browser")
    traceback.print_exc()
