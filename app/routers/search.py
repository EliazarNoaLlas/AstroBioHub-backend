"""
Nombre del proyecto/archivo: search.py
Propósito: Router principal para endpoints de búsqueda científica, incluyendo búsquedas avanzadas, autocompletado, historial y gestión de búsquedas guardadas, así como generación de overview y vista previa de artículos.
Autor: Eliazar Noa Llascanoa
Fecha de creación: 04/10/2025
Empresa/Organización: AstroBioHub
Versión: 1.0.0
Última modificación: 04/10/2025
"""

import logging
import traceback
from functools import wraps
from typing import List, Union, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, Query, Request
from pydantic import BaseModel, Field

from app.models.schemas import (
    SearchRequest, OverviewRequest, PaperPreviewRequest,
    DiscoverOverview, AcademicOverview,
    PaperPreviewDiscover, PaperPreviewAcademic,
    SavedSearch, SearchMode
)
from app.services.overview_generator import OverviewGeneratorService
from app.services.search_service import SearchService

# ================================
# CONFIGURACIÓN DEL ROUTER
# ================================
router = APIRouter(prefix="/search", tags=["Search"])
logger = logging.getLogger("search_router")


# ================================
# DEPENDENCIAS
# ================================
def get_search_service(request: Request) -> SearchService:
    """
    Inyección de dependencia para SearchService.
    Permite acceder al servicio de búsqueda desde los endpoints.
    """
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(status_code=500, detail="Database not initialized")
    return SearchService(db)


def get_overview_service(request: Request) -> OverviewGeneratorService:
    """
    Inyección de dependencia para OverviewGeneratorService.
    Permite generar overviews y vistas previas de artículos.
    """
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(status_code=500, detail="Database not initialized")
    return OverviewGeneratorService(db)


# ================================
# MODELOS DE RESPUESTA
# ================================
class SearchResponse(BaseModel):
    """Modelo de respuesta para resultados de búsqueda científica"""
    query: str = Field(..., description="Consulta de búsqueda realizada")
    mode: str = Field(..., description="Modo de búsqueda: keyword | semantic | hybrid | discover | academic")
    results_count: int = Field(..., ge=0, description="Número total de resultados encontrados")
    results: List[Dict[str, Any]] = Field(default_factory=list, description="Lista de artículos encontrados")


# ================================
# DECORADOR GLOBAL DE MANEJO DE ERRORES
# ================================
def handle_exceptions(func):
    """
    Decorador global para capturar excepciones en endpoints FastAPI.
    Compatible con funciones asíncronas y mantiene metadatos originales.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except HTTPException:
            # Propagar errores HTTP normales de FastAPI
            raise
        except Exception as e:
            # Loguear error y retornar HTTP 500
            func_name = getattr(func, "__name__", "unknown_func")
            logger.error(f"Exception in {func_name}: {e}")
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
    return wrapper


# ================================
# ENDPOINTS
# ================================

@router.post(
    "/",
    response_model=SearchResponse,
    summary="Buscar artículos científicos",
    response_description="Resultados detallados de la búsqueda"
)
@handle_exceptions
async def search_articles(
    search_req: SearchRequest,
    service: SearchService = Depends(get_search_service)
):
    """
    Búsqueda avanzada de artículos científicos.
    Modos soportados:
    - **keyword**: búsqueda textual tradicional
    - **semantic**: embeddings y similitud semántica
    - **hybrid**: combinación de ambos
    - **discover / academic**: generan overview automático
    """
    # Ejecutar búsqueda en el servicio
    results = await service.search(
        query=search_req.query,
        mode=search_req.mode,
        filters=search_req.filters,
        limit=search_req.limit
    )

    # Retornar en formato validado por Pydantic
    return SearchResponse(
        query=search_req.query,
        mode=search_req.mode,
        results_count=len(results or []),
        results=results or []
    )


@router.post(
    "/overview",
    response_model=Union[DiscoverOverview, AcademicOverview],
    summary="Generar overview (Discover / Academic)"
)
@handle_exceptions
async def generate_overview(
        request: OverviewRequest,
        service: OverviewGeneratorService = Depends(get_overview_service)
):
    """
    Genera un overview resumido del tema de búsqueda.
    - **Discover:** narrativo y visual
    - **Academic:** técnico, con citas y gaps de investigación
    """
    if request.mode == SearchMode.DISCOVER:
        return await service.generate_discover_overview(request.query, request.limit)
    elif request.mode == SearchMode.ACADEMIC:
        return await service.generate_academic_overview(request.query, request.limit)
    else:
        raise HTTPException(status_code=400, detail=f"Invalid mode: {request.mode}")


@router.get(
    "/autocomplete",
    summary="Autocompletado de búsqueda"
)
@handle_exceptions
async def autocomplete(
        q: str = Query(..., min_length=2, max_length=100, description="Texto parcial a autocompletar"),
        limit: int = Query(10, ge=1, le=20, description="Número máximo de sugerencias"),
        service: SearchService = Depends(get_search_service)
):
    """
    Devuelve sugerencias de búsqueda basadas en títulos, keywords u organismos.
    """
    suggestions = await service.autocomplete(q, limit)
    return {"query": q, "suggestions": suggestions}


@router.get(
    "/history",
    summary="Historial de búsquedas de usuario"
)
@handle_exceptions
async def get_search_history(
        user_id: str = Query(..., description="ID del usuario"),
        limit: int = Query(50, ge=1, le=200),
        service: SearchService = Depends(get_search_service)
):
    """
    Obtiene el historial de búsquedas recientes de un usuario.
    """
    history = await service.get_search_history(user_id, limit)
    return {"user_id": user_id, "count": len(history), "history": history}


@router.get(
    "/saved",
    summary="Búsquedas guardadas"
)
@handle_exceptions
async def get_saved_searches(
        user_id: str = Query(..., description="ID del usuario"),
        service: SearchService = Depends(get_search_service)
):
    """
    Obtiene todas las búsquedas guardadas de un usuario.
    """
    saved = await service.get_saved_searches(user_id)
    return {"user_id": user_id, "count": len(saved), "saved_searches": saved}


@router.post(
    "/saved",
    summary="Guardar búsqueda favorita"
)
@handle_exceptions
async def save_search(
        saved_search: SavedSearch,
        service: SearchService = Depends(get_search_service)
):
    """
    Guarda una búsqueda como favorita para el usuario.
    """
    result = await service.save_search(saved_search)
    return {"message": "Search saved successfully", "search_id": result}


@router.delete(
    "/saved/{search_id}",
    summary="Eliminar búsqueda guardada"
)
@handle_exceptions
async def delete_saved_search(
        search_id: str,
        user_id: str = Query(..., description="ID del usuario"),
        service: SearchService = Depends(get_search_service)
):
    """
    Elimina una búsqueda guardada por el usuario.
    """
    success = await service.delete_saved_search(search_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Search not found")
    return {"message": "Search deleted successfully"}


@router.post(
    "/papers/preview",
    response_model=Union[PaperPreviewDiscover, PaperPreviewAcademic],
    summary="Vista previa de artículo científico"
)
@handle_exceptions
async def get_paper_preview(
        request: PaperPreviewRequest,
        service: OverviewGeneratorService = Depends(get_overview_service)
):
    """
    Obtiene un resumen rápido de un artículo científico.
    - **Discover:** vista narrativa y accesible
    - **Academic:** incluye metodología y resultados destacados
    """
    preview = await service.get_paper_preview(request.paper_id, request.mode)
    if not preview:
        raise HTTPException(status_code=404, detail=f"Paper '{request.paper_id}' not found")
    return preview
