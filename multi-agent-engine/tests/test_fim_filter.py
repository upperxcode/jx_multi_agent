import pytest
from src.core.utils.stream_filters import fim_stream_filter

async def stream_from_list(items):
    for item in items:
        yield item

@pytest.mark.asyncio
async def test_fim_stream_filter_basic():
    input_data = ["hello ", "world"]
    stream = stream_from_list(input_data)
    result = ""
    async for chunk in fim_stream_filter(stream):
        result += chunk
    assert result == "hello world"

@pytest.mark.asyncio
async def test_fim_stream_filter_stops_at_suffix_anchor():
    # Teste se para quando encontra o sufixo literal (âncora)
    suffix = "\nLIMIT 10;"
    input_data = [
        "SELECT * FROM users",
        "\nLIMIT 10;",
        " junk after stop"
    ]
    stream = stream_from_list(input_data)
    result = ""
    async for chunk in fim_stream_filter(stream, suffix=suffix):
        result += chunk
    # Deve parar EXATAMENTE antes do sufixo re-gerado
    assert result == "SELECT * FROM users"

@pytest.mark.asyncio
async def test_fim_stream_filter_deepseek_tags():
    # Teste com tags do DeepSeek
    input_data = [
        "<｜fim begin｜>",
        "def hello():",
        "<｜fim hole｜>",
        "    print('world')",
        "<｜fim end｜>",
        "hello()"
    ]
    stream = stream_from_list(input_data)
    result = ""
    async for chunk in fim_stream_filter(stream):
        result += chunk
    assert result == "    print('world')"

@pytest.mark.asyncio
async def test_fim_stream_filter_user_repetition_sql():
    # Caso do usuário: Repetição do LIMIT 10 após a tag
    suffix = "\nLIMIT 10;"
    input_data = [
        "<|fim_prefix|>",
        "SELECT name FROM users",
        "<|fim_suffix|>",
        "\nLIMIT 10;",
        "<|fim_middle|>",
        " WHERE id = 1",
        "<|fim_suffix|>",
        "\nLIMIT 10;"
    ]
    stream = stream_from_list(input_data)
    result = ""
    async for chunk in fim_stream_filter(stream, suffix=suffix):
        result += chunk
    # Deve pegar o middle e parar antes do próximo suffix
    assert result == " WHERE id = 1"
