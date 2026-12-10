"""Health check endpoints."""

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    keys = settings.all_gemini_api_keys
    ollama = settings.has_ollama_key
    return {
        "status": "ok",
        "service": "agentic-rag-backend",
        "version": "0.1.0",
        "llm_configured": bool(keys) or ollama,
        "llm_provider": "ollama" if (ollama or settings.llm_provider == "ollama") else "gemini",
        "ollama_key_configured": ollama,
        "llm_key_count": len(keys),
        "embedding_provider": settings.embedding_provider,
    }
