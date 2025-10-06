"""
Servicio de generación de overviews
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional, Union
from app.services.gemini_service import GeminiService
import json
import asyncio
import time

from app.config import settings
from app.models.schemas import (
    SearchMode, DiscoverOverview, AcademicOverview,
    HeroImage, Section, ContentBlock, RelatedPaper, RelatedPaperAcademic,
    AcademicRelatedPaper, RelevantResult, ResearchGap, PaperPreviewDiscover, PaperPreviewAcademic,
    AcademicSection, AcademicContentBlock, TextSegment
)
from app.services.search_service import SearchService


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

        # Secciones
        sections = []

        # Sección introductoria (sin título)
        intro_blocks = [
            ContentBlock(
                text=llm_content.get("introduction", ""),
                image={
                    "src": "https://images.unsplash.com/photo-1559757148-5c350d0d3c56",
                    "alt": "Scientific research",
                    "caption": "Overview of research findings"
                }
            )
        ]
        sections.append(Section(contentBlocks=intro_blocks))

        # Sección de organismos
        if organisms and llm_content.get("organisms_section"):
            sections.append(Section(
                title="Organisms Studied",
                contentBlocks=[ContentBlock(text=llm_content["organisms_section"])]
            ))

        # Sección de condiciones
        if conditions and llm_content.get("conditions_section"):
            sections.append(Section(
                title="Space Conditions Examined",
                contentBlocks=[ContentBlock(text=llm_content["conditions_section"])]
            ))

        # Importancia
        importance = llm_content.get("importance", [
            f"Understanding {query} is crucial for long-duration space missions",
            "Research findings have applications for astronaut health",
            "These studies provide insights for Earth-based medical treatments"
        ])

        # Papers relacionados
        related_papers = [
            RelatedPaper(
                id=str(i + 1),
                mainResearcher=self._get_main_author(a),
                year=a.get("year", "N/A"),
                title=a.get("title", "")
            )
            for i, a in enumerate(articles[:5])
        ]

        return DiscoverOverview(
            title=title,
            hero_image=hero_image,
            sections=sections,
            importance=importance,
            related_papers=related_papers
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
    ) -> Union[PaperPreviewDiscover, PaperPreviewAcademic]:
        """Genera preview de un paper específico"""

        # Buscar paper por ID
        from bson import ObjectId

        article = None

        # Intentar búsqueda por diferentes identificadores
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

        if not article:
            return None

        # Generar preview según modo
        if mode == SearchMode.DISCOVER:
            return await self._generate_discover_preview(article)
        else:
            return await self._generate_academic_preview(article)

    async def _generate_discover_preview(self, article: Dict) -> PaperPreviewDiscover:
        """Preview simplificado para modo Discover"""

        pub_info = article.get("publication_info", {})
        content = article.get("content", {})
        keywords_data = article.get("keywords", {})

        authors = [
            a.get("full_name", "")
            for a in article.get("authors", [])[:2]
        ]

        year = pub_info.get("dates", {}).get("published", "")[:4]
        title = pub_info.get("title", "")

        topics = keywords_data.get("all_keywords_normalized", [])[:5]

        abstract = content.get("abstract", {}).get("full_text", "")
        summary = abstract[:500] + "..." if len(abstract) > 500 else abstract

        return PaperPreviewDiscover(
            authors=authors,
            year=year,
            title=title,
            topics=topics,
            summary=summary
        )

    async def _generate_academic_preview(self, article: Dict) -> PaperPreviewAcademic:
        """Preview completo para modo Academic"""

        content = article.get("content", {})

        authors = [
            a.get("full_name", "")
            for a in article.get("authors", [])
        ]

        # Generar highlights con LLM
        abstract = content.get("abstract", {}).get("full_text", "")
        results_section = content.get("sections", {}).get("results", {}).get("content", "")

        highlights = await self._generate_highlights(abstract, results_section)

        results_text = results_section[:1000] if results_section else "Results section not available"
        conclusions = content.get("sections", {}).get("conclusions", {}).get("content", "")[:1000]

        return PaperPreviewAcademic(
            authors=authors,
            highlights=highlights,
            abstract=abstract,
            results=results_text,
            conclusions=conclusions or "Conclusions section not available"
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
You are a science communicator expert in space biology.

Create a discover-mode overview for the query: "{query}"

Based on these papers:
{articles_summary}

Organisms studied: {', '.join(organisms[:5])}
Conditions examined: {', '.join(conditions[:5])}
Keywords: {', '.join(keywords[:7])}

Provide a JSON response with:
{{
    "title": "Engaging title for the topic",
    "introduction": "2-3 paragraph narrative introduction (accessible, engaging)",
    "organisms_section": "Paragraph about organisms studied",
    "conditions_section": "Paragraph about space conditions examined",
    "importance": ["3 bullet points about why this research matters"]
}}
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