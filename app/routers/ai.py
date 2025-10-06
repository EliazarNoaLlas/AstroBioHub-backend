"""
Routers de Filters y AI
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from typing import List, Optional

from app.services.filters_service import FiltersService
from app.services.ai_service import AIService
from app.models.schemas import CompareRequest

# ===== AI ROUTER =====
ai_router = APIRouter()


def get_ai_service(request: Request) -> AIService:
    return AIService(request.app.state.db)


@ai_router.post("/embeddings")
async def generate_embeddings(
    text: str,
    service: AIService = Depends(get_ai_service)
):
    """
    Genera embeddings para un texto

    Útil para:
    - Búsqueda semántica custom
    - Comparación de textos
    - Clustering
    """
    try:
        embedding = await service.generate_embedding(text)
        return {
            "text": text[:100] + "..." if len(text) > 100 else text,
            "embedding_dimension": len(embedding),
            "embedding": embedding
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@ai_router.post("/summarize")
async def summarize_text(
    text: str,
    max_length: int = Query(default=200, ge=50, le=500),
    service: AIService = Depends(get_ai_service)
):
    """
    Genera resumen de un texto general
    """
    try:
        summary = await service.summarize_text(text, max_length)
        return {
            "original_length": len(text),
            "summary_length": len(summary),
            "summary": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@ai_router.post("/compare")
async def compare_articles(
    request: CompareRequest,
    service: AIService = Depends(get_ai_service)
):
    """
    Compara dos artículos y devuelve similitudes y diferencias

    Análisis incluye:
    - Similitud semántica
    - Temas comunes
    - Metodologías
    - Resultados contrastantes
    """
    try:
        comparison = await service.compare_articles(
            request.article_id_1,
            request.article_id_2
        )

        if not comparison:
            raise HTTPException(
                status_code=404,
                detail="One or both articles not found"
            )

        return comparison
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@ai_router.get("/recommendations")
async def get_recommendations(
    user_id: str = Query(...),
    limit: int = Query(default=10, ge=1, le=50),
    service: AIService = Depends(get_ai_service)
):
    """
    Recomendaciones personalizadas basadas en historial

    Usa:
    - Historial de búsquedas
    - Artículos visitados
    - Preferencias implícitas
    """
    try:
        recommendations = await service.get_recommendations(user_id, limit)
        return {
            "user_id": user_id,
            "count": len(recommendations),
            "recommendations": recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@ai_router.post("/extract-entities")
async def extract_entities(
    text: str,
    service: AIService = Depends(get_ai_service)
):
    """
    Extrae entidades biológicas de un texto

    Identifica:
    - Organismos
    - Genes
    - Proteínas
    - Condiciones
    - Experimentos
    """
    try:
        entities = await service.extract_entities(text)
        return {
            "text_length": len(text),
            "entities": entities
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))