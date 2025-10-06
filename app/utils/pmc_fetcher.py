import requests
from typing import Optional
import time
from ..config import settings


class PMCFetcher:
    """Clase para descargar contenido desde PubMed Central"""

    def __init__(self):
        self.base_url = settings.NCBI_EFETCH_URL
        self.timeout = settings.NCBI_TIMEOUT
        self._last_request_time = 0
        self._min_request_interval = 0.34  # ~3 requests/second (NCBI limit)

    def _rate_limit(self):
        """Implementa rate limiting para cumplir políticas de NCBI"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time

        if time_since_last < self._min_request_interval:
            time.sleep(self._min_request_interval - time_since_last)

        self._last_request_time = time.time()

    def fetch_xml(self, pmcid: str) -> Optional[str]:
        """
        Descarga el XML de un artículo desde PMC

        Args:
            pmcid: ID de PMC (ej: "PMC4816698")

        Returns:
            Texto XML del artículo o None si falla
        """
        try:
            self._rate_limit()

            params = {
                "db": "pmc",
                "id": pmcid,
                "retmode": "xml"
            }

            response = requests.get(
                self.base_url,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()

            return response.text

        except requests.RequestException as e:
            print(f"Error fetching {pmcid}: {e}")
            return None

    def fetch_multiple(self, pmcids: list) -> dict:
        """
        Descarga múltiples artículos

        Args:
            pmcids: Lista de PMCIDs

        Returns:
            Diccionario {pmcid: xml_text}
        """
        results = {}

        for pmcid in pmcids:
            xml = self.fetch_xml(pmcid)
            if xml:
                results[pmcid] = xml

        return results

    @staticmethod
    def construct_figure_url(pmcid: str, fig_id: str) -> str:
        """Construye URL de figura en PMC"""
        return f"{settings.PMC_BASE_URL}/articles/{pmcid}/figure/{fig_id}/"

    @staticmethod
    def construct_table_url(pmcid: str, table_id: str) -> str:
        """Construye URL de tabla en PMC"""
        return f"{settings.PMC_BASE_URL}/articles/{pmcid}/table/{table_id}/"

    @staticmethod
    def construct_article_url(pmcid: str) -> str:
        """Construye URL del artículo completo"""
        return f"{settings.PMC_BASE_URL}/articles/{pmcid}/"
