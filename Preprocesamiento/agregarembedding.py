import json
import re
from pymongo import MongoClient
import os
import logging

logger = logging.getLogger(__name__)


class MongoDBPipeline:
    """Pipeline completo de extracción y carga a MongoDB"""

    def __init__(self, mongo_uri: str = None, database: str = "space_biology"):
        self.mongo_uri = mongo_uri or os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = database
        self.client = None
        self.db = None
        self.collection = None

    def connect(self):
        """Conecta a MongoDB"""
        try:
            self.client = MongoClient(self.mongo_uri)
            self.db = self.client[self.database_name]
            self.collection = self.db['articles']
            logger.info(f"Conectado a MongoDB: {self.database_name}")
        except Exception as e:
            logger.error(f"Error conectando a MongoDB: {e}")
            raise

    def save_embeddings(self, embeddings_json_path: str):
        """Guarda embeddings y pmcid en la base de datos"""
        with open(embeddings_json_path, "r", encoding="utf-8") as f:
            embeddings_data = json.load(f)

        for record in embeddings_data:
            pmc_id = record.get("PMC_ID")
            vector_str = record.get("Vector")

            if not pmc_id or not vector_str:
                logger.warning(f"Registro inválido: {record}")
                continue

            try:
                vector = json.loads(vector_str.replace("'", '"'))
            except json.JSONDecodeError as e:
                logger.error(f"Error al convertir vector para PMC_ID={pmc_id}: {e}")
                continue

            # Buscar por pmcid primero, y si no, por URL como respaldo
            query = {
                "$or": [
                    {"identifiers.pmcid": pmc_id},
                    {"identifiers.url": {"$regex": pmc_id, "$options": "i"}}
                ]
            }

            article = self.collection.find_one(query)

            if not article:
                logger.warning(f"No se encontró artículo para PMC_ID={pmc_id}")
                continue

            update_doc = {
                "$set": {
                    "embeddings.abstract": vector,
                    "identifiers.pmcid": pmc_id  # asegurar pmcid correcto
                }
            }

            result = self.collection.update_one({"_id": article["_id"]}, update_doc)
            if result.modified_count > 0:
                logger.info(f"✅ Actualizado artículo PMC_ID={pmc_id}")
            else:
                logger.info(f"ℹ️ Artículo PMC_ID={pmc_id} ya estaba actualizado")


import os
import logging

# Configuración básica de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def main():
    """Función principal para ejecutar la carga de embeddings"""

    # Ruta al JSON con embeddings
    embeddings_json_path = os.getenv('EMBEDDINGS_JSON_PATH', '../embeddings.json')

    # Crear pipeline y conectar a MongoDB
    pipeline = MongoDBPipeline()
    pipeline.connect()

    # Guardar embeddings en la base de datos
    pipeline.save_embeddings(embeddings_json_path)


if __name__ == "__main__":
    main()
