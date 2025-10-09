"""
Router de artículos - Endpoints para gestión de artículos
"""
import traceback
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends, Query, Request

from app.models.schemas import (
    ArticleFilter, ProcessArticleRequest
)
from app.services.article_service import ArticleService

router = APIRouter()


def get_article_service(request: Request) -> ArticleService:
    """Dependency injection para ArticleService"""
    return ArticleService(request.app.state.db)



@router.get("/")
async def list_articles(
    organisms: Optional[List[str]] = Query(None),
    conditions: Optional[List[str]] = Query(None),
    year_start: Optional[int] = Query(None),
    year_end: Optional[int] = Query(None),
    journals: Optional[List[str]] = Query(None),
    mission: Optional[str] = Query(None),
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    service: ArticleService = Depends(get_article_service)
):
    """
    📚 Lista artículos científicos con filtros opcionales

    Filtros disponibles:
    - organisms: Lista de nombres científicos
    - conditions: Condiciones espaciales
    - year_start/year_end: Rango de años
    - journals: Nombres de revistas
    - mission: Nombre de misión espacial
    """
    try:
        filters = ArticleFilter(
            organisms=organisms,
            conditions=conditions,
            year_start=year_start,
            year_end=year_end,
            journals=journals,
            mission=mission,
            limit=limit,
            skip=skip
        )

        articles = await service.list_articles(filters)
        total = await service.count_articles(filters)

        return {
            "total": total,
            "limit": limit,
            "skip": skip,
            "count": len(articles),
            "articles": articles
        }

    except Exception as e:
        print("❌ Error en /articles:", str(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{article_id}")
async def get_article(
        article_id: str,
        service: ArticleService = Depends(get_article_service)
):
    """
    Obtiene detalle completo de un artículo

    El article_id puede ser:
    - MongoDB ObjectId
    - PMCID
    - PMID
    - DOI
    - internal_id
    """
    try:
        article = await service.get_article(article_id)

        if not article:
            raise HTTPException(
                status_code=404,
                detail=f"Article '{article_id}' not found"
            )

        return article
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process")
async def process_article(
        request: ProcessArticleRequest,
        service: ArticleService = Depends(get_article_service)
):
    """
    Procesa e ingesta un nuevo artículo

    Puede proporcionar:
    - pmc_id: Descarga desde PMC
    - pmid: Busca PMC ID y descarga
    - doi: Busca PMC ID y descarga
    - xml_content: Procesa XML directamente
    """
    try:
        result = await service.process_article(request)

        return {
            "message": "Article processed successfully",
            "article_id": result["article_id"],
            "pmcid": result.get("pmcid"),
            "status": result["status"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bulk/process")
async def process_articles_bulk(
        pmc_ids: List[str],
        service: ArticleService = Depends(get_article_service)
):
    """
    Ingesta masiva de artículos

    Procesa múltiples artículos en batch
    """
    try:
        results = await service.process_articles_bulk(pmc_ids)

        successful = sum(1 for r in results if r["status"] == "success")
        failed = len(results) - successful

        return {
            "total": len(results),
            "successful": successful,
            "failed": failed,
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{article_id}/summary")
async def generate_summary(
        article_id: str,
        summary_type: str = Query(
            default="executive",
            description="Types: executive, technical, educational, structured"
        ),
        service: ArticleService = Depends(get_article_service)
):
    """
    Genera resumen adaptativo de un artículo

    Tipos de resumen:
    - executive: Resumen ejecutivo breve
    - technical: Resumen técnico detallado
    - educational: Resumen educativo accesible
    - structured: Resumen estructurado por secciones
    """
    try:
        summary = await service.generate_summary(article_id, summary_type)

        if not summary:
            raise HTTPException(
                status_code=404,
                detail=f"Article '{article_id}' not found"
            )

        return {
            "article_id": article_id,
            "summary_type": summary_type,
            "summary": summary
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{article_id}/related")
async def get_related_articles(
        article_id: str,
        limit: int = Query(default=10, ge=1, le=50),
        service: ArticleService = Depends(get_article_service)
):
    """
    Obtiene artículos relacionados

    Usa similitud basada en:
    - Entidades compartidas (organismos, genes, etc.)
    - Embeddings semánticos
    - Keywords
    """
    try:
        related = await service.get_related_articles(article_id, limit)

        return {
            "article_id": article_id,
            "count": len(related),
            "related_articles": related
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{article_id}/insights")
async def generate_insights(
        article_id: str,
        service: ArticleService = Depends(get_article_service)
):
    """
    Genera insights automáticos para un artículo

    Insights incluyen:
    - Hallazgos clave
    - Implicaciones
    - Limitaciones
    - Direcciones futuras
    """
    try:
        insights = await service.generate_insights(article_id)

        if not insights:
            raise HTTPException(
                status_code=404,
                detail=f"Article '{article_id}' not found"
            )

        return {
            "article_id": article_id,
            "insights": insights
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))