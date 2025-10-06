"""
Router de analytics - Análisis y estadísticas
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from typing import Optional

from app.services.analytics_service import AnalyticsService

router = APIRouter()


def get_analytics_service(request: Request) -> AnalyticsService:
    """Dependency injection"""
    return AnalyticsService(request.app.state.db)


@router.get("/trends")
async def get_trends(
        period: str = Query(default="yearly", description="yearly, monthly, quarterly"),
        metric: str = Query(default="publications", description="publications, organisms, conditions"),
        year_start: Optional[int] = Query(None),
        year_end: Optional[int] = Query(None),
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Análisis de tendencias temporales

    Métricas disponibles:
    - publications: Número de publicaciones
    - organisms: Organismos más estudiados
    - conditions: Condiciones más investigadas
    """
    try:
        trends = await service.get_trends(period, metric, year_start, year_end)
        return {
            "period": period,
            "metric": metric,
            "data": trends
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/organisms")
async def get_organisms_stats(
        limit: int = Query(default=20, ge=1, le=100),
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Estadísticas por organismo estudiado

    Retorna:
    - Organismos más estudiados
    - Número de publicaciones por organismo
    - Tendencias temporales
    """
    try:
        stats = await service.get_organisms_stats(limit)
        return {
            "total_organisms": len(stats),
            "top_organisms": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conditions")
async def get_conditions_stats(
        limit: int = Query(default=20, ge=1, le=100),
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Estadísticas por condiciones espaciales

    Retorna:
    - Condiciones más investigadas
    - Distribución por tipo
    - Asociaciones con organismos
    """
    try:
        stats = await service.get_conditions_stats(limit)
        return {
            "total_conditions": len(stats),
            "top_conditions": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/journals")
async def get_journals_stats(
        limit: int = Query(default=20, ge=1, le=100),
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Top revistas donde se publican estudios

    Retorna:
    - Revistas principales
    - Número de publicaciones
    - Impact factors
    - Distribución temporal
    """
    try:
        stats = await service.get_journals_stats(limit)
        return {
            "total_journals": len(stats),
            "top_journals": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/gaps")
async def identify_research_gaps(
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Identificación de vacíos en la investigación

    Analiza:
    - Áreas poco exploradas
    - Organismos sin estudiar
    - Combinaciones de condiciones faltantes
    - Gaps metodológicos
    """
    try:
        gaps = await service.identify_gaps()
        return {
            "gaps_count": len(gaps),
            "research_gaps": gaps
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/missions")
async def get_missions_stats(
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Estadísticas por misión espacial
    """
    try:
        stats = await service.get_missions_stats()
        return {
            "total_missions": len(stats),
            "missions": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/collaborations")
async def get_collaboration_network(
        limit: int = Query(default=50, ge=1, le=200),
        service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Red de colaboraciones entre instituciones y autores
    """
    try:
        network = await service.get_collaboration_network(limit)
        return network
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))