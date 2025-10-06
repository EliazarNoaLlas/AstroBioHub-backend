"""
Routers para filtros de búsqueda en artículos
"""

from fastapi import APIRouter, HTTPException, Depends, Request, Query
from typing import Optional, List

from app.services.filters_service import FiltersService

# ===== CREACIÓN DEL ROUTER =====
filters_router = APIRouter()


# ===== DEPENDENCIA =====
def get_filters_service(request: Request) -> FiltersService:
    """Devuelve una instancia del servicio de filtros con acceso a la base de datos"""
    return FiltersService(request.app.state.db)


# ===== ENDPOINTS =====

@filters_router.get("/years")
async def get_years(
    service: FiltersService = Depends(get_filters_service)
):
    """
    Obtiene los años de publicación disponibles en los artículos.
    """
    try:
        years = await service.get_years()
        return {"available_years": years}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@filters_router.get("/organisms")
async def get_organisms(
    limit: int = Query(default=50, ge=1, le=500),
    service: FiltersService = Depends(get_filters_service)
):
    """
    Devuelve una lista de organismos biológicos indexados en los artículos.
    """
    try:
        organisms = await service.get_organisms(limit)
        return {"count": len(organisms), "organisms": organisms}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@filters_router.get("/journals")
async def get_journals(
    limit: int = Query(default=50, ge=1, le=500),
    service: FiltersService = Depends(get_filters_service)
):
    """
    Devuelve los journals (revistas científicas) disponibles en la base de datos.
    """
    try:
        journals = await service.get_journals(limit)
        return {"count": len(journals), "journals": journals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@filters_router.get("/missions")
async def get_missions(
    limit: int = Query(default=50, ge=1, le=500),
    service: FiltersService = Depends(get_filters_service)
):
    """
    Devuelve las misiones espaciales presentes en los artículos.
    """
    try:
        missions = await service.get_missions(limit)
        return {"count": len(missions), "missions": missions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@filters_router.get("/conditions")
async def get_conditions(
    limit: int = Query(default=50, ge=1, le=500),
    service: FiltersService = Depends(get_filters_service)
):
    """
    Devuelve las condiciones experimentales más frecuentes en los artículos.
    """
    try:
        conditions = await service.get_conditions(limit)
        return {"count": len(conditions), "conditions": conditions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
