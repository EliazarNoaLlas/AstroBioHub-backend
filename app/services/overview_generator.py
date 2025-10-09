"""
Servicio de generación de overviews
"""
import datetime

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional, Union
from app.services.gemini_service import GeminiService
import json
import asyncio
import time
import logging

from app.config import settings
from app.models.schemas import (
    SearchMode, DiscoverOverview, AcademicOverview,
    HeroImage, Section, ContentBlock, RelatedPaper, RelatedPaperAcademic,
    AcademicRelatedPaper, RelevantResult, ResearchGap, PaperPreviewDiscover, PaperPreviewAcademic,
    AcademicSection, AcademicContentBlock, TextSegment, DiscoverSection, DiscoverContentBlock
)
from app.services.search_service import SearchService

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class OverviewGeneratorService:
    """Servicio para generar overviews y previews"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]
        self.search_service = SearchService(db)
        self.gemini_service = GeminiService()
        self.last_request_time = 0
        self.request_delay = 1.0  # 1 segundo entre requests

    async def _make_gemini_request_with_rate_limit(self, messages: List[Dict], model: str = None, **kwargs) -> Dict:
        """Realiza una llamada a Gemini con rate limiting y manejo de errores"""
        try:
            # Rate limiting: esperar si es necesario
            current_time = time.time()
            time_since_last_request = current_time - self.last_request_time

            if time_since_last_request < self.request_delay:
                wait_time = self.request_delay - time_since_last_request
                print(f"⏳ Rate limiting: esperando {wait_time:.2f}s...")
                await asyncio.sleep(wait_time)

            self.last_request_time = time.time()

            # Realizar la llamada a Gemini
            prompt = messages[0].get('content', '') if messages else ''
            response_text = await self.gemini_service.generate_text(prompt)

            # Simular respuesta similar a OpenAI
            class MockResponse:
                def __init__(self, text):
                    self.choices = [MockChoice(text)]

            class MockChoice:
                def __init__(self, text):
                    self.message = MockMessage(text)

            class MockMessage:
                def __init__(self, text):
                    self.content = text

            return MockResponse(response_text)

        except Exception as e:
            error_msg = str(e).lower()

            # Manejar diferentes tipos de errores
            if "rate limit" in error_msg or "429" in error_msg:
                print("⚠️ Rate limit alcanzado, aumentando delay...")
                self.request_delay = min(self.request_delay * 2, 10.0)  # Máximo 10 segundos
                await asyncio.sleep(self.request_delay)
                raise e
            elif "quota" in error_msg or "insufficient" in error_msg:
                print("❌ Quota de Gemini excedida")
                raise e
            else:
                print(f"❌ Error en llamada a Gemini: {e}")
                raise e

    async def generate_discover_overview(
            self,
            query: str,
            limit: int = 10
    ) -> DiscoverOverview:
        """Genera overview en modo Discover (divulgativo)"""

        # Buscar artículos relevantes
        articles = await self.search_service.search(
            query=query,
            mode=SearchMode.SEMANTIC,
            filters=None,
            limit=limit
        )

        if not articles:
            raise ValueError("No articles found for query")

        # Obtener artículos completos
        full_articles = await self._get_full_articles([a["id"] for a in articles[:5]])

        # Extraer entidades
        organisms = set()
        conditions = set()
        keywords = set()

        for article in full_articles:
            bio_entities = article.get("biological_entities", {})
            for org in bio_entities.get("organisms", []):
                if org.get("scientific_name"):
                    organisms.add(org["scientific_name"])

            exp_details = article.get("experimental_details", {})
            for cond in exp_details.get("conditions", []):
                if cond.get("name"):
                    conditions.add(cond["name"])

            kws = article.get("keywords", {}).get("all_keywords_normalized", [])
            keywords.update(kws[:5])

        # Generar contenido con LLM
        llm_content = await self._generate_discover_content(
            query=query,
            articles=full_articles,
            organisms=list(organisms),
            conditions=list(conditions),
            keywords=list(keywords)
        )

        # Construir respuesta
        title = llm_content.get("title", query.title())

        hero_image = HeroImage(
            src="https://images.unsplash.com/photo-1446776877081-d282a0f896e2",
            alt=f"Research on {query}",
            caption=f"Scientific research exploring {query} in space environments"
        )

        # Secciones estructuradas con contenido rico
        sections = []

        # 1. Sección de Introducción/Background con múltiples bloques
        intro_section = llm_content.get("introduction_section", {})
        intro_blocks = []
        
        # Primer bloque: texto principal
        if intro_section.get("opening_text"):
            intro_blocks.append(DiscoverContentBlock(
                text=intro_section["opening_text"],
                type="text"
            ))
        
        # Segundo bloque: imagen + contexto
        if intro_section.get("context_text"):
            intro_blocks.append(DiscoverContentBlock(
                text=intro_section["context_text"],
                image={
                    "src": "https://images.unsplash.com/photo-1559757148-5c350d0d3c56",
                    "alt": "Scientific research overview",
                    "caption": "Overview of research findings in space biology"
                },
                type="text"
            ))
        
        if intro_blocks:
            sections.append(DiscoverSection(
                title=intro_section.get("title", "Introduction"),
                contentBlocks=intro_blocks
            ))

        # 2. Sección de Hallazgos Clave
        findings_section = llm_content.get("key_findings_section", {})
        if findings_section.get("content"):
            findings_blocks = []
            
            # Bloque principal de hallazgos
            findings_blocks.append(DiscoverContentBlock(
                text=findings_section["content"],
                type="text"
            ))
            
            # Bloque adicional si hay detalles
            if findings_section.get("details"):
                findings_blocks.append(DiscoverContentBlock(
                    text=findings_section["details"],
                    image={
                        "src": "https://images.unsplash.com/photo-1530497610245-94d3c16cda28",
                        "alt": "Research findings",
                        "caption": "Key discoveries in space biology research"
                    },
                    type="text"
                ))
            
            sections.append(DiscoverSection(
                title=findings_section.get("title", "Key Findings"),
                contentBlocks=findings_blocks
            ))

        # 3. Sección de Metodologías/Organismos
        methods_section = llm_content.get("methods_section", {})
        if methods_section.get("content"):
            methods_blocks = []
            
            methods_blocks.append(DiscoverContentBlock(
                text=methods_section["content"],
                type="text"
            ))
            
            # Agregar información sobre organismos si está disponible
            if organisms and methods_section.get("organisms_detail"):
                methods_blocks.append(DiscoverContentBlock(
                    text=methods_section["organisms_detail"],
                    type="text"
                ))
            
            sections.append(DiscoverSection(
                title=methods_section.get("title", "Research Methods & Model Organisms"),
                contentBlocks=methods_blocks
            ))

        # 4. Sección de Implicaciones/Aplicaciones
        implications_section = llm_content.get("implications_section", {})
        if implications_section.get("content"):
            implications_blocks = []
            
            implications_blocks.append(DiscoverContentBlock(
                text=implications_section["content"],
                image={
                    "src": "https://images.unsplash.com/photo-1454165804606-c3d57bc86b40",
                    "alt": "Future applications",
                    "caption": "Implications for space exploration and human health"
                },
                type="text"
            ))
            
            # Bloque de futuras direcciones si está disponible
            if implications_section.get("future_directions"):
                implications_blocks.append(DiscoverContentBlock(
                    text=implications_section["future_directions"],
                    type="text"
                ))
            
            sections.append(DiscoverSection(
                title=implications_section.get("title", "Implications & Future Directions"),
                contentBlocks=implications_blocks
            ))

        # Fallback: asegurar que haya al menos 3 secciones con contenido
        if len(sections) < 3:
            # Agregar sección de fallback basada en datos disponibles
            fallback_blocks = []
            
            if organisms:
                fallback_blocks.append(DiscoverContentBlock(
                    text=f"This research focuses on understanding how organisms like {', '.join(organisms[:3])} respond to space conditions. "
                         f"These model organisms help scientists uncover fundamental biological processes that are affected by microgravity and radiation.",
                    type="text"
                ))
            
            if conditions:
                fallback_blocks.append(DiscoverContentBlock(
                    text=f"Researchers examine conditions such as {', '.join(conditions[:3])} to understand their impact on living systems. "
                         f"These studies are crucial for ensuring astronaut safety and success in long-duration space missions.",
                    type="text"
                ))
            
            if fallback_blocks:
                sections.append(DiscoverSection(
                    title="Research Focus",
                    contentBlocks=fallback_blocks
                ))
        
        # Contar total de contentBlocks
        total_blocks = sum(len(section.contentBlocks) for section in sections)
        
        # Si hay menos de 4 contentBlocks en total, agregar más contenido
        if total_blocks < 4 and sections:
            # Agregar un bloque adicional a la última sección
            last_section = sections[-1]
            last_section.contentBlocks.append(DiscoverContentBlock(
                text=f"The exploration of {query} represents a critical frontier in space biology. "
                     f"As we venture further into space, understanding these biological processes becomes essential for mission success and crew health. "
                     f"These findings also have potential applications in medicine, biotechnology, and our understanding of life itself.",
                image={
                    "src": "https://images.unsplash.com/photo-1516849677043-ef67c9557e16",
                    "alt": "Space exploration",
                    "caption": "The future of space biology research"
                },
                type="text"
            ))

        # Importancia
        importance = llm_content.get("importance", [
            f"Understanding {query} is crucial for long-duration space missions",
            "Research findings have applications for astronaut health",
            "These studies provide insights for Earth-based medical treatments"
        ])

        # Papers relacionados con información completa
        related_papers = []
        for i, article in enumerate(articles[:5]):
            # Extraer año de la fecha de publicación
            year = ""
            if "year" in article:
                year = str(article["year"])
            elif "publication_date" in article:
                year = str(article["publication_date"])[:4]
            else:
                year = ""
            
            related_papers.append(RelatedPaper(
                id=i + 1,
                mainResearcher=self._get_main_author(article),
                year=year,
                title=article.get("title", "Untitled")
            ))

        return DiscoverOverview(
            title=title,
            heroImage=hero_image,
            sections=sections,
            importance=importance,
            relatedPapers=related_papers
        )

    async def generate_academic_overview(
            self,
            query: str,
            limit: int = 10
    ) -> AcademicOverview:
        """Genera overview en modo Academic (técnico)"""

        # Buscar artículos relevantes
        articles = await self.search_service.search(
            query=query,
            mode=SearchMode.SEMANTIC,
            filters=None,
            limit=limit
        )

        if not articles:
            raise ValueError("No articles found for query")

        # Obtener artículos completos
        full_articles = await self._get_full_articles([a["id"] for a in articles[:10]])

        # Generar análisis con LLM
        llm_analysis = await self._generate_academic_content(
            query=query,
            articles=full_articles
        )

        # Construir respuesta
        title = query.title()

        # Secciones técnicas
        sections = []

        # Introducción con referencias
        intro_segments_raw = llm_analysis.get("introduction_segments", [
            {
                "type": "text",
                "text": "Current research indicates significant biological adaptations occur in space environments."
            },
            {
                "type": "reference",
                "text": "Multiple studies have documented these changes across various biological systems.",
                "citations": [1, 2, 3]
            }
        ])
        intro_segments = [
            TextSegment(**segment) if isinstance(segment, dict) else segment
            for segment in intro_segments_raw
        ]
        sections.append(AcademicSection(contentBlocks=[AcademicContentBlock(segments=intro_segments)]))

        # Metodologías
        if llm_analysis.get("methodology_segments"):
            methodology_segments = [
                TextSegment(**segment) if isinstance(segment, dict) else segment
                for segment in llm_analysis["methodology_segments"]
            ]
            sections.append(AcademicSection(
                contentBlocks=[AcademicContentBlock(segments=methodology_segments)]
            ))

        # Resultados relevantes
        relevant_results = []
        key_findings = llm_analysis.get("key_findings", [])

        for i, finding in enumerate(key_findings[:5], 1):
            relevant_results.append(RelevantResult(
                title=finding.get("title", "Key finding"),
                orderPaperReference=i,
                id=str(i),
                segments=[{"text": finding.get("description", "")}]
            ))

        # Research gaps
        research_gaps = []
        gaps_data = llm_analysis.get("research_gaps", [])

        for i, gap in enumerate(gaps_data[:3], 1):
            research_gaps.append(ResearchGap(
                title=gap.get("title", "Research gap"),
                orderPaperReference=i,
                id=str(i),
                descriptionGap=gap.get("description", ""),
                nextSteps=gap.get("next_steps", [])
            ))

        # Si no hay gaps del LLM, usar defaults
        if not research_gaps:
            research_gaps = [
                ResearchGap(
                    title="Limited long-duration studies",
                    orderPaperReference=1,
                    id="1",
                    descriptionGap="Most research focuses on short to medium duration missions",
                    nextSteps=[
                        "Conduct multi-year longitudinal studies",
                        "Develop extended duration analogs"
                    ]
                ),
                ResearchGap(
                    title="Small sample sizes",
                    orderPaperReference=2,
                    id="2",
                    descriptionGap="Limited astronaut availability constrains statistical power",
                    nextSteps=[
                        "Expand international collaboration",
                        "Utilize animal models more extensively"
                    ]
                )
            ]

        # Papers relacionados
        related_papers = []
        for i, a in enumerate(articles[:10], 1):
            authors_list = a.get("authors", [])[:3]

            related_papers.append(AcademicRelatedPaper(
                id=str(i),
                orderPaperReference=i,
                authors=authors_list,
                year=a.get("year", "N/A"),
                title=a.get("title", ""),
                publicationPlace=a.get("journal", "Unknown"),
                typeResearch="Experimental"
            ))

        return AcademicOverview(
            title=title,
            sections=sections,
            relevantResults=relevant_results,
            researchGaps=research_gaps,
            relatedPapers=related_papers
        )

    async def get_paper_preview(
            self,
            paper_id: str,
            mode: SearchMode
    ) -> Optional[Union[PaperPreviewDiscover, PaperPreviewAcademic]]:
        """
        Genera una vista previa de un artículo científico según el modo solicitado.
        Modo Discover → Resumen breve y accesible.
        Modo Academic → Vista técnica con resultados y conclusiones.
        """

        # ---------------------------------
        # 1️⃣ Buscar artículo por ID o identificadores
        # ---------------------------------
        article = None

        try:
            if ObjectId.is_valid(paper_id):
                article = await self.articles.find_one({"_id": ObjectId(paper_id)})

            if not article:
                article = await self.articles.find_one({
                    "$or": [
                        {"identifiers.pmcid": paper_id},
                        {"identifiers.pmid": paper_id},
                        {"identifiers.doi": paper_id},
                        {"identifiers.internal_id": paper_id}
                    ]
                })
        except Exception as e:
            logger.error(f"Error fetching article '{paper_id}': {e}")
            return None

        if not article:
            logger.warning(f"Article not found for ID: {paper_id}")
            return None

        # ---------------------------------
        # 2️⃣ Generar preview según modo
        # ---------------------------------
        try:
            if mode == SearchMode.DISCOVER:
                return await self._generate_discover_preview(article)
            elif mode == SearchMode.ACADEMIC:
                return await self._generate_academic_preview(article)
            else:
                logger.warning(f"Invalid preview mode: {mode}")
                return None
        except Exception as e:
            logger.error(f"Error generating preview for {paper_id}: {e}")
            return None

    # =====================================================================
    # DISCOVER MODE
    # =====================================================================
    async def _generate_discover_preview(self, article: Dict) -> PaperPreviewDiscover:
        """
        Genera un resumen simple y atractivo del paper (modo Discover).
        Ideal para interfaces orientadas al público general.
        """

        pub_info = article.get("publication_info", {})
        content = article.get("content", {})
        keywords_data = article.get("keywords", {})

        # -----------------------------
        # 1️⃣ Extraer metadatos clave
        # -----------------------------
        title = pub_info.get("title", "Untitled Article")
        authors = [a.get("full_name") for a in article.get("authors", []) if a.get("full_name")] or ["Unknown Author"]

        year = (
                pub_info.get("dates", {}).get("published")
                or pub_info.get("dates", {}).get("collection")
                or ""
        )
        if isinstance(year, str):
            year = year[:4]
        elif isinstance(year, datetime):
            year = str(year.year)

        topics = keywords_data.get("all_keywords_normalized", [])[:5]

        # -----------------------------
        # 2️⃣ Generar resumen
        # -----------------------------
        abstract = content.get("abstract", {}).get("full_text", "")
        if not abstract:
            abstract = content.get("summary", {}).get("text", "")

        summary = (abstract[:500] + "...") if len(abstract) > 500 else (abstract or "No abstract available.")

        # -----------------------------
        # 3️⃣ Construir objeto final
        # -----------------------------
        return PaperPreviewDiscover(
            title=title,
            authors=authors[:2],
            year=year,
            topics=topics,
            summary=summary
        )

    # =====================================================================
    # ACADEMIC MODE
    # =====================================================================
    async def _generate_academic_preview(self, article: Dict) -> PaperPreviewAcademic:
        """
        Genera una vista previa técnica y detallada del artículo (modo Academic).
        Incluye secciones como abstract, resultados, conclusiones y highlights del LLM.
        """

        content = article.get("content", {})

        # -----------------------------
        # 1️⃣ Autores y secciones
        # -----------------------------
        authors = [a.get("full_name") for a in article.get("authors", []) if a.get("full_name")] or ["Unknown Author"]

        abstract = content.get("abstract", {}).get("full_text", "")
        results_section = (
                content.get("sections", {}).get("results", {}).get("content", "")
                or content.get("sections", {}).get("findings", {}).get("content", "")
        )
        conclusions_section = (
                content.get("sections", {}).get("conclusions", {}).get("content", "")
                or content.get("sections", {}).get("discussion", {}).get("content", "")
        )

        # -----------------------------
        # 2️⃣ Highlights generados por LLM
        # -----------------------------
        highlights = []
        try:
            highlights = await self._generate_highlights(abstract, results_section)
        except Exception as e:
            logger.warning(f"Failed to generate highlights: {e}")

        # -----------------------------
        # 3️⃣ Construir respuesta
        # -----------------------------
        results_text = (
                           results_section[:1000] + "..." if results_section and len(
                               results_section) > 1000 else results_section
                       ) or "Results section not available."

        conclusions = (
            conclusions_section[:1000] + "..."
            if conclusions_section and len(conclusions_section) > 1000
            else (conclusions_section or "Conclusions not available.")
        )

        return PaperPreviewAcademic(
            authors=authors,
            highlights=highlights,
            abstract=abstract or "No abstract available.",
            results=results_text,
            conclusions=conclusions
        )

    async def _get_full_articles(self, article_ids: List[str]) -> List[Dict]:
        """Obtiene artículos completos desde MongoDB"""
        from bson import ObjectId

        object_ids = [ObjectId(aid) for aid in article_ids if ObjectId.is_valid(aid)]

        cursor = self.articles.find({"_id": {"$in": object_ids}})
        articles = await cursor.to_list(length=len(object_ids))

        return articles

    async def _generate_discover_content(
            self,
            query: str,
            articles: List[Dict],
            organisms: List[str],
            conditions: List[str],
            keywords: List[str]
    ) -> Dict:
        """Genera contenido divulgativo con LLM"""

        articles_summary = "\n\n".join([
            f"Paper: {a.get('publication_info', {}).get('title', '')}\n"
            f"Abstract: {a.get('content', {}).get('abstract', {}).get('full_text', '')[:300]}"
            for a in articles[:3]
        ])

        prompt = f"""
