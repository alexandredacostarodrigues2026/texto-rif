from typing import Any

import httpx

from app.core.config import get_settings


async def gerar_resumo_investigativo(texto: str) -> dict[str, Any]:
    """Optional Ollama integration. Extraction does not depend on this function."""
    settings = get_settings()
    prompt = (
        "Classifique os indícios financeiros e gere síntese objetiva para auditor fiscal. "
        "Retorne JSON com categorias e resumo.\n\n"
        f"{texto[:12000]}"
    )
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            f"{settings.ollama_url}/api/generate",
            json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
        )
        response.raise_for_status()
        return response.json()
