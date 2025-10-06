import os
import re
import logging
from typing import Dict, List, Optional
from pymongo import MongoClient
from unidecode import unidecode
import google.generativeai as genai

logger = logging.getLogger(__name__)


class KeywordEnhancer:
    """
    Clase para combinar, generar y actualizar palabras clave normalizadas en MongoDB
    usando modelos Gemini (Google Generative AI).
    """

    def __init__(self, mongo_uri: Optional[str] = None,
                 database: str = "space_biology",
                 collection: str = "articles"):
        self.mongo_uri = mongo_uri or os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.database_name = database
        self.collection_name = collection

        # Cliente MongoDB
        self.client_mongo = None
        self.db = None
        self.collection = None

        # Cliente Gemini
        api_key = os.getenv("GEMINI_API_KEY")
        genai.configure(api_key="")

        if not api_key:
            logger.warning("⚠️ No se detectó GEMINI_API_KEY, el LLM no estará disponible.")
            self.client_llm = None
        else:
            genai.configure(api_key=api_key)
            # modelo más reciente disponible
            self.client_llm = genai.GenerativeModel("gemini-2.5-flash")

    # -----------------------------------------------------
    # 🔗 Conexión y Cierre
    # -----------------------------------------------------
    def connect(self):
        try:
            self.client_mongo = MongoClient(self.mongo_uri)
            self.db = self.client_mongo[self.database_name]
            self.collection = self.db[self.collection_name]
            logger.info(f"✅ Conectado a MongoDB: {self.database_name}.{self.collection_name}")
        except Exception as e:
            logger.error(f"❌ Error conectando a MongoDB: {e}")
            raise

    def close(self):
        if self.client_mongo:
            self.client_mongo.close()
            logger.info("🔒 Conexión MongoDB cerrada.")

    # -----------------------------------------------------
    # 🧹 Normalización
    # -----------------------------------------------------
    @staticmethod
    def normalize_keyword(keyword: str) -> str:
        """Normaliza una palabra clave: minúsculas, sin acentos, ni símbolos raros."""
        keyword = unidecode(keyword.strip().lower())
        keyword = re.sub(r'[^a-z0-9\s\-]', '', keyword)
        keyword = re.sub(r'\s+', ' ', keyword)
        return keyword

    # -----------------------------------------------------
    # 🧩 Combinación de Keywords
    # -----------------------------------------------------
    def build_all_keywords(self, article: dict) -> List[str]:
        combined_keywords = set()

        kw_section = article.get("keywords", {})
        combined_keywords.update(kw_section.get("author_keywords", []) or [])

        llm_kw = kw_section.get("llm_generated_keywords", [])
        for k in llm_kw:
            if isinstance(k, dict) and "term" in k:
                combined_keywords.add(k["term"])

        mesh_kw = kw_section.get("mesh_terms", [])
        for m in mesh_kw:
            if isinstance(m, dict) and "descriptor" in m:
                combined_keywords.add(m["descriptor"])

        normalized_keywords = sorted({
            self.normalize_keyword(k) for k in combined_keywords if isinstance(k, str)
        })

        return normalized_keywords

    # -----------------------------------------------------
    # 🧠 Generación extendida de Keywords con Gemini
    # -----------------------------------------------------
    def generate_keywords_with_llm(self, title: str, abstract: str,
                                   introduction: str = "", methods: dict = None,
                                   sections: Dict[str, Dict] = None, n: int = 10) -> List[str]:
        """
        Usa Gemini para generar palabras clave relevantes considerando:
        - título
        - resumen (abstract)
        - introducción
        - materiales y métodos
        - (opcional) secciones completas del paper
        """

        if not self.client_llm:
            logger.warning("❌ No hay cliente LLM configurado. Saltando generación.")
            return []

        # preparar texto de métodos
        methods_text = ""
        if methods:
            if "paragraphs" in methods:
                methods_text += "\n".join(methods["paragraphs"][:3])
            if "subsections" in methods:
                for sub in methods.get("subsections", [])[:2]:
                    methods_text += f"\n{sub.get('subtitle', '')}: " + " ".join(sub.get("paragraphs", [])[:1])

        # concatenar secciones si existen
        full_sections_text = ""
        if sections:
            for sec_name, sec_data in sections.items():
                text = sec_data.get("content", "")
                for sub in sec_data.get("subsections", []):
                    text += "\n" + " ".join(sub.get("paragraphs", []))
                full_sections_text += f"\n### {sec_name}\n{text}"

        # limitar longitud total
        combined_text = f"{abstract}\n{introduction}\n{methods_text}\n{full_sections_text}"
        combined_text = combined_text[:10000]

        prompt = f"""
Eres un experto en biología espacial.
Analiza el siguiente artículo científico y genera {n} palabras clave relevantes, específicas y concisas.
Las keywords deben representar los conceptos biológicos principales, organismos, procesos fisiológicos o condiciones espaciales.
No devuelvas frases largas, solo términos separados por comas.

Título:
{title}

Resumen:
{abstract}

Introducción:
{introduction}

Materiales y Métodos:
{methods_text}

Contenido adicional:
{full_sections_text}
"""

        try:
            response = self.client_llm.generate_content(prompt)
            text_out = response.text.strip()
            keywords = re.split(r"[,;\n]", text_out)
            clean = [self.normalize_keyword(kw) for kw in keywords if len(kw.strip()) > 1]
            return sorted(set(clean))
        except Exception as e:
            logger.error(f"⚠️ Error generando keywords con Gemini: {e}")
            return []

    # -----------------------------------------------------
    # ⚙️ Proceso Principal
    # -----------------------------------------------------
    def enhance_all_articles(self):
        total = self.collection.count_documents({})
        logger.info(f"🧩 Procesando {total} artículos...")

        updated_count = 0
        generated_count = 0

        for article in self.collection.find({}):
            pmcid = article.get("identifiers", {}).get("pmcid", "SIN_PMCID")

            # 1️⃣ Combinar keywords existentes
            all_keywords = self.build_all_keywords(article)

            # 2️⃣ Si hay pocas keywords, generar con Gemini
            if len(all_keywords) < 5:
                pub = article.get("publication_info", {})
                content = article.get("content", {})

                title = pub.get("title", "")
                abstract = pub.get("abstract", "")
                sections = content.get("sections", {})
                introduction = content.get("introduction", "")
                methods = content.get("materials_and_methods", {})

                llm_keywords = self.generate_keywords_with_llm(
                    title, abstract, introduction, methods, sections, n=10
                )

                if llm_keywords:
                    all_keywords.extend(llm_keywords)
                    generated_count += 1

            # 3️⃣ Normalizar y eliminar duplicados
            all_keywords = sorted(set([self.normalize_keyword(k) for k in all_keywords]))

            # 4️⃣ Actualizar documento
            result = self.collection.update_one(
                {"_id": article["_id"]},
                {"$set": {"keywords.all_keywords_normalized": all_keywords}}
            )

            if result.modified_count > 0:
                updated_count += 1
                logger.info(f"✅ {pmcid}: {len(all_keywords)} keywords actualizadas")

        logger.info("\n=== RESUMEN FINAL ===")
        logger.info(f"🔹 Artículos actualizados: {updated_count}")
        logger.info(f"🤖 Keywords generadas con Gemini: {generated_count}")
        logger.info(f"📊 Total procesados: {total}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

    enhancer = KeywordEnhancer()
    enhancer.connect()
    enhancer.enhance_all_articles()
    enhancer.close()
