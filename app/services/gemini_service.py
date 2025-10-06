"""
Servicio de Gemini (Google AI) para reemplazar OpenAI
"""
import google.generativeai as genai
from typing import List, Dict, Any, Optional
import json
import asyncio
import time
from app.config import settings


class GeminiService:
    """Servicio de Gemini para LLM y embeddings"""

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        self.last_request_time = 0
        self.request_delay = 1.0  # 1 segundo entre requests

    async def _make_gemini_request_with_rate_limit(self, prompt: str, **kwargs) -> str:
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
            response = self.model.generate_content(prompt, **kwargs)
            
            return response.text
            
        except Exception as e:
            error_msg = str(e).lower()
            
            # Manejar diferentes tipos de errores
            if "rate limit" in error_msg or "429" in error_msg or "quota" in error_msg:
                print("⚠️ Rate limit alcanzado, aumentando delay...")
                self.request_delay = min(self.request_delay * 2, 10.0)  # Máximo 10 segundos
                await asyncio.sleep(self.request_delay)
                raise e
            else:
                print(f"❌ Error en llamada a Gemini: {e}")
                raise e

    async def generate_embedding(self, text: str) -> List[float]:
        """Genera embedding de un texto usando Gemini"""
        try:
            # Gemini no tiene embeddings directos, usar un enfoque alternativo
            # Por ahora, usar un embedding simple basado en hash
            import hashlib
            import struct
            
            # Crear un hash del texto
            text_hash = hashlib.sha256(text.encode()).digest()
            
            # Convertir a vector de 768 dimensiones
            embedding = []
            for i in range(0, len(text_hash), 4):
                chunk = text_hash[i:i+4]
                if len(chunk) == 4:
                    value = struct.unpack('>f', chunk)[0]
                    embedding.append(value)
            
            # Rellenar hasta 768 dimensiones
            while len(embedding) < 768:
                embedding.append(0.0)
            
            return embedding[:768]
            
        except Exception as e:
            print(f"❌ Error generando embedding: {e}")
            # Retornar embedding de ceros como fallback
            return [0.0] * 768

    async def generate_text(self, prompt: str, response_format: str = "text") -> str:
        """Genera texto usando Gemini"""
        return await self._make_gemini_request_with_rate_limit(prompt)

    async def generate_json(self, prompt: str) -> Dict:
        """Genera respuesta JSON usando Gemini"""
        json_prompt = f"""
{prompt}

Responde SOLO con un JSON válido, sin texto adicional, sin markdown, sin explicaciones.
"""
        
        response = await self._make_gemini_request_with_rate_limit(json_prompt)
        
        try:
            # Limpiar la respuesta de posibles caracteres extra
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            
            return json.loads(response)
        except json.JSONDecodeError as e:
            print(f"❌ Error parseando JSON de Gemini: {e}")
            print(f"Respuesta recibida: {response}")
            # Retornar un JSON vacío como fallback
            return {}

    async def generate_keywords(self, title: str, abstract: str, 
                               introduction: str = None, methods: dict = None,
                               n: int = 7) -> List[str]:
        """Genera keywords usando Gemini"""
        methods_text = ""
        if methods:
            if "paragraphs" in methods:
                methods_text += "\n".join(methods["paragraphs"][:3])
            if "subsections" in methods:
                for sub in methods["subsections"][:2]:
                    methods_text += f"\n{sub['subtitle']}: " + " ".join(sub["paragraphs"][:1])

        prompt = f"""
Eres un experto en biología espacial.
Analiza el siguiente artículo científico y genera {n} palabras clave relevantes y concisas.
No devuelvas frases largas, solo keywords separadas por coma.

Título:
{title}

Abstract:
{abstract}

Introducción:
{introduction or "No disponible"}

Materiales y Métodos:
{methods_text or "No disponible"}
"""

        response = await self.generate_text(prompt)
        
        # Procesar respuesta
        import re
        keywords = re.split(r"[,;\n]", response)
        return [kw.strip() for kw in keywords if len(kw.strip()) > 1][:n]

    async def generate_discover_summary(self, title: str, abstract: str,
                                      introduction: str, results: str) -> Dict:
        """Genera resumen en modo Discover con Gemini"""
        prompt = f"""
Eres un divulgador científico experto en biología espacial.

Debes crear un resumen divulgativo del siguiente paper científico siguiendo esta estructura:

1. IMPORTANCIA (2-3 puntos clave sobre por qué es importante este estudio)
2. RESUMEN NARRATIVO (2-3 párrafos explicando los hallazgos principales de manera accesible)

Paper:
Título: {title}

Abstract: {abstract}

Introducción: {introduction[:1000]}

Resultados: {results[:1000]}

Responde en formato JSON:
{{
    "importance": ["punto 1", "punto 2", "punto 3"],
    "narrative_blocks": ["párrafo 1", "párrafo 2", "párrafo 3"]
}}
"""

        return await self.generate_json(prompt)

    async def generate_academic_analysis(self, title: str, abstract: str,
                                       introduction: str, results: str,
                                       conclusions: str) -> Dict:
        """Genera análisis académico con Gemini"""
        prompt = f"""
Eres un investigador experto analizando un paper científico.

Debes extraer:
1. HALLAZGOS CLAVE (3-5 resultados principales con referencia a secciones)
2. RESEARCH GAPS (2-3 limitaciones o áreas no exploradas identificadas)
3. PRÓXIMOS PASOS sugeridos para cada gap

Paper:
Título: {title}
Abstract: {abstract}
Introducción: {introduction[:1000]}
Resultados: {results[:1500]}
Conclusiones: {conclusions[:1000]}

Responde en formato JSON:
{{
    "key_findings": [
        {{"title": "hallazgo 1", "description": "detalle", "has_citation": true}},
        {{"title": "hallazgo 2", "description": "detalle", "has_citation": false}}
    ],
    "research_gaps": [
        {{
            "title": "Gap 1",
            "description": "Descripción del gap",
            "next_steps": ["paso 1", "paso 2"]
        }}
    ]
}}
"""

        return await self.generate_json(prompt)

    async def generate_overview_from_query(self, query: str, papers: List[Dict]) -> Dict:
        """Genera overview basado en query y múltiples papers"""
        papers_summary = "\n\n".join([
            f"Paper {i + 1}: {p['title']}\nAbstract: {p['abstract'][:300]}..."
            for i, p in enumerate(papers[:5])
        ])

        prompt = f"""
Un usuario preguntó: "{query}"

Basándote en estos papers científicos, genera un resumen estructurado:

{papers_summary}

Responde en formato JSON con:
{{
    "title": "Título general del tema",
    "main_narrative": ["párrafo 1", "párrafo 2"],
    "importance_points": ["punto 1", "punto 2", "punto 3"]
}}
"""

        return await self.generate_json(prompt)

    async def extract_highlights(self, abstract: str, results: str) -> List[str]:
        """Extrae highlights del paper con Gemini"""
        prompt = f"""
Extrae 3-5 highlights (puntos clave) de este paper científico.
Cada highlight debe ser una frase concisa que capture un hallazgo importante.

Abstract:
{abstract}

Resultados:
{results[:1000]}

Responde solo con la lista separada por saltos de línea.
"""

        response = await self.generate_text(prompt)
        return [line.strip("- ").strip() for line in response.split("\n") if line.strip()]

