"""
Servicio de artículos - Gestión y procesamiento
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional
from bson import ObjectId
import json
from datetime import datetime

from app.config import settings
from app.models.schemas import ArticleFilter, ProcessArticleRequest
from app.services.gemini_service import GeminiService


class ArticleService:
    """Servicio para gestión de artículos"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]
        self.gemini_service = GeminiService()

    async def list_articles(self, filters: ArticleFilter) -> List[Dict]:
        """Lista artículos con filtros"""

        query = self._build_filter_query(filters)

        # Proyección para optimizar respuesta
        projection = {
            "publication_info.title": 1,
            "authors": 1,
            "publication_info.dates.published": 1,
            "publication_info.journal.name": 1,
            "content.abstract.full_text": 1,
            "keywords.all_keywords_normalized": 1,
            "biological_entities.organisms": 1,
            "identifiers": 1,
            "metadata.quality_score": 1
        }

        cursor = self.articles.find(query, projection).skip(filters.skip).limit(filters.limit)
        articles = await cursor.to_list(length=filters.limit)

        return [self._format_article_summary(a) for a in articles]

    async def count_articles(self, filters: ArticleFilter) -> int:
        """Cuenta artículos que cumplen filtros"""
        query = self._build_filter_query(filters)
        return await self.articles.count_documents(query)

    async def get_article(self, article_id: str) -> Optional[Dict]:
        """Obtiene artículo completo por ID"""

        article = None

        # Intentar ObjectId
        if ObjectId.is_valid(article_id):
            article = await self.articles.find_one({"_id": ObjectId(article_id)})

            # Intentar otros identificadores
            if not article:
                article = await self.articles.find_one({
                    "$or": [
                        {"identifiers.pmcid": article_id},
                        {"identifiers.pmid": article_id},
                        {"identifiers.doi": article_id},
                        {"identifiers.internal_id": article_id}
                    ]
                })

            return article

    async def process_article(self, request: ProcessArticleRequest) -> Dict:
        """Procesa e ingesta un nuevo artículo"""

        # Aquí integrarías tu código de parsing XML y extracción LLM
        # Por ahora, devuelvo un placeholder

        article_data = {
            "metadata": {
                "extraction_timestamp": datetime.utcnow().isoformat(),
                "processing_status": "processed",
                "llm_extracted": True
            },
            "identifiers": {
                "pmcid": request.pmc_id,
                "pmid": request.pmid,
                "doi": request.doi
            }
            # Aquí irían todos los campos extraídos
        }

        result = await self.articles.insert_one(article_data)

        return {
            "article_id": str(result.inserted_id),
            "pmcid": request.pmc_id,
            "status": "success"
        }

    async def process_articles_bulk(self, pmc_ids: List[str]) -> List[Dict]:
        """Procesa múltiples artículos"""

        results = []
        for pmc_id in pmc_ids:
            try:
                request = ProcessArticleRequest(pmc_id=pmc_id)
                result = await self.process_article(request)
                results.append(result)
            except Exception as e:
                results.append({
                    "pmcid": pmc_id,
                    "status": "failed",
                    "error": str(e)
                })

        return results

    async def generate_summary(self, article_id: str, summary_type: str) -> Optional[Dict]:
        """Genera resumen adaptativo"""

        article = await self.get_article(article_id)
        if not article:
            return None

        content = article.get("content", {})
        abstract = content.get("abstract", {}).get("full_text", "")

        prompt = self._build_summary_prompt(article, summary_type)

        summary_text = await self.gemini_service.generate_text(prompt)

        return {
            "type": summary_type,
            "content": summary_text,
            "generated_at": datetime.utcnow().isoformat()
        }

    async def get_related_articles(self, article_id: str, limit: int) -> List[Dict]:
        """Encuentra artículos relacionados"""

        article = await self.get_article(article_id)
        if not article:
            return []

        # Extraer entidades del artículo
        organisms = [
            o.get("scientific_name")
            for o in article.get("biological_entities", {}).get("organisms", [])
        ]
        keywords = article.get("keywords", {}).get("all_keywords_normalized", [])

        # Buscar artículos con entidades similares
        query = {
            "_id": {"$ne": ObjectId(article_id) if ObjectId.is_valid(article_id) else article_id},
            "$or": [
                {"biological_entities.organisms.scientific_name": {"$in": organisms}},
                {"keywords.all_keywords_normalized": {"$in": keywords[:5]}}
            ]
        }

        cursor = self.articles.find(query).limit(limit)
        related = await cursor.to_list(length=limit)

        return [self._format_article_summary(a) for a in related]

    async def generate_insights(self, article_id: str) -> Optional[Dict]:
        """Genera insights automáticos"""

        article = await self.get_article(article_id)
        if not article:
            return None

        content = article.get("content", {})
        abstract = content.get("abstract", {}).get("full_text", "")
        results = content.get("sections", {}).get("results", {}).get("content", "")
        conclusions = content.get("sections", {}).get("conclusions", {}).get("content", "")

        prompt = f"""
Analyze this scientific paper and generate insights.

Abstract: {abstract[:1000]}
Results: {results[:1500]}
Conclusions: {conclusions[:1000]}

Provide a JSON response with:
{{
    "key_findings": ["finding 1", "finding 2", "finding 3"],
    "implications": ["implication 1", "implication 2"],
    "limitations": ["limitation 1", "limitation 2"],
    "future_directions": ["direction 1", "direction 2"]
}}
"""

        return await self.gemini_service.generate_json(prompt)

    def _build_filter_query(self, filters: ArticleFilter) -> Dict:
        """Construye query de MongoDB desde filtros"""
        query = {}

        if filters.organisms:
            query["biological_entities.organisms.scientific_name"] = {"$in": filters.organisms}

        if filters.conditions:
            query["experimental_details.conditions.name"] = {"$in": filters.conditions}

        if filters.year_start or filters.year_end:
            date_query = {}
            if filters.year_start:
                date_query["$gte"] = f"{filters.year_start}-01-01"
            if filters.year_end:
                date_query["$lte"] = f"{filters.year_end}-12-31"
            query["publication_info.dates.published"] = date_query

        if filters.journals:
            query["publication_info.journal.name"] = {"$in": filters.journals}

        if filters.mission:
            query["space_context.mission.name"] = filters.mission

        return query

    def _format_article_summary(self, article: Dict) -> Dict:
        """Formatea resumen de artículo"""
        pub_info = article.get("publication_info", {})

        return {
            "id": str(article.get("_id")),
            "pmcid": article.get("identifiers", {}).get("pmcid"),
            "title": pub_info.get("title", ""),
            "authors": [a.get("full_name", "") for a in article.get("authors", [])[:3]],
            "year": pub_info.get("dates", {}).get("published", "")[:4],
            "journal": pub_info.get("journal", {}).get("name", ""),
            "abstract": article.get("content", {}).get("abstract", {}).get("full_text", "")[:300],
            "keywords": article.get("keywords", {}).get("all_keywords_normalized", [])[:5],
            "organisms": [
                o.get("scientific_name", "")
                for o in article.get("biological_entities", {}).get("organisms", [])
            ],
            "quality_score": article.get("metadata", {}).get("quality_score", 0)
        }

    def _build_summary_prompt(self, article: Dict, summary_type: str) -> str:
        """Construye prompt para generar resumen"""

        content = article.get("content", {})
        pub_info = article.get("publication_info", {})

        title = pub_info.get("title", "")
        abstract = content.get("abstract", {}).get("full_text", "")

        if summary_type == "executive":
            return f"""
Create a brief executive summary (3-4 sentences) of this paper:

Title: {title}
Abstract: {abstract}

Focus on main findings and practical implications.
"""
        elif summary_type == "technical":
            return f"""
Create a detailed technical summary of this paper:

Title: {title}
Abstract: {abstract}

Include methodology, results, and technical details.
"""
        elif summary_type == "educational":
            return f"""
Create an educational summary suitable for students or general audience:

Title: {title}
Abstract: {abstract}

Explain concepts clearly and avoid jargon.
"""
        else:  # structured
            return f"""
Create a structured summary with sections:

Title: {title}
Abstract: {abstract}

Format:
- Background
- Methods
- Results
- Conclusions
"""
