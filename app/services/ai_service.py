"""
Servicios de Analytics, Filters y AI
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
from bson import ObjectId
import asyncio
import time

from app.config import settings
from app.services.gemini_service import GeminiService


class AIService:
    """Servicio de IA y procesamiento"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]
        self.searches = db[settings.SEARCHES_COLLECTION]
        self.gemini_service = GeminiService()
        self.last_request_time = 0
        self.request_delay = 1.0  # 1 segundo entre requests

    async def _make_gemini_request_with_rate_limit(self, **kwargs) -> Dict:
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
            if 'embeddings' in kwargs:
                # Gemini no tiene embeddings directos, usar servicio
                return await self.gemini_service.generate_embedding(kwargs['input'])
            else:
                # Para chat completions, usar el servicio de Gemini
                return await self.gemini_service.generate_text(kwargs.get('messages', [{}])[0].get('content', ''))
            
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

    async def generate_embedding(self, text: str) -> List[float]:
        """Genera embedding de un texto usando Gemini"""

        return await self.gemini_service.generate_embedding(text)

    async def summarize_text(self, text: str, max_length: int) -> str:
        """Resume un texto"""

        prompt = f"""
Summarize the following text in approximately {max_length} characters:

{text}

Provide a clear, concise summary.
"""

        response = await self._make_openai_request_with_rate_limit(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_length // 4  # Aproximación
        )

        return response.choices[0].message.content

    async def compare_articles(
        self,
        article_id_1: str,
        article_id_2: str
    ) -> Optional[Dict]:
        """Compara dos artículos"""

        # Obtener artículos
        article1 = await self._get_article(article_id_1)
        article2 = await self._get_article(article_id_2)

        if not article1 or not article2:
            return None

        # Extraer información relevante
        info1 = self._extract_article_info(article1)
        info2 = self._extract_article_info(article2)

        # Generar comparación con LLM
        prompt = f"""
Compare these two scientific papers:

Paper 1:
Title: {info1['title']}
Abstract: {info1['abstract'][:500]}
Organisms: {', '.join(info1['organisms'])}
Keywords: {', '.join(info1['keywords'])}

Paper 2:
Title: {info2['title']}
Abstract: {info2['abstract'][:500]}
Organisms: {', '.join(info2['organisms'])}
Keywords: {', '.join(info2['keywords'])}

Provide a JSON response with:
{{
    "semantic_similarity": 0.85,
    "common_themes": ["theme1", "theme2"],
    "common_organisms": ["organism1"],
    "methodological_similarities": ["similarity1"],
    "key_differences": ["difference1", "difference2"],
    "complementary_aspects": ["aspect1"]
}}
"""

        response = await self.openai_client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        comparison = json.loads(response.choices[0].message.content)

        return {
            "article_1": {
                "id": article_id_1,
                "title": info1['title']
            },
            "article_2": {
                "id": article_id_2,
                "title": info2['title']
            },
            "comparison": comparison
        }

    async def get_recommendations(self, user_id: str, limit: int) -> List[Dict]:
        """Recomendaciones personalizadas"""

        # Obtener historial del usuario
        history = await self.searches.find(
            {"user_id": user_id, "type": "history"},
            sort=[("timestamp", -1)],
            limit=10
        ).to_list(length=10)

        if not history:
            # Si no hay historial, devolver artículos populares
            return await self._get_popular_articles(limit)

        # Extraer keywords del historial
        queries = [h.get("query", "") for h in history]
        combined_query = " ".join(queries)

        # Generar embedding del perfil del usuario
        profile_embedding = await self.generate_embedding(combined_query)

        # Buscar artículos similares usando vector search
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index",
                    "path": "embeddings.abstract",
                    "queryVector": profile_embedding,
                    "numCandidates": limit * 5,
                    "limit": limit
                }
            },
            {
                "$project": {
                    "publication_info.title": 1,
                    "authors": 1,
                    "publication_info.dates.published": 1,
                    "content.abstract.full_text": 1,
                    "keywords.all_keywords_normalized": 1,
                    "score": {"$meta": "vectorSearchScore"}
                }
            }
        ]

        cursor = self.articles.aggregate(pipeline)
        recommendations = await cursor.to_list(length=limit)

        return [self._format_recommendation(r) for r in recommendations]

    async def extract_entities(self, text: str) -> Dict:
        """Extrae entidades biológicas"""

        prompt = f"""
Extract biological entities from this text:

{text[:2000]}

Provide a JSON response with:
{{
    "organisms": ["scientific names"],
    "genes": ["gene symbols"],
    "proteins": ["protein names"],
    "conditions": ["experimental conditions"],
    "experiments": ["experimental methods"]
}}
"""

        response = await self.openai_client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        return json.loads(response.choices[0].message.content)

    async def _get_article(self, article_id: str) -> Optional[Dict]:
        """Obtiene artículo por ID"""

        if ObjectId.is_valid(article_id):
            return await self.articles.find_one({"_id": ObjectId(article_id)})

        return await self.articles.find_one({
            "$or": [
                {"identifiers.pmcid": article_id},
                {"identifiers.pmid": article_id},
                {"identifiers.doi": article_id}
            ]
        })

    def _extract_article_info(self, article: Dict) -> Dict:
        """Extrae información relevante de un artículo"""

        return {
            "title": article.get("publication_info", {}).get("title", ""),
            "abstract": article.get("content", {}).get("abstract", {}).get("full_text", ""),
            "organisms": [
                o.get("scientific_name", "")
                for o in article.get("biological_entities", {}).get("organisms", [])
            ],
            "keywords": article.get("keywords", {}).get("all_keywords_normalized", [])[:5]
        }

    async def _get_popular_articles(self, limit: int) -> List[Dict]:
        """Obtiene artículos populares"""

        cursor = self.articles.find(
            {},
            sort=[("metadata.quality_score", -1)],
            limit=limit
        )

        articles = await cursor.to_list(length=limit)
        return [self._format_recommendation(a) for a in articles]

    def _format_recommendation(self, article: Dict) -> Dict:
        """Formatea recomendación"""

        return {
            "id": str(article.get("_id")),
            "title": article.get("publication_info", {}).get("title", ""),
            "authors": [a.get("full_name", "") for a in article.get("authors", [])[:3]],
            "year": article.get("publication_info", {}).get("dates", {}).get("published", "")[:4],
            "abstract": article.get("content", {}).get("abstract", {}).get("full_text", "")[:300],
            "relevance_score": article.get("score", 0)
        }