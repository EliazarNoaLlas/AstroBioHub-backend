from enum import Enum

from pydantic import BaseModel, Field


# ==================== ENUMS ====================
class SearchMode(str, Enum):
    discover = "discover"
    academic = "academic"


# ==================== REQUEST MODELS ====================
class SearchOverviewRequest(BaseModel):
    query: str = Field(..., description="Pregunta o tema de búsqueda")
    mode: SearchMode = Field(..., description="Modo de búsqueda")


class PaperPreviewRequest(BaseModel):
    doi: str = Field(..., description="DOI del paper")
    mode: SearchMode = Field(..., description="Modo de vista")


from typing import List, Optional, Literal

from pydantic import BaseModel


# ==================== DISCOVER MODE RESPONSES ====================
class ImageInfo(BaseModel):
    src: str
    alt: str
    caption: str


class DiscoverContentBlock(BaseModel):
    text: str
    image: Optional[ImageInfo] = None


class DiscoverSection(BaseModel):
    contentBlocks: List[DiscoverContentBlock]


class RelatedPaper(BaseModel):
    id: int
    mainResearcher: Optional[str] = None
    year: str
    title: str


class DiscoverOverviewResponse(BaseModel):
    title: str
    heroImage: Optional[ImageInfo] = None
    sections: List[DiscoverSection]
    importance: List[str]
    relatedPapers: List[RelatedPaper]


class DiscoverPaperResponse(BaseModel):
    authors: List[str]
    year: str
    title: str
    topics: List[str]
    summary: str


# ==================== ACADEMIC MODE RESPONSES ====================
class TextSegment(BaseModel):
    type: Literal["text", "reference"]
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
    id: int
    segments: List[RelevantResultSegment]


class ResearchGap(BaseModel):
    title: str
    orderPaperReference: int
    id: int
    descriptionGap: str
    nextSteps: List[str]


class AcademicRelatedPaper(BaseModel):
    id: int
    orderPaperReference: int
    authors: List[str]
    year: str
    title: str
    publicationPlace: str
    typeResearch: str


class AcademicOverviewResponse(BaseModel):
    title: str
    sections: List[AcademicSection]
    relevantResults: List[RelevantResult]
    researchGaps: List[ResearchGap]
    relatedPapers: List[AcademicRelatedPaper]


class AcademicPaperResponse(BaseModel):
    authors: List[str]
    highlights: List[str]
    abstract: str
    results: str
    conclusions: str