You are a science communicator expert in space biology creating an engaging discover-mode overview.

Query: "{query}"

Based on these research papers:
{articles_summary}

Key information:
- Organisms studied: {', '.join(organisms[:5]) if organisms else 'Various biological systems'}
- Conditions examined: {', '.join(conditions[:5]) if conditions else 'Space environment conditions'}
- Keywords: {', '.join(keywords[:7]) if keywords else 'Space biology research'}

Create a comprehensive, narrative-driven overview with multiple sections. Each section should tell part of the story.

Provide a JSON response with this exact structure:
{{
    "title": "An engaging, narrative title that captures the essence of the research (e.g., 'Unveiling Life's Journey in Microgravity')",
    
    "introduction_section": {{
        "title": "Introduction" or "Background" or custom title,
        "opening_text": "2-3 engaging paragraphs introducing the topic. Make it accessible and compelling. Explain why this matters.",
        "context_text": "1-2 paragraphs providing context about the research environment and what scientists are discovering."
    }},
    
    "key_findings_section": {{
        "title": "What Scientists Have Discovered" or similar engaging title,
        "content": "2-3 paragraphs describing the main findings from the research. Make it story-like and exciting.",
        "details": "1-2 additional paragraphs diving deeper into specific discoveries or surprising results."
    }},
    
    "methods_section": {{
        "title": "How Scientists Study This" or "Research Approaches" or similar,
        "content": "1-2 paragraphs explaining the research methods in an accessible way.",
        "organisms_detail": "1-2 paragraphs about the model organisms used and why they're important for this research (if organisms data available)."
    }},
    
    "implications_section": {{
        "title": "Why This Matters" or "Impact and Applications" or similar,
        "content": "2 paragraphs about the implications for space exploration, astronaut health, or Earth applications.",
        "future_directions": "1-2 paragraphs about where this research is heading and what questions remain."
    }},
    
    "importance": [
        "First key reason why this research matters (be specific)",
        "Second key reason (relate to real-world applications)",
        "Third key reason (future implications or broader impact)"
    ]
}}

