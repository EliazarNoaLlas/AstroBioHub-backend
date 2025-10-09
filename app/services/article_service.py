"""
Servicio de artículos - Gestión y procesamiento
"""
import traceback

from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional
from bson import ObjectId
import json
from datetime import datetime

from app.config import settings
from app.models.schemas import ArticleFilter, ProcessArticleRequest
from app.services.gemini_service import GeminiService


def serialize_mongo_document(document: Dict) -> Dict:
    """
    Convierte un documento de MongoDB a un formato JSON serializable.
    Convierte ObjectId a string y maneja tipos especiales de MongoDB.
    """
    if not document:
        return document
    
    serialized = {}
    for key, value in document.items():
        if isinstance(value, ObjectId):
            serialized[key] = str(value)
        elif isinstance(value, dict):
            serialized[key] = serialize_mongo_document(value)
        elif isinstance(value, list):
            serialized[key] = [
                serialize_mongo_document(item) if isinstance(item, dict) else str(item) if isinstance(item, ObjectId) else item
                for item in value
            ]
        elif isinstance(value, datetime):
            serialized[key] = value.isoformat()
        else:
            serialized[key] = value
    
    return serialized


class ArticleService:
    """Servicio para gestión de artículos"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]
        self.gemini_service = GeminiService()

    async def list_articles(self, filters: ArticleFilter) -> List[Dict]:
        """Lista artículos con filtros"""
        try:
            query = self._build_filter_query(filters)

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

            # Validación: si la lista está vacía
            if not articles:
                print("ℹ️ No se encontraron artículos con los filtros aplicados.")
                return []

            formatted_articles = []
            for a in articles:
                if a:
                    try:
                        formatted_articles.append(self._format_article_summary(a))
                    except Exception as e:
                        print(f"⚠️ Error formateando artículo: {e}")
                        continue
            return formatted_articles

        except Exception as e:
            print("❌ Error en list_articles:", str(e))
            traceback.print_exc()
            raise e

    async def count_articles(self, filters: ArticleFilter) -> int:
        """Cuenta artículos que cumplen filtros"""
        query = self._build_filter_query(filters)
        return await self.articles.count_documents(query)

    async def get_article(self, article_id: str) -> Optional[Dict]:
        """Obtiene artículo completo por ID"""

        article = None

        # Intentar ObjectId primero
        if ObjectId.is_valid(article_id):
            article = await self.articles.find_one({"_id": ObjectId(article_id)})

        # Si no se encontró con ObjectId o no es ObjectId válido, buscar por otros identificadores
        if not article:
            article = await self.articles.find_one({
                "$or": [
                    {"identifiers.pmcid": article_id},
                    {"identifiers.pmid": article_id},
                    {"identifiers.doi": article_id},
                    {"identifiers.internal_id": article_id}
                ]
            })

        # Serializar el documento para convertir ObjectId a string
        if article:
            article = serialize_mongo_document(article)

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
        or_conditions = []

        # --- Organismos ---
        if filters.organisms:
            # Asegurar que sea una lista
            organisms_list = filters.organisms if isinstance(filters.organisms, list) else [filters.organisms]
            # Filtrar valores vacíos
            organisms_list = [org for org in organisms_list if org]
            
            if organisms_list:
                # Usar $or con regex para coincidencias parciales
                or_conditions.append({
                    "$or": [
                        {"biological_entities.organisms.scientific_name": {"$regex": org, "$options": "i"}}
                        for org in organisms_list
                    ]
                })

        # --- Condiciones experimentales ---
        if filters.conditions:
            # Asegurar que sea una lista
            conditions_list = filters.conditions if isinstance(filters.conditions, list) else [filters.conditions]
            # Filtrar valores vacíos
            conditions_list = [cond for cond in conditions_list if cond]
            
            if conditions_list:
                # Usar $or con regex para coincidencias parciales
                or_conditions.append({
                    "$or": [
                        {"experimental_details.conditions.name": {"$regex": cond, "$options": "i"}}
                        for cond in conditions_list
                    ]
                })

        # --- Rango de años ---
        if filters.year_start or filters.year_end:
            date_query = {}
            try:
                if filters.year_start:
                    date_query["$gte"] = f"{filters.year_start}-01-01"
                if filters.year_end:
                    date_query["$lte"] = f"{filters.year_end}-12-31"
                query["publication_info.dates.epub"] = date_query
            except ValueError:
                # En caso de valores de año inválidos
                pass

        # --- Journals (revistas científicas) ---
        if filters.journals:
            # Asegurar que sea una lista
            journals_list = filters.journals if isinstance(filters.journals, list) else [filters.journals]
            # Filtrar valores vacíos
            journals_list = [j for j in journals_list if j]
            
            if journals_list:
                # Usar $or con regex para coincidencias parciales
                or_conditions.append({
                    "$or": [
                        {"publication_info.journal.name": {"$regex": j, "$options": "i"}}
                        for j in journals_list
                    ]
                })

        # --- Misión espacial ---
        if filters.mission:
            # Busca coincidencias parciales (por ejemplo, "Bion" encuentra "Bion-M 1")
            query["space_context.mission.name"] = {"$regex": filters.mission, "$options": "i"}

        # Combinar todas las condiciones OR con AND
        if or_conditions:
            # Si hay múltiples grupos de condiciones OR, combinarlos con AND
            for or_condition in or_conditions:
                if "$or" in or_condition:
                    # Si solo hay una condición en el $or, simplificarla
                    if len(or_condition["$or"]) == 1:
                        # Extraer la única condición
                        single_condition = or_condition["$or"][0]
                        for key, value in single_condition.items():
                            query[key] = value
                    else:
                        # Añadir al query usando $and si ya hay otras condiciones
                        if "$and" not in query and len(query) > 0:
                            existing_conditions = [{k: v} for k, v in query.items()]
                            query = {"$and": existing_conditions + [or_condition]}
                        elif "$and" in query:
                            query["$and"].append(or_condition)
                        else:
                            query.update(or_condition)

        return query

    def _format_article_summary(self, article: Dict) -> Dict:
        """Formatea un resumen del artículo para la respuesta del endpoint."""
        pub_info = article.get("publication_info") or {}
        identifiers = article.get("identifiers") or {}
        content = article.get("content") or {}
        keywords = article.get("keywords") or {}
        bio_entities = article.get("biological_entities") or {}
        metadata = article.get("metadata") or {}

        # Extraer campos con seguridad
        published_date = (
                (pub_info.get("dates") or {}).get("published") or ""
        )
        year = published_date[:4] if isinstance(published_date, str) else ""

        abstract_text = (
                (content.get("abstract") or {}).get("full_text") or ""
        )
        abstract_short = abstract_text[:300] + "..." if len(abstract_text) > 300 else abstract_text

        authors = [
            a.get("full_name", "") for a in (article.get("authors") or [])[:3]
            if isinstance(a, dict)
        ]

        organisms = [
            o.get("scientific_name", "")
            for o in (bio_entities.get("organisms") or [])
            if isinstance(o, dict)
        ]

        keywords_list = (keywords.get("all_keywords_normalized") or [])[:5]

        return {
            "id": str(article.get("_id")),
            "pmcid": identifiers.get("pmcid", ""),
            "title": pub_info.get("title", ""),
            "authors": authors,
            "year": year,
            "journal": (pub_info.get("journal") or {}).get("name", ""),
            "abstract": abstract_short,
            "keywords": keywords_list,
            "organisms": organisms,
            "quality_score": metadata.get("quality_score", 0),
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
