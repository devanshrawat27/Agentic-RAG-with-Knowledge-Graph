"""Provider selection: a hosted Ollama key takes priority over Gemini."""

from app.core.config import Settings, get_settings
from app.core import llm as llm_module


def _reset_caches() -> None:
    get_settings.cache_clear()
    llm_module.get_ollama_llm.cache_clear()
    llm_module.get_gemini_llm.cache_clear()


def test_has_ollama_key_flag():
    assert Settings(ollama_api_key="abc").has_ollama_key is True
    assert Settings(ollama_api_key="").has_ollama_key is False
    assert Settings(ollama_api_key="   ").has_ollama_key is False


def test_ollama_key_builds_hosted_client(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test-key-123")
    monkeypatch.setenv("OLLAMA_CLOUD_BASE_URL", "https://ollama.com")
    monkeypatch.setenv("OLLAMA_CLOUD_MODEL", "")
    _reset_caches()

    model = llm_module.get_ollama_llm()

    assert type(model).__name__ == "ChatOllama"
    assert model.base_url == "https://ollama.com"
    headers = model.client_kwargs["headers"]
    assert headers["Authorization"] == "Bearer test-key-123"


def test_ollama_key_wins_over_gemini(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test-key-123")
    _reset_caches()

    assert type(llm_module.get_llm()).__name__ == "ChatOllama"
