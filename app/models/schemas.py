# app/models/schemas.py
from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field


# ==================== ENUMS ====================
class SearchMode(str, Enum):
    KEYWORD = "keyword"
    SEMANTIC = "semantic"
    HYBRID = "hybrid"
    DISCOVER = "discover"
    ACADEMIC = "academic"


# ==================== REQUEST MODELS ====================
class SearchRequest(BaseModel):
    query: str = Field(..., description="Consulta de búsqueda")
    mode: SearchMode = Field(..., description="Modo de búsqueda")
    filters: Optional[Dict[str, Any]] = Field(None, description="Filtros adicionales")
    limit: int = Field(default=10, ge=1, le=100, description="Número máximo de resultados")


class OverviewRequest(BaseModel):
    query: str = Field(..., description="Consulta o tema de búsqueda")
    mode: SearchMode = Field(..., description="Modo de overview (discover o academic)")
    limit: int = Field(default=5, ge=1, le=20, description="Número máximo de papers")


class PaperPreviewRequest(BaseModel):
    paper_id: str = Field(..., description="ID del paper (puede ser DOI, PMID, PMC)")
    mode: SearchMode = Field(..., description="Modo de vista (discover o academic)")


class SavedSearch(BaseModel):
    user_id: str
    query: str
    mode: SearchMode
    filters: Optional[Dict[str, Any]] = None
    name: Optional[str] = None


class SearchHistory(BaseModel):
    user_id: str
    query: str
    mode: SearchMode
    results_count: int
    timestamp: str


# ==================== DISCOVER MODE RESPONSES ====================
class ImageInfo(BaseModel):
    src: str
    alt: str
    caption: str


class DiscoverContentBlock(BaseModel):
    text: str
    image: Optional[ImageInfo] = None
    type: Optional[str] = "text"  # "text" | "image" | etc.


class DiscoverSection(BaseModel):
    title: Optional[str] = None
    contentBlocks: List[DiscoverContentBlock]


class RelatedPaper(BaseModel):
    id: int  # Cambiado de str a int para coincidir con frontend
    mainResearcher: Optional[str] = None
    year: str
    title: str


class DiscoverOverview(BaseModel):
    title: str
    heroImage: Optional[ImageInfo] = None
    sections: List[DiscoverSection]
    importance: List[str]
    relatedPapers: List[RelatedPaper]


class PaperPreviewDiscover(BaseModel):
    authors: List[str]
    year: str
    title: str
    topics: List[str]
    summary: str


# ==================== ACADEMIC MODE RESPONSES ====================
class TextSegment(BaseModel):
    type: str  # "text" | "reference"
    text: str
    citations: Optional[List[int]] = None


class AcademicContentBlock(BaseModel):
    segments: List[TextSegment]


class AcademicSection(BaseModel):
    contentBlocks: List[AcademicContentBlock]


class RelevantResultSegment(BaseModel):
    text: str
    image: Optional[ImageInfo] = None


class RelevantResult(BaseModel):
    title: str
    orderPaperReference: int
    id: str
    segments: List[RelevantResultSegment]


class ResearchGap(BaseModel):
    title: str
    orderPaperReference: int
    id: str
    descriptionGap: str
    nextSteps: List[str]


class AcademicRelatedPaper(BaseModel):
    id: str
    orderPaperReference: int
    authors: List[str]
    year: str
    title: str
    publicationPlace: str
    typeResearch: str


class AcademicOverview(BaseModel):
    title: str
    sections: List[AcademicSection]
    relevantResults: List[RelevantResult]
    researchGaps: List[ResearchGap]
    relatedPapers: List[AcademicRelatedPaper]


class PaperPreviewAcademic(BaseModel):
    authors: List[str]
    highlights: List[str]
    abstract: str
    results: str
    conclusions: str


class ArticleFilter(BaseModel):
    """Filtros para listar artículos"""
    organisms: Optional[List[str]] = Field(
        None, description="Lista de nombres científicos de organismos"
    )
    conditions: Optional[List[str]] = Field(
        None, description="Condiciones espaciales"
    )
    year_start: Optional[int] = Field(
        None, ge=1900, le=2100, description="Año inicial del rango"
    )
    year_end: Optional[int] = Field(
        None, ge=1900, le=2100, description="Año final del rango"
    )
    journals: Optional[List[str]] = Field(
        None, description="Lista de revistas científicas"
    )
    mission: Optional[str] = Field(
        None, description="Nombre de misión espacial"
    )
    limit: int = Field(
        default=20, ge=1, le=100, description="Número máximo de artículos a devolver"
    )
    skip: int = Field(
        default=0, ge=0, description="Número de artículos a omitir (paginación)"
    )


class ProcessArticleRequest(BaseModel):
    """Solicitud para procesar un artículo"""
    pmc_id: Optional[str] = Field(None, description="ID de PMC")
    pmid: Optional[str] = Field(None, description="ID de PubMed")
    doi: Optional[str] = Field(None, description="DOI del artículo")
    xml_content: Optional[str] = Field(None, description="Contenido XML crudo")

    class Config:
        schema_extra = {
            "example": {
                "pmc_id": "PMC123456",
                "pmid": "987654321",
                "doi": "10.1001/journal.pone.0000001",
                "xml_content": None
            }
        }


class SummaryRequest(BaseModel):
    """Solicitud para generar resumen de un artículo"""
    article_id: str = Field(..., description="ID del artículo")
    summary_type: str = Field(
        default="executive",
        description="Tipos: executive, technical, educational, structured"
    )

    class Config:
        schema_extra = {
            "example": {
                "article_id": "652c7d5f1a2b3c4d5e6f7g8h",
                "summary_type": "executive"
            }
        }

class CompareRequest(BaseModel):
    """
    Solicitud para comparar dos artículos científicos
    """
    article_id_1: str = Field(..., description="ID del primer artículo a comparar")
    article_id_2: str = Field(..., description="ID del segundo artículo a comparar")
    class Config:
        json_schema_extra = {
            "example": {
                "article_id_1": "PMC123456",
                "article_id_2": "PMC654321"
            }
        }

# ==================== SHARED COMPONENTS ====================

class HeroImage(ImageInfo):
    """Imagen principal o ilustrativa"""
    src: str
    alt: str
    caption: Optional[str] = None


class ContentBlock(BaseModel):
    """Bloque de contenido textual o mixto"""
    text: Optional[str] = None
    image: Optional[HeroImage] = None
    segments: Optional[List[Dict[str, Any]]] = None


class Section(BaseModel):
    """Sección estructurada de un overview"""
    title: Optional[str] = None
    contentBlocks: List[ContentBlock]


class RelatedPaperAcademic(BaseModel):
    """Artículo relacionado (modo académico)"""
    id: str
    orderPaperReference: int
    authors: List[str]
    year: str
    title: str
    publicationPlace: str
    typeResearch: str