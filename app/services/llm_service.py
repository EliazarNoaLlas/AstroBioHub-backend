import re
from typing import List, Dict
import os
from app.services.gemini_service import GeminiService


class LLMService:
    def __init__(self, api_key: str = None):
        self.gemini_service = GeminiService()

    async def generate_keywords(self, title: str, abstract: str,
                          introduction: str = None, methods: dict = None,
                          n: int = 7) -> List[str]:
        """
        Genera keywords usando LLM basado en el contenido del paper
        """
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

        text_out = await self.gemini_service.generate_text(prompt)
        keywords = re.split(r"[,;\n]", text_out)
        return [kw.strip() for kw in keywords if len(kw.strip()) > 1]

    async def generate_discover_summary(self, title: str, abstract: str,
                                  introduction: str, results: str) -> Dict:
        """
        Genera resumen en modo Discover con estilo divulgativo
        """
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

        return await self.gemini_service.generate_json(prompt)

    async def generate_academic_analysis(self, title: str, abstract: str,
                                   introduction: str, results: str,
                                   conclusions: str) -> Dict:
        """
        Genera análisis académico con hallazgos clave y gaps de investigación
        """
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

        return await self.gemini_service.generate_json(prompt)

    async def generate_overview_from_query(self, query: str, papers: List[Dict]) -> Dict:
        """
        Genera overview basado en query y múltiples papers
        """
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

        return await self.gemini_service.generate_json(prompt)

    async def extract_highlights(self, abstract: str, results: str) -> List[str]:
        """
        Extrae highlights (3-5 puntos clave) del paper
        """
        prompt = f"""
        Extrae 3-5 highlights (puntos clave) de este paper científico.
        Cada highlight debe ser una frase concisa que capture un hallazgo importante.

        Abstract:
        {abstract}

        Resultados:
        {results[:1000]}

        Responde solo con la lista separada por saltos de línea.
        """

        text = await self.gemini_service.generate_text(prompt)
        return [line.strip("- ").strip() for line in text.split("\n") if line.strip()]