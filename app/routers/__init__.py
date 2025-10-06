"""
Routers module
"""

from .search import router as search_router
from .articles import router as articles_router
from .analytics import router as analytics_router
from .filters import filters_router
from .ai import ai_router

__all__ = [
    'search_router',
    'articles_router',
    'analytics_router',
    'filters_router',
    'ai_router'
]

# ===== scripts/create_indexes.py =====
"""
Script para crear índices en MongoDB
Ejecutar una sola vez después de crear la base de datos
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "space_biology")


async def create_indexes():
    """Crea todos los índices necesarios"""

    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    articles = db.articles

    print("Creando índices para colección 'articles'...")

    # 1. Índice de texto completo para búsqueda keyword
    try:
        await articles.create_index([
            ("publication_info.title", "text"),
            ("content.abstract.full_text", "text"),
            ("keywords.all_keywords_normalized", "text")
        ], name="text_search_index")
        print("✅ Índice de texto creado")
    except Exception as e:
        print(f"⚠️  Índice de texto: {e}")

    # 2. Índices para filtros
    try:
        await articles.create_index([("publication_info.dates.published", 1)])
        print("✅ Índice de fechas creado")
    except Exception as e:
        print(f"⚠️  Índice de fechas: {e}")

    try:
        await articles.create_index([("biological_entities.organisms.scientific_name", 1)])
        print("✅ Índice de organismos creado")
    except Exception as e:
        print(f"⚠️  Índice de organismos: {e}")

    try:
        await articles.create_index([("experimental_details.conditions.name", 1)])
        print("✅ Índice de condiciones creado")
    except Exception as e:
        print(f"⚠️  Índice de condiciones: {e}")

    try:
        await articles.create_index([("publication_info.journal.name", 1)])
        print("✅ Índice de journals creado")
    except Exception as e:
        print(f"⚠️  Índice de journals: {e}")

    try:
        await articles.create_index([("space_context.mission.name", 1)])
        print("✅ Índice de misiones creado")
    except Exception as e:
        print(f"⚠️  Índice de misiones: {e}")

    # 3. Índices compuestos para búsquedas complejas
    try:
        await articles.create_index([
            ("biological_entities.organisms.scientific_name", 1),
            ("publication_info.dates.published", -1)
        ])
        print("✅ Índice compuesto organismo-fecha creado")
    except Exception as e:
        print(f"⚠️  Índice compuesto: {e}")

    # 4. Índices para identificadores
    try:
        await articles.create_index([("identifiers.pmcid", 1)], unique=True, sparse=True)
        await articles.create_index([("identifiers.pmid", 1)], sparse=True)
        await articles.create_index([("identifiers.doi", 1)], sparse=True)
        print("✅ Índices de identificadores creados")
    except Exception as e:
        print(f"⚠️  Índices de identificadores: {e}")

    # 5. Índice de quality score para ordenamiento
    try:
        await articles.create_index([("metadata.quality_score", -1)])
        print("✅ Índice de quality score creado")
    except Exception as e:
        print(f"⚠️  Índice de quality score: {e}")

    print("\n📊 Índices de búsqueda:")
    indexes = await articles.list_indexes().to_list(length=None)
    for idx in indexes:
        print(f"  - {idx['name']}")

    # Índices para colección de búsquedas
    searches = db.searches

    print("\nCreando índices para colección 'searches'...")

    try:
        await searches.create_index([("user_id", 1), ("timestamp", -1)])
        await searches.create_index([("user_id", 1), ("type", 1)])
        print("✅ Índices de búsquedas creados")
    except Exception as e:
        print(f"⚠️  Índices de búsquedas: {e}")

    print("\n✨ Proceso completado!")

    client.close()


async def create_vector_index():
    """
    Crear índice vectorial (requiere MongoDB Atlas con Vector Search)

    NOTA: Este índice debe crearse manualmente en MongoDB Atlas UI:
    1. Ir a Database -> Search Indexes
    2. Crear nuevo index con configuración:

    {
      "mappings": {
        "dynamic": true,
        "fields": {
          "embeddings": {
            "type": "knnVector",
            "dimensions": 1536,
            "similarity": "cosine"
          }
        }
      }
    }
    """
    print("\n⚠️  NOTA IMPORTANTE:")
    print("El índice vectorial debe crearse manualmente en MongoDB Atlas.")
    print("Ver instrucciones en el código de create_vector_index()")


if __name__ == "__main__":
    print("🚀 Iniciando creación de índices...")
    asyncio.run(create_indexes())
    asyncio.run(create_vector_index())
