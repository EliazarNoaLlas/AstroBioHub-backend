"""
================================================================================
Sistema de Extracción y Población de MongoDB para Biología Espacial
Versión: 2.0.0 con LLM Enhancement
================================================================================
"""

import asyncio
import json
import logging
import os
import re
import hashlib
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import xml.etree.ElementTree as ET

import aiohttp
import pandas as pd
import requests
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LLMEnhancedExtractor:
    """Extractor mejorado con múltiples LLMs para enriquecimiento de datos"""

    def __init__(self):
        self.llm_providers = {
            'openai': {
                'url': 'https://api.openai.com/v1/chat/completions',
                'key_env': 'OPENAI_API_KEY',
                'model': 'gpt-4o-mini',
                'enabled': True
            },
            'deepseek': {
                'url': 'https://api.deepseek.com/v1/chat/completions',
                'key_env': 'DEEPSEEK_API_KEY',
                'model': 'deepseek-chat',
                'enabled': True
            },
            'groq': {
                'url': 'https://api.groq.com/openai/v1/chat/completions',
                'key_env': 'GROQ_API_KEY',
                'model': 'llama-3.1-70b-versatile',
                'enabled': True
            }
        }

        # Prompts especializados
        self.prompts = {
            'keywords': """Analiza este artículo científico de biología espacial y extrae exactamente {n} palabras clave.
Enfócate en: organismos, condiciones espaciales, metodologías, genes/proteínas relevantes.

Título: {title}
Abstract: {abstract}
Introducción: {introduction}
Métodos: {methods}

Devuelve SOLO un array JSON de strings: ["keyword1", "keyword2", ...]""",

            'biological_entities': """Extrae entidades biológicas de este texto científico.

Texto: {text}

Devuelve SOLO un JSON válido con esta estructura:
{{
    "organisms": [{{ "scientific_name": "...", "common_name": "...", "strain": "...", "taxonomy_id": "..." }}],
    "genes": [{{ "symbol": "...", "name": "...", "organism": "...", "function": "..." }}],
    "proteins": [{{ "name": "...", "function": "...", "type": "..." }}],
    "conditions": ["condición1", "condición2"]
}}""",

            'experimental_details': """Extrae detalles experimentales de este artículo de biología espacial.

Métodos: {methods_text}
Resultados: {results_text}

Devuelve SOLO un JSON válido:
{{
    "study_design": {{
        "type": "experimental/observational/review",
        "methodology_type": "in_vivo/in_vitro/computational",
        "duration_days": número,
        "sample_size": número
    }},
    "experiments": [{{
        "name": "...",
        "type": "...",
        "description": "...",
        "measurements": ["..."]
    }}],
    "measurements": [{{
        "name": "...",
        "type": "quantitative/qualitative",
        "unit": "...",
        "mean_value": número,
        "std": número
    }}]
}}""",

            'space_context': """Analiza la relevancia espacial de este artículo.

Texto: {text}

Devuelve SOLO un JSON:
{{
    "space_relevance_score": 0.0-1.0,
    "mission_applicability": ["iss", "moon", "mars"],
    "space_environment_factors": ["microgravity", "radiation", "isolation"],
    "technology_readiness_level": 1-9,
    "countermeasure_potential": true/false
}}""",

            'metadata_enrichment': """Enriquece los metadatos de este artículo científico.

Título: {title}
Autores: {authors}
Afiliaciones: {affiliations}

Devuelve SOLO un JSON:
{{
    "research_domain": "molecular/cellular/tissue/organism",
    "evidence_level": "high/medium/low",
    "study_phase": "preclinical/phase_i/phase_ii",
    "clinical_relevance": "high/medium/low",
    "translational_potential": "high/medium/low"
}}"""
        }

    async def extract_with_fallback(self, prompt: str, provider_order: List[str] = None) -> Optional[Dict]:
        """Extrae datos usando LLM con fallback entre proveedores"""
        if provider_order is None:
            provider_order = ['deepseek', 'groq', 'openai']

        for provider_name in provider_order:
            if provider_name not in self.llm_providers:
                continue

            config = self.llm_providers[provider_name]
            if not config['enabled']:
                continue

            api_key = os.getenv(config['key_env'])
            if not api_key:
                logger.warning(f"API key no encontrada: {config['key_env']}")
                continue

            try:
                result = await self._call_llm(provider_name, config, api_key, prompt)
                if result:
                    logger.info(f"Extracción exitosa con {provider_name}")
                    return result
            except Exception as e:
                logger.warning(f"Error con {provider_name}: {e}")
                continue

        logger.error("Todos los proveedores LLM fallaron")
        return None

    async def _call_llm(self, provider: str, config: Dict, api_key: str, prompt: str) -> Optional[Dict]:
        """Llama a un proveedor LLM específico"""
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': config['model'],
            'messages': [{'role': 'user', 'content': prompt}],
            'temperature': 0.1,
            'max_tokens': 2000
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                    config['url'],
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data['choices'][0]['message']['content']
                    return self._parse_json_response(content)
                else:
                    logger.warning(f"{provider} error: {response.status}")
                    return None

    def _parse_json_response(self, content: str) -> Optional[Dict]:
        """Parsea respuesta JSON del LLM"""
        try:
            content = content.strip()
            # Buscar JSON en el contenido
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]

            json_start = content.find('{')
            json_end = content.rfind('}') + 1

            if json_start != -1 and json_end > json_start:
                json_str = content[json_start:json_end]
                return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error parseando JSON: {e}")
        return None