Make the writing engaging, accessible to general audiences, and narrative-driven. Use vivid language but remain accurate.
"""

        return await self.gemini_service.generate_json(prompt)

    async def _generate_academic_content(
            self,
            query: str,
            articles: List[Dict]
    ) -> Dict:
        """Genera contenido académico con LLM"""

        articles_summary = "\n\n".join([
            f"Paper: {a.get('publication_info', {}).get('title', '')}\n"
            f"Abstract: {a.get('content', {}).get('abstract', {}).get('full_text', '')[:400]}"
            for a in articles[:5]
        ])

        prompt = f"""
You are a research scientist analyzing space biology literature.

Query: "{query}"

Papers:
{articles_summary}

Provide a JSON response with:
{{
    "introduction_segments": [
        {{"type": "text", "text": "Technical intro"}},
        {{"type": "reference", "text": "Referenced statement", "citations": [1,2,3]}}
    ],
    "methodology_segments": [
        {{"type": "text", "text": "Common methodologies description"}}
    ],
    "key_findings": [
        {{"title": "Finding 1", "description": "Detailed finding"}},
        {{"title": "Finding 2", "description": "Detailed finding"}}
    ],
    "research_gaps": [
        {{
            "title": "Gap 1",
            "description": "Description",
            "next_steps": ["Step 1", "Step 2"]
        }}
    ]
}}
"""

        return await self.gemini_service.generate_json(prompt)

    async def _generate_highlights(self, abstract: str, results: str) -> List[str]:
        """Genera highlights del paper con LLM"""

        prompt = f"""
Extract 3-5 key highlights from this scientific paper.
Each highlight should be a concise sentence capturing an important finding.

Abstract:
{abstract[:1000]}

Results:
{results[:1000]}

Respond with a JSON array of strings: ["highlight 1", "highlight 2", ...]
"""

        content = await self.gemini_service.generate_json(prompt)
        return content.get("highlights", [])

    def _get_main_author(self, article: Dict) -> str:
        """Obtiene apellido del autor principal"""
        authors = article.get("authors", [])
        if authors:
            name = authors[0]
            # Extraer apellido
            parts = name.split()
            return parts[-1] if parts else "Unknown"
        return "Unknown"