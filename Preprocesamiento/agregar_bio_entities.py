import os
import re
import logging
import json
import time
from typing import Dict, List, Optional, Union
from pymongo import MongoClient
from unidecode import unidecode
import google.generativeai as genai

logger = logging.getLogger(__name__)


class BiologicalEntitiesEnhancer:
    """
    Clase para extraer, generar y actualizar entidades biológicas en MongoDB
    usando modelos Gemini (Google Generative AI).
    
    Extrae organismos, genes y proteínas de artículos científicos de biología espacial.
    """

    def __init__(self, mongo_uri: Optional[str] = None,
                 database: str = "space_biology",
                 collection: str = "articles",
                 gemini_model: str = "gemini-2.5-flash",
                 request_delay: float = 1.0):
        self.mongo_uri = mongo_uri or os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.database_name = database
        self.collection_name = collection
        self.gemini_model = gemini_model
        self.request_delay = request_delay  # Pausa entre requests en segundos

        # Cliente MongoDB
        self.client_mongo = None
        self.db = None
        self.collection = None

        # Cliente Gemini
        # Gemini: intenta usar la del entorno, si no, usa la fija
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            api_key = ""
            logger.warning("⚠️ Usando API Key hardcodeada para Gemini (modo de emergencia).")

        try:
            genai.configure(api_key=api_key)
            self.client_llm = genai.GenerativeModel(self.gemini_model)
            logger.info(f"✅ Cliente Gemini inicializado con modelo: {self.gemini_model}")
        except Exception as e:
            self.client_llm = None
            logger.error(f"❌ Error inicializando cliente Gemini: {e}")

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
    # 🧹 Normalización y Validación
    # -----------------------------------------------------
    @staticmethod
    def normalize_text(text: str) -> str:
        """Normaliza texto: minúsculas, sin acentos, limpia espacios."""
        text = unidecode(text.strip().lower())
        text = re.sub(r'\s+', ' ', text)
        return text

    @staticmethod
    def validate_organism_data(organism: dict) -> dict:
        """Valida y limpia datos de organismos."""
        required_fields = ["scientific_name", "common_name"]
        
        # Verificar campos requeridos
        for field in required_fields:
            if field not in organism or not organism[field]:
                logger.warning(f"Organismo sin {field} requerido: {organism}")
                return None
        
        # Normalizar nombres científicos
        organism["scientific_name"] = organism["scientific_name"].strip()
        organism["common_name"] = organism["common_name"].strip()
        
        # Validar formato de nombre científico (Genus species)
        sci_name = organism["scientific_name"]
        if not re.match(r'^[A-Z][a-z]+ [a-z]+', sci_name):
            logger.warning(f"Formato de nombre científico inválido: {sci_name}")
        
        return organism

    @staticmethod
    def validate_gene_data(gene: dict) -> dict:
        """Valida y limpia datos de genes."""
        required_fields = ["symbol", "name"]
        
        for field in required_fields:
            if field not in gene or not gene[field]:
                logger.warning(f"Gen sin {field} requerido: {gene}")
                return None
        
        # Normalizar símbolo de gen (mayúsculas)
        gene["symbol"] = gene["symbol"].strip().upper()
        gene["name"] = gene["name"].strip()
        
        return gene

    @staticmethod
    def validate_protein_data(protein: dict) -> dict:
        """Valida y limpia datos de proteínas."""
        required_fields = ["name"]
        
        if "name" not in protein or not protein["name"]:
            logger.warning(f"Proteína sin nombre requerido: {protein}")
            return None
        
        protein["name"] = protein["name"].strip()
        
        return protein

    # -----------------------------------------------------
    # 🧩 Extracción de Entidades Existentes
    # -----------------------------------------------------
    def extract_existing_entities(self, article: dict) -> dict:
        """Extrae entidades biológicas existentes del artículo."""
        bio_entities = article.get("biological_entities", {})
        
        existing_entities = {
            "organisms": bio_entities.get("organisms", []),
            "genes": bio_entities.get("genes", []),
            "proteins": bio_entities.get("proteins", [])
        }
        
        return existing_entities

    # -----------------------------------------------------
    # 🧠 Generación de Entidades con Gemini
    # -----------------------------------------------------
    def generate_biological_entities_with_llm(self, title: str, abstract: str,
                                            introduction: str = "", methods: dict = None,
                                            sections: Dict[str, Dict] = None) -> dict:
        """
        Usa Gemini para extraer entidades biológicas del contenido del artículo.
        Retorna un diccionario con organismos, genes y proteínas.
        """

        if not self.client_llm:
            logger.warning("❌ No hay cliente LLM configurado. Saltando generación.")
            return {"organisms": [], "genes": [], "proteins": []}

        # Preparar texto de métodos
        methods_text = ""
        if methods:
            if isinstance(methods, dict):
                if "paragraphs" in methods:
                    methods_text += "\n".join(methods["paragraphs"][:3])
                if "subsections" in methods:
                    for sub in methods.get("subsections", [])[:2]:
                        methods_text += f"\n{sub.get('subtitle', '')}: " + " ".join(sub.get("paragraphs", [])[:1])

        # Concatenar secciones si existen
        full_sections_text = ""
        if sections:
            for sec_name, sec_data in sections.items():
                if isinstance(sec_data, dict):
                    text = sec_data.get("content", "")
                    for sub in sec_data.get("subsections", []):
                        if isinstance(sub, dict):
                            text += "\n" + " ".join(sub.get("paragraphs", []))
                    full_sections_text += f"\n### {sec_name}\n{text}"

        # Limitar longitud total
        combined_text = f"{abstract}\n{introduction}\n{methods_text}\n{full_sections_text}"
        combined_text = combined_text[:10000]  # Limite para Gemini

        prompt = f"""
Eres un experto en biología espacial y extracción de entidades biológicas.

Analiza el siguiente artículo científico y extrae las entidades biológicas mencionadas.
Identifica y categoriza:

1. ORGANISMOS: especies, cepas, modelos animales (ej: Mus musculus, C57BL/6)
2. GENES: símbolos de genes, nombres de genes (ej: HSP70, ACTB)
3. PROTEÍNAS: hormonas, enzimas, biomarcadores (ej: Corticosterone, IL-6)

Para cada entidad, proporciona información relevante disponible en el texto.

Título: {title}

Contenido:
{combined_text}

Responde SOLO con un JSON válido en este formato:
{{
  "organisms": [
    {{
      "scientific_name": "Mus musculus",
      "common_name": "House mouse",
      "strain": "C57BL/6",
      "model_organism": true,
      "study_role": "primary",
      "sample_size": 45,
      "age_weeks": 8,
      "sex": "male"
    }}
  ],
  "genes": [
    {{
      "symbol": "HSP70",
      "name": "Heat Shock Protein 70",
      "organism": "Mus musculus",
      "function": "Stress response protein",
      "expression_change": {{
        "direction": "upregulated",
        "condition": "post-flight"
      }}
    }}
  ],
  "proteins": [
    {{
      "name": "Corticosterone",
      "type": "hormone",
      "function": "Stress hormone",
      "measurement": {{
        "value": 145.6,
        "unit": "ng/ml",
        "method": "ELISA",
        "timepoint": "pre-flight"
      }}
    }}
  ]
}}

Si no encuentras información específica para un campo, omítelo o usa null.
"""

        try:
            # Pausa entre requests para evitar rate limiting
            time.sleep(self.request_delay)
            
            # Llamar a Gemini API
            response = self.client_llm.generate_content(prompt)
            response_text = response.text.strip()
            
            # Limpiar respuesta de posibles markdown
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            # Parsear JSON
            entities = json.loads(response_text)
            
            # Validar estructura
            if not isinstance(entities, dict):
                raise ValueError("Respuesta no es un diccionario")
            
            # Asegurar que todas las categorías existan
            for category in ["organisms", "genes", "proteins"]:
                if category not in entities:
                    entities[category] = []
                elif not isinstance(entities[category], list):
                    entities[category] = []
            
            # Validar entidades
            validated_entities = {
                "organisms": [],
                "genes": [],
                "proteins": []
            }
            
            for org in entities.get("organisms", []):
                validated_org = self.validate_organism_data(org)
                if validated_org:
                    validated_entities["organisms"].append(validated_org)
            
            for gene in entities.get("genes", []):
                validated_gene = self.validate_gene_data(gene)
                if validated_gene:
                    validated_entities["genes"].append(validated_gene)
            
            for protein in entities.get("proteins", []):
                validated_protein = self.validate_protein_data(protein)
                if validated_protein:
                    validated_entities["proteins"].append(validated_protein)
            
            logger.info(f"✅ Extraídas {len(validated_entities['organisms'])} organismos, "
                       f"{len(validated_entities['genes'])} genes, "
                       f"{len(validated_entities['proteins'])} proteínas con Gemini")
            
            return validated_entities
            
        except json.JSONDecodeError as e:
            logger.error(f"⚠️ Error parseando JSON de Gemini: {e}")
            logger.error(f"Respuesta recibida: {response_text[:500]}...")
            return {"organisms": [], "genes": [], "proteins": []}
        except Exception as e:
            logger.error(f"⚠️ Error generando entidades con Gemini: {e}")
            if "quota" in str(e).lower() or "limit" in str(e).lower():
                logger.warning(f"⚠️ Posible límite de quota alcanzado. Esperando antes de continuar...")
                time.sleep(10)  # Esperar 10 segundos adicionales
            return {"organisms": [], "genes": [], "proteins": []}

    # -----------------------------------------------------
    # 🔄 Combinación y Actualización de Entidades
    # -----------------------------------------------------
    def merge_biological_entities(self, existing: dict, new: dict) -> dict:
        """Combina entidades existentes con las nuevas, evitando duplicados."""
        merged = {
            "organisms": list(existing.get("organisms", [])),
            "genes": list(existing.get("genes", [])),
            "proteins": list(existing.get("proteins", []))
        }
        
        # Función para evitar duplicados basándose en identificadores únicos
        def add_unique_entity(category: str, new_entities: list, key_field: str):
            existing_keys = set()
            for entity in merged[category]:
                if key_field in entity:
                    existing_keys.add(entity[key_field].lower())
            
            for entity in new_entities:
                if key_field in entity and entity[key_field].lower() not in existing_keys:
                    merged[category].append(entity)
                    existing_keys.add(entity[key_field].lower())
        
        # Agregar nuevas entidades evitando duplicados
        add_unique_entity("organisms", new.get("organisms", []), "scientific_name")
        add_unique_entity("genes", new.get("genes", []), "symbol")
        add_unique_entity("proteins", new.get("proteins", []), "name")
        
        return merged

    # -----------------------------------------------------
    # ⚙️ Proceso Principal
    # -----------------------------------------------------
    def enhance_all_articles(self, force_regenerate: bool = False, max_articles: Optional[int] = None):
        """
        Procesa todos los artículos para extraer y actualizar entidades biológicas.
        
        Args:
            force_regenerate: Si True, regenera entidades incluso si ya existen
            max_articles: Número máximo de artículos a procesar (útil para pruebas)
        """
        total = self.collection.count_documents({})
        if max_articles:
            total = min(total, max_articles)
        logger.info(f"🧬 Procesando {total} artículos para entidades biológicas...")

        updated_count = 0
        generated_count = 0
        skipped_count = 0
        error_count = 0
        quota_error = False

        query = {}
        if max_articles:
            articles_cursor = self.collection.find({}).limit(max_articles)
        else:
            articles_cursor = self.collection.find({})

        for article in articles_cursor:
            pmcid = article.get("identifiers", {}).get("pmcid", "SIN_PMCID")
            
            # Verificar si ya tiene entidades biológicas
            existing_entities = self.extract_existing_entities(article)
            has_entities = (len(existing_entities.get("organisms", [])) > 0 or
                          len(existing_entities.get("genes", [])) > 0 or
                          len(existing_entities.get("proteins", [])) > 0)
            
            if has_entities and not force_regenerate:
                skipped_count += 1
                logger.info(f"⏭️ {pmcid}: Ya tiene entidades biológicas, saltando")
                continue
            
            # Extraer contenido para análisis
            pub = article.get("publication_info", {})
            content = article.get("content", {})
            
            title = pub.get("title", "")
            abstract = content.get("abstract", {}).get("full_text", "")
            sections = content.get("sections", {})
            introduction = sections.get("introduction", {}).get("content", "")
            methods = sections.get("materials_and_methods", {})
            
            try:
                # Generar nuevas entidades con LLM
                new_entities = self.generate_biological_entities_with_llm(
                    title, abstract, introduction, methods, sections
                )
                
                # Verificar si hay error de quota
                if not new_entities and any(len(new_entities[cat]) == 0 for cat in ["organisms", "genes", "proteins"]):
                    # Verificar si es un error de quota silencioso
                    error_count += 1
                    if error_count >= 3:  # Si hay 3 errores consecutivos, probablemente es quota
                        logger.error(f"❌ Múltiples errores consecutivos. Posible problema de quota.")
                        quota_error = True
                        break
                
                if any(len(new_entities[cat]) > 0 for cat in ["organisms", "genes", "proteins"]):
                    # Combinar con entidades existentes
                    merged_entities = self.merge_biological_entities(existing_entities, new_entities)
                    
                    # Actualizar documento
                    result = self.collection.update_one(
                        {"_id": article["_id"]},
                        {"$set": {"biological_entities": merged_entities}}
                    )
                    
                    if result.modified_count > 0:
                        updated_count += 1
                        generated_count += 1
                        total_entities = (len(merged_entities["organisms"]) + 
                                        len(merged_entities["genes"]) + 
                                        len(merged_entities["proteins"]))
                        logger.info(f"✅ {pmcid}: {total_entities} entidades biológicas actualizadas")
                        error_count = 0  # Reset error count on success
                else:
                    logger.info(f"⚠️ {pmcid}: No se encontraron entidades biológicas")
                    error_count += 1
                    
            except Exception as e:
                logger.error(f"❌ Error procesando {pmcid}: {e}")
                error_count += 1
                if "quota" in str(e).lower():
                    quota_error = True
                    break

        logger.info("\n=== RESUMEN FINAL ===")
        logger.info(f"🔹 Artículos actualizados: {updated_count}")
        logger.info(f"🤖 Entidades generadas con Gemini: {generated_count}")
        logger.info(f"⏭️ Artículos saltados: {skipped_count}")
        if error_count > 0:
            logger.info(f"❌ Errores encontrados: {error_count}")
        if quota_error:
            logger.error(f"💳 Error de cuota detectado. Revisa tu plan de facturación de Gemini.")
        logger.info(f"📊 Total procesados: {total}")

    def enhance_single_article(self, pmcid: str, force_regenerate: bool = False) -> dict:
        """
        Procesa un artículo específico por PMCID.
        
        Args:
            pmcid: PMCID del artículo a procesar
            force_regenerate: Si True, regenera entidades incluso si ya existen
            
        Returns:
            dict: Entidades biológicas extraídas
        """
        article = self.collection.find_one({"identifiers.pmcid": pmcid})
        
        if not article:
            logger.error(f"❌ Artículo {pmcid} no encontrado")
            return {}
        
        pmcid_found = article.get("identifiers", {}).get("pmcid", "SIN_PMCID")
        logger.info(f"🧬 Procesando artículo específico: {pmcid_found}")
        
        # Verificar si ya tiene entidades biológicas
        existing_entities = self.extract_existing_entities(article)
        has_entities = (len(existing_entities.get("organisms", [])) > 0 or
                      len(existing_entities.get("genes", [])) > 0 or
                      len(existing_entities.get("proteins", [])) > 0)
        
        if has_entities and not force_regenerate:
            logger.info(f"⏭️ {pmcid_found}: Ya tiene entidades biológicas")
            return existing_entities
        
        # Extraer contenido para análisis
        pub = article.get("publication_info", {})
        content = article.get("content", {})
        
        title = pub.get("title", "")
        abstract = content.get("abstract", {}).get("full_text", "")
        sections = content.get("sections", {})
        introduction = sections.get("introduction", {}).get("content", "")
        methods = sections.get("materials_and_methods", {})
        
        # Generar nuevas entidades con LLM
        new_entities = self.generate_biological_entities_with_llm(
            title, abstract, introduction, methods, sections
        )
        
        if any(len(new_entities[cat]) > 0 for cat in ["organisms", "genes", "proteins"]):
            # Combinar con entidades existentes
            merged_entities = self.merge_biological_entities(existing_entities, new_entities)
            
            # Actualizar documento
            result = self.collection.update_one(
                {"_id": article["_id"]},
                {"$set": {"biological_entities": merged_entities}}
            )
            
            if result.modified_count > 0:
                total_entities = (len(merged_entities["organisms"]) + 
                                len(merged_entities["genes"]) + 
                                len(merged_entities["proteins"]))
                logger.info(f"✅ {pmcid_found}: {total_entities} entidades biológicas actualizadas")
                return merged_entities
        
        logger.info(f"⚠️ {pmcid_found}: No se encontraron entidades biológicas")
        return new_entities


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    
    print("🧬 BiologicalEntitiesEnhancer - Usando Gemini")
    print("=" * 60)
    print("⚠️ NOTA: Este script usa Gemini (Google AI) para extraer entidades biológicas")
    print("💡 Para opciones avanzadas, usa: python configuracion_economica.py")
    print("=" * 60)
    
    # Crear instancia del enhancer con Gemini
    enhancer = BiologicalEntitiesEnhancer(
        gemini_model="gemini-2.5-flash",  # Modelo rápido de Gemini
        request_delay=1.0  # Pausa de 1 segundo entre requests
    )
    
    try:
        # Conectar a la base de datos
        enhancer.connect()
        
        # Procesar artículos con límite para evitar problemas de quota
        enhancer.enhance_all_articles(
            force_regenerate=False,
            max_articles=20  # Procesar máximo 20 artículos con Gemini
        )
        
        print("\n💡 Para procesar más artículos, usa:")
        print("   python configuracion_economica.py")
        print("   python probar_bio_entities_mejorado.py")
        
    except Exception as e:
        logger.error(f"❌ Error en el proceso principal: {e}")
        if "quota" in str(e).lower():
            logger.error("💳 Error de cuota detectado. Revisa tu plan de facturación de Gemini.")
    finally:
        # Cerrar conexión
        enhancer.close()