class PMCXMLExtractor:
    """Extractor mejorado de XML de PMC con todas las secciones"""

    def __init__(self):
        self.ncbi_api_key = os.getenv('NCBI_API_KEY')
        self.contact_email = os.getenv('CONTACT_EMAIL', '193003@unsaac.edu.pe')

    async def fetch_article_xml(self, pmcid: str) -> Optional[str]:
        """Descarga XML del artículo desde PMC"""
        try:
            pmcid_num = pmcid.replace("PMC", "")
            url = (
                f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
                f"?db=pmc&id={pmcid_num}&rettype=xml&retmode=text"
                f"&email={self.contact_email}"
            )
            if self.ncbi_api_key:
                url += f"&api_key={self.ncbi_api_key}"

            # Rate limiting
            await asyncio.sleep(0.34 if not self.ncbi_api_key else 0.11)

            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        logger.error(f"Error descargando XML: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error en fetch_article_xml: {e}")
            return None

    def parse_complete_article(self, xml_text: str) -> Dict[str, Any]:
        """Parsea XML completo del artículo con todas las secciones"""
        try:
            root = ET.fromstring(xml_text)
            article_meta = root.find(".//article-meta")

            if article_meta is None:
                return {}

            # Metadatos básicos
            article_data = self._extract_basic_metadata(root, article_meta)

            # Autores y afiliaciones
            article_data['authors'], article_data['affiliations'] = self._extract_authors_affiliations(article_meta)

            # Editores
            article_data['editors'] = self._extract_editors(article_meta)

            # Fechas
            article_data['dates'] = self._extract_dates(article_meta)

            # Contenido
            article_data['abstract'] = self._extract_abstract(article_meta)
            article_data['sections'] = self._extract_all_sections(root)

            # Figuras y tablas
            article_data['figures'] = self._extract_figures(root, article_data.get('pmcid'))
            article_data['tables'] = self._extract_tables(root, article_data.get('pmcid'))

            # Funding y legal
            article_data['funding'] = self._extract_funding(root)
            article_data['acknowledgments'] = self._extract_acknowledgments(root)
            article_data['conflict_of_interest'] = self._extract_coi(article_meta)
            article_data['license'] = self._extract_license(article_meta)

            # Referencias
            article_data['references_count'] = len(root.findall(".//ref"))

            return article_data

        except Exception as e:
            logger.error(f"Error parseando XML: {e}")
            return {}

    def _extract_basic_metadata(self, root, article_meta) -> Dict:
        """Extrae metadatos básicos"""
        data = {}

        # Título
        title_el = article_meta.find(".//title-group/article-title")
        data['title'] = "".join(title_el.itertext()).strip() if title_el is not None else None

        # Journal
        journal_el = root.find(".//journal-title")
        data['journal'] = journal_el.text if journal_el is not None else None

        # Identificadores
        for id_type in ['doi', 'pmid', 'pmc']:
            id_el = article_meta.find(f".//article-id[@pub-id-type='{id_type}']")
            data[id_type] = id_el.text if id_el is not None else None

        # PMCID especial
        pmcid_el = article_meta.find(".//article-id[@pub-id-type='pmc']")
        if pmcid_el is not None:
            data['pmcid'] = f"PMC{pmcid_el.text}"

        return data

    def _extract_authors_affiliations(self, article_meta) -> tuple:
        """Extrae autores con afiliaciones completas"""
        authors = []
        affiliations_dict = {}

        # Primero extraer todas las afiliaciones
        for aff in article_meta.findall(".//aff"):
            aff_id = aff.get("id")
            aff_text = " ".join(aff.itertext()).strip()
            if aff_id:
                affiliations_dict[aff_id] = aff_text

        # Luego autores
        for idx, contrib in enumerate(article_meta.findall(".//contrib[@contrib-type='author']")):
            surname = contrib.find("name/surname")
            given = contrib.find("name/given-names")

            author = {
                "order": idx + 1,
                "given_names": given.text if given is not None else None,
                "surname": surname.text if surname is not None else None,
                "full_name": f"{given.text if given is not None else ''} {surname.text if surname is not None else ''}".strip(),
                "affiliations": [],
                "email": None,
                "corresponding": False
            }

            # Buscar afiliaciones vía xref
            for xref in contrib.findall("xref[@ref-type='aff']"):
                rid = xref.get("rid")
                if rid and rid in affiliations_dict:
                    author["affiliations"].append(affiliations_dict[rid])

            # Email
            email_el = contrib.find(".//email")
            if email_el is not None:
                author["email"] = email_el.text

            # Corresponding
            if contrib.find("xref[@ref-type='corresp']") is not None:
                author["corresponding"] = True

            authors.append(author)

        # Lista única de afiliaciones
        affiliations = list(set(affiliations_dict.values()))

        return authors, affiliations

    def _extract_editors(self, article_meta) -> List[Dict]:
        """Extrae editores"""
        editors = []
        for contrib in article_meta.findall(".//contrib[@contrib-type='editor']"):
            surname = contrib.find("name/surname")
            given = contrib.find("name/given-names")

            editor = {
                "given_names": given.text if given is not None else None,
                "surname": surname.text if surname is not None else None,
                "full_name": f"{given.text if given is not None else ''} {surname.text if surname is not None else ''}".strip()
            }
            editors.append(editor)

        return editors

    def _extract_dates(self, article_meta) -> Dict:
        """Extrae todas las fechas relevantes"""
        dates = {}

        # Fechas de history
        for date in article_meta.findall(".//history/date"):
            date_type = date.get("date-type")
            year = date.find("year")
            month = date.find("month")
            day = date.find("day")

            if year is not None:
                date_str = f"{year.text}"
                if month is not None:
                    date_str += f"-{month.text.zfill(2)}"
                if day is not None:
                    date_str += f"-{day.text.zfill(2)}"
                dates[date_type] = date_str

        # Fecha de publicación
        for pub_date in article_meta.findall(".//pub-date"):
            pub_type = pub_date.get("pub-type")
            year = pub_date.find("year")
            month = pub_date.find("month")
            day = pub_date.find("day")

            if year is not None:
                date_str = f"{year.text}"
                if month is not None:
                    date_str += f"-{month.text.zfill(2)}"
                if day is not None:
                    date_str += f"-{day.text.zfill(2)}"
                dates[pub_type or 'published'] = date_str

        return dates

    def _extract_abstract(self, article_meta) -> Dict:
        """Extrae abstract con estructura"""
        abstract_data = {
            "full_text": None,
            "structured": {},
            "word_count": 0
        }

        abstract_el = article_meta.find(".//abstract")
        if abstract_el is not None:
            # Abstract completo
            full_text = " ".join(abstract_el.itertext()).strip()
            abstract_data["full_text"] = full_text
            abstract_data["word_count"] = len(full_text.split())

            # Abstract estructurado
            for sec in abstract_el.findall(".//sec"):
                title_el = sec.find("title")
                if title_el is not None:
                    sec_title = title_el.text.strip().lower()
                    sec_text = " ".join(p.get_text() for p in sec.findall("p"))
                    abstract_data["structured"][sec_title] = sec_text

        return abstract_data

    def _extract_all_sections(self, root) -> Dict:
        """Extrae TODAS las secciones del body con subsecciones"""
        sections = {}

        for sec in root.findall(".//body/sec"):
            title_el = sec.find("title")
            if title_el is None:
                continue

            sec_title = "".join(title_el.itertext()).strip()

            section_data = {
                "title": sec_title,
                "content": "",
                "paragraphs": [],
                "subsections": [],
                "word_count": 0
            }

            # Párrafos directos
            for p in sec.findall("p"):
                para_text = " ".join(p.itertext()).strip()
                section_data["paragraphs"].append(para_text)

            # Subsecciones
            for subsec in sec.findall("sec"):
                sub_title_el = subsec.find("title")
                subtitle = "".join(sub_title_el.itertext()).strip() if sub_title_el is not None else "Untitled"

                sub_paragraphs = []
                for p in subsec.findall("p"):
                    sub_paragraphs.append(" ".join(p.itertext()).strip())

                section_data["subsections"].append({
                    "subtitle": subtitle,
                    "paragraphs": sub_paragraphs
                })

            # Contenido completo y word count
            section_data["content"] = "\n".join(section_data["paragraphs"])
            all_text = section_data["content"] + " " + " ".join(
                " ".join(sub["paragraphs"]) for sub in section_data["subsections"]
            )
            section_data["word_count"] = len(all_text.split())

            sections[sec_title] = section_data

        return sections

    def _extract_figures(self, root, pmcid: str) -> List[Dict]:
        """Extrae información de figuras"""
        figures = []

        for fig in root.findall(".//fig"):
            fig_id = fig.get("id", "sin_id")
            label = (fig.findtext("label") or "").strip()
            caption_title = (fig.findtext("caption/title") or "").strip()
            caption_p = (fig.findtext("caption/p") or "").strip()

            figure_data = {
                "id": fig_id,
                "label": label,
                "title": caption_title,
                "description": caption_p,
                "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/figure/{fig_id}/" if pmcid else None
            }
            figures.append(figure_data)

        return figures

    def _extract_tables(self, root, pmcid: str) -> List[Dict]:
        """Extrae información de tablas"""
        tables = []

        for tbl_wrap in root.findall(".//table-wrap"):
            rid = tbl_wrap.get("id")
            if not rid:
                continue

            label = (tbl_wrap.findtext("label") or "").strip()
            caption = (tbl_wrap.findtext("caption/title") or "").strip()

            table_data = {
                "id": rid,
                "label": label,
                "caption": caption,
                "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/table/{rid}/" if pmcid else None
            }
            tables.append(table_data)

        return tables

    def _extract_funding(self, root) -> Dict:
        """Extrae información de funding"""
        funding_data = {
            "sources": [],
            "acknowledgment_text": None
        }

        funding_group = root.find(".//funding-group")
        if funding_group is not None:
            funding_data["acknowledgment_text"] = " ".join(funding_group.itertext()).strip()

            # Intentar extraer fuentes individuales
            for award_group in funding_group.findall(".//award-group"):
                funding_source = award_group.find(".//funding-source")
                award_id = award_group.find(".//award-id")

                if funding_source is not None:
                    source_data = {
                        "agency": funding_source.text.strip(),
                        "grant_number": award_id.text.strip() if award_id is not None else None
                    }
                    funding_data["sources"].append(source_data)

        return funding_data

    def _extract_acknowledgments(self, root) -> Optional[str]:
        """Extrae acknowledgments"""
        ack_el = root.find(".//ack")
        if ack_el is not None:
            return " ".join(ack_el.itertext()).strip()
        return None

    def _extract_coi(self, article_meta) -> Optional[str]:
        """Extrae conflict of interest"""
        coi_el = article_meta.find(".//author-notes/fn[@fn-type='COI-statement']")
        if coi_el is not None:
            return " ".join(coi_el.itertext()).strip()
        return None

    def _extract_license(self, article_meta) -> Optional[Dict]:
        """Extrae información de licencia"""
        license_el = article_meta.find(".//permissions/license")
        if license_el is not None:
            return {
                "type": license_el.get("license-type"),
                "url": license_el.get("{http://www.w3.org/1999/xlink}href"),
                "text": " ".join(license_el.itertext()).strip()
            }
        return None


