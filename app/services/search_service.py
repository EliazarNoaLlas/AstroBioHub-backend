"""
Servicio de búsqueda - Implementa la lógica de búsqueda
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional
from datetime import datetime
import re
from app.services.gemini_service import GeminiService
import os

from pymongo import TEXT

from app.config import settings
from app.models.schemas import SearchMode, SavedSearch

from sentence_transformers import SentenceTransformer
from sklearn.decomposition import PCA
import numpy as np
from typing import List, Dict, Optional
from rank_bm25 import BM25Okapi
import nltk
import re

# Modelo SentenceTransformer global (cargar una sola vez)
# sbert_model = SentenceTransformer("all-MiniLM-L6-v2")  # embedding 384 dimensiones por defecto
sbert_model = SentenceTransformer('pritamdeka/S-PubMedBERT-MS-MARCO')
pca_model = PCA(n_components=128)  # PCA para reducir/expandir a 128 dimensiones

# Descargar automáticamente los recursos de NLTK si no están disponibles
def _ensure_nltk_resources():
    """Asegura que los recursos de NLTK estén disponibles"""
    try:
        import nltk
        from nltk.corpus import wordnet as wn
        
        # Verificar si wordnet está disponible
        try:
            nltk.data.find('corpora/wordnet')
        except LookupError:
            print("📥 Descargando recursos de NLTK (WordNet)...")
            nltk.download('wordnet', quiet=True)
            nltk.download('omw-1.4', quiet=True)
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            print("✅ Recursos de NLTK descargados correctamente")
        
        return wn
    except Exception as e:
        print(f"⚠️ Error configurando NLTK: {e}")
        return None

# Inicializar recursos de NLTK
try:
    wn = _ensure_nltk_resources()
except Exception as e:
    print(f"❌ Error inicializando NLTK: {e}")
    wn = None

class SearchService:
    """Servicio para búsqueda de artículos"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]
        self.searches = db[settings.SEARCHES_COLLECTION]
        self.gemini_service = GeminiService()

    async def search(
            self,
            query: str,
            mode: SearchMode,
            filters: Optional[Dict[str, Any]] = None,
            limit: int = 10
    ) -> List[Dict]:
        """
        Búsqueda principal
        """
        if mode == SearchMode.KEYWORD:
            return await self._keyword_search(query, filters, limit)
        elif mode == SearchMode.SEMANTIC:
            return await self._semantic_search(query, filters, limit)
        elif mode == SearchMode.HYBRID:
            return await self._hybrid_search(query, filters, limit)
        else:
            # Discover y Academic usan semantic por defecto
            return await self._semantic_search(query, filters, limit)

    async def _keyword_search(
            self,
            query: str,
            filters: Optional[Dict[str, Any]],
            limit: int
    ) -> List[Dict[str, Any]]:
        """Búsqueda por palabras clave usando MongoDB text search"""

        # ⚡ Crear índice de texto si no existe (solo una vez)
        await self.articles.create_index([
            ("publication_info.title", TEXT),
            ("content.abstract.full_text", TEXT),
            ("keywords.all_keywords_normalized", TEXT)
        ], name="text_search_index")

        # Construir query de MongoDB
        search_query = {"$text": {"$search": query}}

        # Aplicar filtros adicionales si existen
        if filters:
            filter_query = self._build_filters(filters)
            if filter_query:
                search_query.update(filter_query)

        # Proyección: incluir score de relevancia y campos necesarios
        projection = {
            "score": {"$meta": "textScore"},
            "pmcid": 1,
            "publication_info.title": 1,
            "content.abstract.full_text": 1,
            "authors": 1,
            "publication_info.dates.published": 1,
            "keywords.all_keywords_normalized": 1,
            "biological_entities.organisms": 1,
            "identifiers": 1
        }

        # Cursor con ordenamiento por relevancia
        cursor = self.articles.find(
            search_query,
            projection
        ).sort([("score", {"$meta": "textScore"})]).limit(limit)

        # Obtener resultados como lista
        results = await cursor.to_list(length=limit)

        # Formatear resultados antes de devolver
        return [self._format_search_result(r) for r in results]

    import numpy as np

    async def _semantic_search(self, query: str, filters: Optional[Dict], limit: int) -> List[Dict]:
        """
        Búsqueda semántica alternativa usando expansión de consulta + ranking BM25.
        No requiere embeddings ni PCA.
        """
        try:
            print(f"🔍 Iniciando búsqueda semántica BM25 para: {query}")
            
            # 1️⃣ Expandir consulta con sinónimos (expansión semántica)
            expanded_query = self._expand_query_with_synonyms(query)
            print(f"📝 Consulta expandida: {expanded_query}")

            # 2️⃣ Cargar documentos relevantes (solo título y abstract)
            mongo_filter = self._build_filters(filters) if filters else {}
            projection = {
                "publication_info.title": 1,
                "content.abstract.full_text": 1,
                "authors": 1,
                "publication_info.dates.published": 1,
                "keywords.all_keywords_normalized": 1,
                "biological_entities.organisms": 1,
                "identifiers": 1
            }

            cursor = self.articles.find(mongo_filter, projection)
            docs = await cursor.to_list(length=None)
            
            print(f"📚 Documentos encontrados: {len(docs)}")

            # 3️⃣ Preparar corpus para BM25
            corpus = []
            for d in docs:
                text = f"{d.get('publication_info', {}).get('title', '')} {d.get('content', {}).get('abstract', {}).get('full_text', '')}"
                tokens = self._tokenize(text)
                corpus.append(tokens)

            if not corpus:
                print("⚠️ No hay corpus para BM25")
                return []

            print(f"🧠 Corpus preparado con {len(corpus)} documentos")
            bm25 = BM25Okapi(corpus)

            # 4️⃣ Tokenizar la consulta expandida
            query_tokens = self._tokenize(expanded_query)
            print(f"🔤 Tokens de consulta: {query_tokens}")

            # 5️⃣ Calcular puntajes BM25
            scores = bm25.get_scores(query_tokens)
            print(f"📊 Puntajes BM25 calculados: {len(scores)}")

            # 6️⃣ Asociar puntajes a documentos
            for i, doc in enumerate(docs):
                doc["score"] = float(scores[i])

            # 7️⃣ Ordenar resultados
            docs.sort(key=lambda x: x["score"], reverse=True)
            top_results = docs[:limit]
            
            print(f"✅ Top {len(top_results)} resultados encontrados")

            return [self._format_search_result(r) for r in top_results]

        except Exception as e:
            print(f"❌ Error en búsqueda semántica BM25: {e}")
            import traceback
            traceback.print_exc()
            return []

    def _expand_query_with_synonyms(self, query: str) -> str:
        """Expande la consulta usando sinónimos de WordNet."""
        try:
            # Verificar si WordNet está disponible
            if wn is None:
                print("⚠️ WordNet no disponible, usando consulta original")
                return query
                
            words = self._tokenize(query)
            expanded = set(words)

            for w in words:
                try:
                    # Buscar sinónimos en WordNet
                    for syn in wn.synsets(w):
                        for lemma in syn.lemmas():
                            synonym = lemma.name().replace("_", " ")
                            expanded.add(synonym)
                            
                            # También agregar antónimos para contexto
                            for antonym in lemma.antonyms():
                                antonym_name = antonym.name().replace("_", " ")
                                expanded.add(antonym_name)
                except Exception as e:
                    print(f"⚠️ Error procesando palabra '{w}': {e}")
                    continue

            expanded_query = " ".join(expanded)
            print(f"🔄 Consulta original: {query}")
            print(f"🔄 Consulta expandida: {expanded_query}")
            return expanded_query
            
        except Exception as e:
            print(f"⚠️ Error expandiendo consulta: {e}")
            return query  # Fallback a consulta original

    def _tokenize(self, text: str) -> List[str]:
        """Tokenización simple con limpieza básica"""
        try:
            # Limpiar y tokenizar
            tokens = re.findall(r"\b\w+\b", text.lower())
            # Filtrar tokens muy cortos y comunes
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
            filtered_tokens = [t for t in tokens if len(t) > 2 and t not in stop_words]
            return filtered_tokens
        except Exception as e:
            print(f"⚠️ Error tokenizando: {e}")
            return text.split()  # Fallback simple

    async def _generate_embedding(self, text: str) -> np.ndarray:
        """
        Genera embedding de la consulta usando SBERT + PCA opcional.
        Devuelve un numpy array.
        """
        try:
            # Generar embedding SBERT
            original_embedding = sbert_model.encode(text, convert_to_numpy=True)
            
            # Asegurar que sea un array de NumPy
            if not isinstance(original_embedding, np.ndarray):
                original_embedding = np.array(original_embedding, dtype=np.float32)
            else:
                original_embedding = original_embedding.astype(np.float32)
            
            # Asegurar que sea 1D para el PCA
            if original_embedding.ndim == 2 and original_embedding.shape[0] == 1:
                original_embedding = original_embedding.flatten()
            elif original_embedding.ndim != 1:
                raise ValueError(f"Embedding tiene dimensiones inesperadas: {original_embedding.shape}")

            print("Original embedding shape:", original_embedding.shape)
            print("Original embedding (primeros 10 valores):", original_embedding[:10])

            # Aplicar PCA si está entrenado
            if hasattr(pca_model, 'components_') and pca_model.components_ is not None:
                # Reshape para PCA (necesita ser 2D con 1 fila)
                embedding_reshaped = original_embedding.reshape(1, -1)
                embedding_128 = pca_model.transform(embedding_reshaped)[0]
                embedding_128 = np.array(embedding_128, dtype=np.float32)
                print("Embedding con PCA shape:", embedding_128.shape)
                print("Embedding con PCA (primeros 10 valores):", embedding_128[:10])
            else:
                embedding_128 = original_embedding
                print("PCA no entrenado, usando embedding original")

            return embedding_128
            
        except Exception as e:
            print(f"Error generando embedding: {e}")
            # Fallback: generar un embedding de ceros con dimensiones estándar
            return np.zeros(128, dtype=np.float32)

    async def _hybrid_search(
        self,
        query: str,
        filters: Optional[Dict],
        limit: int
    ) -> List[Dict]:
        """
        Búsqueda híbrida: combina resultados keyword + semántica.

        Nota de optimización:
        - Se podría ejecutar keyword y semantic en paralelo usando asyncio.gather para reducir latencia.
        """
        # Ejecutar keyword y semantic concurrentemente
        import asyncio
        keyword_task = asyncio.create_task(self._keyword_search(query, filters, limit))
        semantic_task = asyncio.create_task(self._semantic_search(query, filters, limit))
        keyword_results, semantic_results = await asyncio.gather(keyword_task, semantic_task)

        # Combinar y rankear usando RRF
        combined = self._reciprocal_rank_fusion(
            keyword_results,
            semantic_results,
            k=60
        )

        return combined[:limit]

    def _reciprocal_rank_fusion(
            self,
            list1: List[Dict],
            list2: List[Dict],
            k: int = 60
    ) -> List[Dict]:
        """
        Algoritmo RRF para combinar rankings
        RRF score = sum(1 / (k + rank))
        """
        scores = {}

        # Procesar primera lista
        for rank, item in enumerate(list1, 1):
            doc_id = str(item.get("_id"))
            scores[doc_id] = scores.get(doc_id, 0) + (1 / (k + rank))

        # Procesar segunda lista
        for rank, item in enumerate(list2, 1):
            doc_id = str(item.get("_id"))
            scores[doc_id] = scores.get(doc_id, 0) + (1 / (k + rank))

        # Crear diccionario de documentos
        docs = {}
        for item in list1 + list2:
            doc_id = str(item.get("_id"))
            if doc_id not in docs:
                docs[doc_id] = item

        # Ordenar por score
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        return [docs[doc_id] for doc_id in sorted_ids]

    def _build_filters(self, filters: Dict) -> Dict:
        """Construye query de MongoDB desde filtros"""
        query = {}

        if "organisms" in filters:
            query["biological_entities.organisms.scientific_name"] = {
                "$in": filters["organisms"]
            }

        if "conditions" in filters:
            query["experimental_details.conditions.name"] = {
                "$in": filters["conditions"]
            }

        if "year_start" in filters or "year_end" in filters:
            date_query = {}
            if "year_start" in filters:
                date_query["$gte"] = f"{filters['year_start']}-01-01"
            if "year_end" in filters:
                date_query["$lte"] = f"{filters['year_end']}-12-31"
            query["publication_info.dates.published"] = date_query

        if "journals" in filters:
            query["publication_info.journal.name"] = {"$in": filters["journals"]}

        if "mission" in filters:
            query["space_context.mission.name"] = filters["mission"]

        return query

    def _format_search_result(self, doc: Dict) -> Dict:
        """Formatea resultado de búsqueda"""
        return {
            "id": str(doc.get("_id")),
            "pmcid": doc.get("identifiers", {}).get("pmcid"),
            "title": doc.get("publication_info", {}).get("title", ""),
            "abstract": doc.get("content", {}).get("abstract", {}).get("full_text", "")[:500],
            "authors": [
                a.get("full_name", "")
                for a in doc.get("authors", [])[:3]
            ],
            "year": doc.get("publication_info", {}).get("dates", {}).get("published", "")[:4],
            "keywords": doc.get("keywords", {}).get("all_keywords_normalized", [])[:5],
            "organisms": [
                o.get("scientific_name", "")
                for o in doc.get("biological_entities", {}).get("organisms", [])
            ],
            "score": doc.get("score", 0)
        }

    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Genera embedding de la consulta usando SentenceTransformers y PCA entrenado.

        Flujo:
        1. Obtener embedding original del modelo SBERT.
        2. Transformar a 128 dimensiones usando PCA ya entrenado.
        3. Si PCA no está entrenado, devolver embedding original.
        """
        # 1. Generar embedding SBERT
        original_embedding = sbert_model.encode(text, convert_to_numpy=True)
        print("Original embedding shape:", original_embedding.shape)
        print("Original embedding (primeros 10 valores):", original_embedding[:10])

        # 2. Transformar embedding usando PCA entrenado
        if hasattr(pca_model, 'components_') and pca_model.components_ is not None:
            embedding_128 = pca_model.transform(original_embedding.reshape(1, -1))[0]
            print("Embedding con PCA shape:", embedding_128.shape)
            print("Embedding con PCA (primeros 10 valores):", embedding_128[:10])
        else:
            print("PCA no entrenado, usando embedding original")
            embedding_128 = original_embedding  # Evitar error si PCA no está entrenado

        return embedding_128.tolist()

    async def autocomplete(self, query: str, limit: int) -> List[Dict]:
        """Autocompletado de búsqueda"""

        suggestions = []

        # Buscar en títulos
        title_regex = {"$regex": f".*{re.escape(query)}.*", "$options": "i"}
        titles = await self.articles.find(
            {"publication_info.title": title_regex},
            {"publication_info.title": 1}
        ).limit(limit // 2).to_list(length=limit // 2)

        for t in titles:
            suggestions.append({
                "type": "title",
                "text": t.get("publication_info", {}).get("title", "")
            })

        # Buscar en keywords
        keywords = await self.articles.distinct(
            "keywords.all_keywords_normalized",
            {"keywords.all_keywords_normalized": title_regex}
        )

        for kw in keywords[:limit // 2]:
            suggestions.append({
                "type": "keyword",
                "text": kw
            })

        return suggestions[:limit]

    async def get_search_history(self, user_id: str, limit: int) -> List[Dict]:
        """Obtiene historial de búsquedas"""
        cursor = self.searches.find(
            {"user_id": user_id, "type": "history"},
            sort=[("timestamp", -1)],
            limit=limit
        )

        history = await cursor.to_list(length=limit)
        return history

    async def get_saved_searches(self, user_id: str) -> List[Dict]:
        """Obtiene búsquedas guardadas"""
        cursor = self.searches.find(
            {"user_id": user_id, "type": "saved"},
            sort=[("created_at", -1)]
        )

        saved = await cursor.to_list(length=None)
        return saved

    async def save_search(self, saved_search: SavedSearch) -> str:
        """Guarda una búsqueda favorita"""
        doc = {
            "user_id": saved_search.user_id,
            "query": saved_search.query,
            "mode": saved_search.mode,
            "filters": saved_search.filters,
            "name": saved_search.name,
            "type": "saved",
            "created_at": datetime.utcnow()
        }

        result = await self.searches.insert_one(doc)
        return str(result.inserted_id)

    async def delete_saved_search(self, search_id: str, user_id: str) -> bool:
        """Elimina una búsqueda guardada"""
        from bson import ObjectId

        result = await self.searches.delete_one({
            "_id": ObjectId(search_id),
            "user_id": user_id,
            "type": "saved"
        })

        return result.deleted_count > 0

    async def log_search(self, user_id: str, query: str, mode: str, results_count: int):
        """Registra búsqueda en el historial"""
        doc = {
            "user_id": user_id,
            "query": query,
            "mode": mode,
            "results_count": results_count,
            "type": "history",
            "timestamp": datetime.utcnow()
        }

        await self.searches.insert_one(doc)