class MongoDBPipeline:
    """Pipeline completo de extracción y carga a MongoDB"""

    def __init__(self, mongo_uri: str = None, database: str = "space_biology"):
        self.mongo_uri = mongo_uri or os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = database
        self.client = None
        self.db = None
        self.collection = None

        self.xml_extractor = PMCXMLExtractor()
        self.llm_extractor = LLMEnhancedExtractor()

    def connect(self):
        """Conecta a MongoDB"""
        try:
            self.client = MongoClient(self.mongo_uri)
            self.db = self.client[self.database_name]
            self.collection = self.db['articles']

            # Crear índices
            self._create_indexes()

            logger.info(f"Conectado a MongoDB: {self.database_name}")
        except Exception as e:
            logger.error(f"Error conectando a MongoDB: {e}")
            raise

    def _create_indexes(self):
        """Crea índices en MongoDB"""
        indexes = [
            ("identifiers.pmcid", 1),
            ("identifiers.doi", 1),
            ("identifiers.pmid", 1),
            ("publication_info.dates.published", -1),
            ("metadata.quality_score", -1),
            ("space_context.space_relevance_score", -1)
        ]

        for field, direction in indexes:
            try:
                self.collection.create_index([(field, direction)])
                logger.info(f"Índice creado: {field}")
            except Exception as e:
                logger.warning(f"Error creando índice {field}: {e}")

    async def process_csv(self, csv_path: str, limit: int = None):
        """Procesa CSV y carga artículos a MongoDB"""
        try:
            df = pd.read_csv(csv_path)
            logger.info(f"CSV cargado: {len(df)} artículos")

            if limit:
                df = df.head(limit)
                logger.info(f"Procesando primeros {limit} artículos")

            processed = 0
            failed = 0

            for idx, row in df.iterrows():
                try:
                    link = row.get('Link', '')
                    title = row.get('Title', '')

                    if pd.isna(link) or pd.isna(title):
                        continue

                    pmcid = self._extract_pmcid_from_url(str(link))
                    if not pmcid:
                        logger.warning(f"No se pudo extraer PMCID: {link}")
                        continue

                    # Verificar si ya existe
                    if self.collection.find_one({"identifiers.pmcid": pmcid}):
                        logger.info(f"Artículo ya existe: {pmcid}")
                        continue

                    logger.info(f"Procesando {idx + 1}/{len(df)}: {pmcid}")

                    # Procesar artículo completo
                    article_doc = await self.process_single_article(
                        pmcid=pmcid,
                        url=str(link),
                        title=str(title)
                    )

                    if article_doc:
                        # Insertar en MongoDB
                        self.collection.insert_one(article_doc)
                        processed += 1
                        logger.info(f"✓ Artículo guardado: {pmcid}")
                    else:
                        failed += 1
                        logger.error(f"✗ Fallo procesando: {pmcid}")

                    # Rate limiting
                    await asyncio.sleep(2)

                except Exception as e:
                    logger.error(f"Error procesando fila {idx}: {e}")
                    failed += 1
                    continue

            logger.info(f"Procesamiento completado: {processed} exitosos, {failed} fallidos")

        except Exception as e:
            logger.error(f"Error procesando CSV: {e}")
            raise

    async def process_single_article(self, pmcid: str, url: str, title: str) -> Optional[Dict]:
        """Procesa un artículo completo con todas las mejoras"""
        try:
            # 1. Descargar XML
            xml_text = await self.xml_extractor.fetch_article_xml(pmcid)
            if not xml_text:
                return None

            # 2. Extraer datos básicos del XML
            xml_data = self.xml_extractor.parse_complete_article(xml_text)
            if not xml_data:
                return None

            # 3. Preparar documento base
            article_doc = self._build_base_document(xml_data, url, title)

            # 4. Enriquecimiento con LLM
            await self._enrich_with_llm(article_doc, xml_data)

            # 5. Calcular scores
            article_doc['metadata']['quality_score'] = self._calculate_quality_score(article_doc)
            article_doc['metadata']['data_completeness'] = self._calculate_completeness(article_doc)

            return article_doc

        except Exception as e:
            logger.error(f"Error procesando artículo {pmcid}: {e}")
            return None

    def _build_base_document(self, xml_data: Dict, url: str, title: str) -> Dict:
        """Construye documento base de MongoDB desde datos XML"""
        now = datetime.now(timezone.utc)

        doc = {
            "metadata": {
                "extraction_timestamp": now,
                "extraction_source": "pmc",
                "extraction_source_url": url,
                "llm_extracted": False,
                "llm_confidence_score": 0.0,
                "processing_status": "processed",
                "last_updated": now
            },
            "identifiers": {
                "pmcid": xml_data.get('pmcid'),
                "pmid": xml_data.get('pmid'),
                "doi": xml_data.get('doi'),
                "url": url,
                "internal_id": self._generate_internal_id(xml_data)
            },
            "publication_info": {
                "title": xml_data.get('title') or title,
                "journal": {
                    "name": xml_data.get('journal')
                },
                "dates": xml_data.get('dates', {})
            },
            "authors": xml_data.get('authors', []),
            "affiliations": self._format_affiliations(xml_data.get('affiliations', [])),
            "editors": xml_data.get('editors', []),
            "content": {
                "abstract": xml_data.get('abstract', {}),
                "sections": xml_data.get('sections', {}),
                "full_text": self._extract_full_text(xml_data.get('sections', {})),
                "sections_extracted": list(xml_data.get('sections', {}).keys())
            },
            "keywords": {
                "author_keywords": [],
                "llm_generated_keywords": [],
                "mesh_terms": []
            },
            "biological_entities": {
                "organisms": [],
                "genes": [],
                "proteins": []
            },
            "experimental_details": {
                "study_design": {},
                "conditions": [],
                "experiments": [],
                "measurements": []
            },
            "figures": xml_data.get('figures', []),
            "tables": xml_data.get('tables', []),
            "funding": xml_data.get('funding', {}),
            "legal_and_ethics": {
                "conflict_of_interest": xml_data.get('conflict_of_interest'),
                "license": xml_data.get('license'),
                "ethics_approval": {}
            },
            "space_context": {
                "mission": {},
                "space_relevance": {}
            },
            "references": {
                "total_count": xml_data.get('references_count', 0),
                "cited_articles": []
            }
        }

        return doc

    def _extract_full_text(self, sections: Dict) -> str:
        """Extrae texto completo de todas las secciones"""
        full_text_parts = []
        for section_name, section_data in sections.items():
            if isinstance(section_data, dict):
                full_text_parts.append(section_data.get('content', ''))
        return "\n\n".join(full_text_parts)

    def _format_affiliations(self, affiliations: List[str]) -> List[Dict]:
        """Formatea afiliaciones a estructura completa"""
        formatted = []
        for idx, aff in enumerate(affiliations):
            formatted.append({
                "index": idx,
                "institution": aff,
                "department": None,
                "city": None,
                "country": None
            })
        return formatted

    def _generate_internal_id(self, xml_data: Dict) -> str:
        """Genera ID interno único"""
        if xml_data.get('doi'):
            return f"article_{hashlib.md5(xml_data['doi'].encode()).hexdigest()[:12]}"
        elif xml_data.get('pmcid'):
            return f"article_{xml_data['pmcid']}"
        else:
            title = xml_data.get('title', 'unknown')
            return f"article_{hashlib.md5(title.encode()).hexdigest()[:12]}"

    async def _enrich_with_llm(self, article_doc: Dict, xml_data: Dict):
        """Enriquece documento con extracción LLM"""
        try:
            title = article_doc['publication_info']['title']
            abstract_text = article_doc['content']['abstract'].get('full_text', '')
            sections = article_doc['content']['sections']

            # 1. Extraer keywords con LLM
            await self._extract_keywords_llm(article_doc, title, abstract_text, sections)

            # 2. Extraer entidades biológicas
            await self._extract_biological_entities_llm(article_doc, title, abstract_text, sections)

            # 3. Extraer detalles experimentales
            await self._extract_experimental_details_llm(article_doc, sections)

            # 4. Evaluar contexto espacial
            await self._extract_space_context_llm(article_doc, title, abstract_text, sections)

            # 5. Enriquecer metadatos
            await self._enrich_metadata_llm(article_doc, title, xml_data)

            article_doc['metadata']['llm_extracted'] = True

        except Exception as e:
            logger.error(f"Error en enriquecimiento LLM: {e}")
            article_doc['metadata']['llm_extracted'] = False

    async def _extract_keywords_llm(self, article_doc: Dict, title: str, abstract: str, sections: Dict):
        """Extrae keywords usando LLM"""
        try:
            # Preparar texto de métodos
            methods_text = ""
            for sec_name, sec_data in sections.items():
                if 'method' in sec_name.lower() or 'material' in sec_name.lower():
                    methods_text = sec_data.get('content', '')[:1500]
                    break

            # Preparar introducción
            intro_text = ""
            for sec_name, sec_data in sections.items():
                if 'introduction' in sec_name.lower():
                    intro_text = sec_data.get('content', '')[:1500]
                    break

            prompt = self.llm_extractor.prompts['keywords'].format(
                n=10,
                title=title,
                abstract=abstract[:1000],
                introduction=intro_text,
                methods=methods_text
            )

            result = await self.llm_extractor.extract_with_fallback(prompt)

            if result and isinstance(result, list):
                article_doc['keywords']['llm_generated_keywords'] = [
                    {
                        "term": kw,
                        "relevance_score": 0.9,
                        "extraction_method": "llm",
                        "confidence": 0.85
                    }
                    for kw in result[:10]
                ]
            elif result and isinstance(result, dict):
                # Si devuelve objeto en lugar de array
                keywords = result.get('keywords', [])
                article_doc['keywords']['llm_generated_keywords'] = [
                    {
                        "term": kw,
                        "relevance_score": 0.9,
                        "extraction_method": "llm",
                        "confidence": 0.85
                    }
                    for kw in keywords[:10]
                ]

        except Exception as e:
            logger.error(f"Error extrayendo keywords: {e}")

    async def _extract_biological_entities_llm(self, article_doc: Dict, title: str, abstract: str, sections: Dict):
        """Extrae entidades biológicas usando LLM"""
        try:
            # Combinar título, abstract y primeros 2000 chars de secciones
            combined_text = f"{title}\n\n{abstract}\n\n"
            for sec_name, sec_data in list(sections.items())[:3]:
                combined_text += sec_data.get('content', '')[:800] + "\n"

            prompt = self.llm_extractor.prompts['biological_entities'].format(
                text=combined_text[:3000]
            )

            result = await self.llm_extractor.extract_with_fallback(prompt)

            if result:
                # Organismos
                organisms = result.get('organisms', [])
                if organisms:
                    article_doc['biological_entities']['organisms'] = [
                        {
                            "scientific_name": org.get('scientific_name', ''),
                            "common_name": org.get('common_name'),
                            "strain": org.get('strain'),
                            "taxonomy_id": org.get('taxonomy_id'),
                            "model_organism": True,
                            "study_role": "primary"
                        }
                        for org in organisms
                        if isinstance(org, dict)
                    ]

                # Genes
                genes = result.get('genes', [])
                if genes:
                    article_doc['biological_entities']['genes'] = [
                        {
                            "symbol": gene.get('symbol', ''),
                            "name": gene.get('name', ''),
                            "function": gene.get('function'),
                            "space_relevant": True
                        }
                        for gene in genes
                        if isinstance(gene, dict)
                    ]

                # Proteínas
                proteins = result.get('proteins', [])
                if proteins:
                    article_doc['biological_entities']['proteins'] = [
                        {
                            "name": prot.get('name', ''),
                            "function": prot.get('function'),
                            "type": prot.get('type')
                        }
                        for prot in proteins
                        if isinstance(prot, dict)
                    ]

                # Condiciones
                conditions = result.get('conditions', [])
                if conditions:
                    article_doc['experimental_details']['conditions'] = [
                        {
                            "name": cond,
                            "category": "environmental",
                            "space_relevant": True
                        }
                        for cond in conditions
                        if isinstance(cond, str)
                    ]

        except Exception as e:
            logger.error(f"Error extrayendo entidades biológicas: {e}")

    async def _extract_experimental_details_llm(self, article_doc: Dict, sections: Dict):
        """Extrae detalles experimentales usando LLM"""
        try:
            # Extraer texto de methods y results
            methods_text = ""
            results_text = ""

            for sec_name, sec_data in sections.items():
                sec_lower = sec_name.lower()
                if 'method' in sec_lower or 'material' in sec_lower:
                    methods_text = sec_data.get('content', '')[:2000]
                elif 'result' in sec_lower:
                    results_text = sec_data.get('content', '')[:2000]

            if not methods_text:
                return

            prompt = self.llm_extractor.prompts['experimental_details'].format(
                methods_text=methods_text,
                results_text=results_text
            )

            result = await self.llm_extractor.extract_with_fallback(prompt)

            if result:
                # Study design
                study_design = result.get('study_design', {})
                if study_design:
                    article_doc['experimental_details']['study_design'] = {
                        "type": study_design.get('type', 'experimental'),
                        "methodology_type": study_design.get('methodology_type', 'in_vivo'),
                        "duration_days": study_design.get('duration_days', 0),
                        "sample_size": study_design.get('sample_size', 0)
                    }

                # Experimentos
                experiments = result.get('experiments', [])
                if experiments:
                    article_doc['experimental_details']['experiments'] = [
                        {
                            "id": f"exp_{idx + 1:03d}",
                            "name": exp.get('name', ''),
                            "type": exp.get('type', ''),
                            "description": exp.get('description', ''),
                            "measurements": exp.get('measurements', [])
                        }
                        for idx, exp in enumerate(experiments)
                        if isinstance(exp, dict)
                    ]

                # Mediciones
                measurements = result.get('measurements', [])
                if measurements:
                    article_doc['experimental_details']['measurements'] = [
                        {
                            "id": f"meas_{idx + 1:03d}",
                            "name": meas.get('name', ''),
                            "type": meas.get('type', 'quantitative'),
                            "unit": meas.get('unit'),
                            "values": {
                                "mean": meas.get('mean_value'),
                                "std": meas.get('std')
                            }
                        }
                        for idx, meas in enumerate(measurements)
                        if isinstance(meas, dict)
                    ]

        except Exception as e:
            logger.error(f"Error extrayendo detalles experimentales: {e}")

    async def _extract_space_context_llm(self, article_doc: Dict, title: str, abstract: str, sections: Dict):
        """Evalúa contexto espacial usando LLM"""
        try:
            # Combinar texto relevante
            combined_text = f"{title}\n\n{abstract}\n\n"
            for sec_name, sec_data in list(sections.items())[:2]:
                combined_text += sec_data.get('content', '')[:500] + "\n"

            prompt = self.llm_extractor.prompts['space_context'].format(
                text=combined_text[:2000]
            )

            result = await self.llm_extractor.extract_with_fallback(prompt)

            if result:
                article_doc['space_context']['space_relevance'] = {
                    "space_relevance_score": result.get('space_relevance_score', 0.5),
                    "mission_applicability": result.get('mission_applicability', []),
                    "space_environment_factors": result.get('space_environment_factors', []),
                    "technology_readiness_level": result.get('technology_readiness_level', 0),
                    "countermeasure_potential": result.get('countermeasure_potential', False)
                }

        except Exception as e:
            logger.error(f"Error extrayendo contexto espacial: {e}")

    async def _enrich_metadata_llm(self, article_doc: Dict, title: str, xml_data: Dict):
        """Enriquece metadatos usando LLM"""
        try:
            authors_str = ", ".join([a.get('full_name', '') for a in article_doc.get('authors', [])[:5]])
            affiliations_str = ", ".join([a.get('institution', '') for a in article_doc.get('affiliations', [])[:3]])

            prompt = self.llm_extractor.prompts['metadata_enrichment'].format(
                title=title,
                authors=authors_str,
                affiliations=affiliations_str
            )

            result = await self.llm_extractor.extract_with_fallback(prompt)

            if result:
                article_doc['semantic_enrichment'] = {
                    "research_domain": result.get('research_domain', 'organism'),
                    "evidence_level": result.get('evidence_level', 'medium'),
                    "study_phase": result.get('study_phase', 'preclinical'),
                    "clinical_relevance": result.get('clinical_relevance', 'low'),
                    "translational_potential": result.get('translational_potential', 'medium')
                }

        except Exception as e:
            logger.error(f"Error enriqueciendo metadatos: {e}")

    def _calculate_quality_score(self, article_doc: Dict) -> float:
        """Calcula score de calidad del documento"""
        score = 0.0

        # Metadatos básicos (0.3)
        if article_doc['publication_info'].get('title'):
            score += 0.15
        if article_doc['identifiers'].get('doi'):
            score += 0.05
        if article_doc['identifiers'].get('pmid'):
            score += 0.05
        if article_doc['identifiers'].get('pmcid'):
            score += 0.05

        # Contenido (0.3)
        abstract = article_doc['content']['abstract'].get('full_text', '')
        if abstract and len(abstract) > 100:
            score += 0.15

        sections = article_doc['content'].get('sections', {})
        if len(sections) >= 4:
            score += 0.15
        elif len(sections) >= 2:
            score += 0.10

        # Autores y afiliaciones (0.1)
        if len(article_doc.get('authors', [])) > 0:
            score += 0.05
        if len(article_doc.get('affiliations', [])) > 0:
            score += 0.05

        # Entidades extraídas (0.15)
        if len(article_doc['biological_entities'].get('organisms', [])) > 0:
            score += 0.05
        if len(article_doc['biological_entities'].get('genes', [])) > 0:
            score += 0.05
        if len(article_doc['keywords'].get('llm_generated_keywords', [])) > 0:
            score += 0.05

        # Detalles experimentales (0.1)
        if article_doc['experimental_details'].get('study_design'):
            score += 0.05
        if len(article_doc['experimental_details'].get('experiments', [])) > 0:
            score += 0.05

        # Extras (0.05)
        if len(article_doc.get('figures', [])) > 0:
            score += 0.025
        if len(article_doc.get('tables', [])) > 0:
            score += 0.025

        return min(score, 1.0)

    def _calculate_completeness(self, article_doc: Dict) -> float:
        """Calcula completitud del documento"""
        fields_to_check = [
            ('identifiers', 'doi'),
            ('identifiers', 'pmid'),
            ('identifiers', 'pmcid'),
            ('publication_info', 'title'),
            ('publication_info', 'journal', 'name'),
            ('content', 'abstract', 'full_text'),
            ('authors',),
            ('affiliations',),
            ('keywords', 'llm_generated_keywords'),
            ('biological_entities', 'organisms'),
            ('experimental_details', 'study_design'),
            ('space_context', 'space_relevance'),
            ('figures',),
            ('tables',)
        ]

        filled = 0
        for field_path in fields_to_check:
            try:
                value = article_doc
                for key in field_path:
                    value = value[key]

                if value and (not isinstance(value, (list, dict)) or len(value) > 0):
                    filled += 1
            except (KeyError, TypeError):
                continue

        return filled / len(fields_to_check)

    def _extract_pmcid_from_url(self, url: str) -> Optional[str]:
        """Extrae PMCID de URL"""
        if 'pmc/articles/PMC' in url:
            match = re.search(r'PMC(\d+)', url)
            if match:
                return f"PMC{match.group(1)}"
        return None

    def close(self):
        """Cierra conexión a MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Conexión MongoDB cerrada")


async def main():
    """Función principal"""
    logger.info("=== Pipeline MongoDB con LLM Enhancement ===")

    # Configuración
    csv_path = "data/raw/SB_publication_PMC.csv"
    mongo_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')

    # Verificar APIs
    llm_apis = ['OPENAI_API_KEY', 'DEEPSEEK_API_KEY', 'GROQ_API_KEY']
    available = [api for api in llm_apis if os.getenv(api)]

    if not available:
        logger.warning("No hay APIs LLM configuradas. Funcionará con extracción básica.")
    else:
        logger.info(f"APIs LLM disponibles: {', '.join(available)}")

    # Inicializar pipeline
    pipeline = MongoDBPipeline(mongo_uri=mongo_uri)

    try:
        # Conectar a MongoDB
        pipeline.connect()

        # Procesar CSV (limitado a 5 para testing)
        logger.info(f"Procesando CSV: {csv_path}")
        await pipeline.process_csv(csv_path, limit=607)

        # Estadísticas finales
        total_docs = pipeline.collection.count_documents({})
        logger.info(f"\n=== ESTADÍSTICAS FINALES ===")
        logger.info(f"Total documentos en MongoDB: {total_docs}")

        # Promedios
        pipeline_results = pipeline.collection.aggregate([
            {
                "$group": {
                    "_id": None,
                    "avg_quality": {"$avg": "$metadata.quality_score"},
                    "avg_completeness": {"$avg": "$metadata.data_completeness"},
                    "llm_extracted_count": {
                        "$sum": {"$cond": ["$metadata.llm_extracted", 1, 0]}
                    }
                }
            }
        ])

        for result in pipeline_results:
            logger.info(f"Calidad promedio: {result.get('avg_quality', 0):.2f}")
            logger.info(f"Completitud promedio: {result.get('avg_completeness', 0):.2f}")
            logger.info(f"Extraídos con LLM: {result.get('llm_extracted_count', 0)}")

        # Muestra de documento
        sample = pipeline.collection.find_one()
        if sample:
            logger.info(f"\n=== MUESTRA DE DOCUMENTO ===")
            logger.info(f"PMCID: {sample['identifiers']['pmcid']}")
            logger.info(f"Título: {sample['publication_info']['title'][:80]}...")
            logger.info(f"Calidad: {sample['metadata']['quality_score']:.2f}")
            logger.info(f"Secciones: {len(sample['content']['sections'])}")
            logger.info(f"Organismos: {len(sample['biological_entities']['organisms'])}")
            logger.info(f"Keywords LLM: {len(sample['keywords']['llm_generated_keywords'])}")

    except Exception as e:
        logger.error(f"Error en pipeline: {e}")
        raise
    finally:
        pipeline.close()


if __name__ == "__main__":
    asyncio.run(main())
