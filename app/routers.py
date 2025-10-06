"""
Configuración de la aplicación
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Configuración general de la aplicación"""

    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Space Biology Knowledge Engine"

    # MongoDB
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "space_biology")

    # Colecciones
    ARTICLES_COLLECTION: str = "articles"
    SEARCHES_COLLECTION: str = "searches"
    USERS_COLLECTION: str = "users"

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Embeddings
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1536

    # Búsqueda
    DEFAULT_SEARCH_LIMIT: int = 10
    MAX_SEARCH_LIMIT: int = 100

    # Cache
    CACHE_TTL_SECONDS: int = 3600

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Obtiene configuración (singleton)"""
    return Settings()


settings = get_settings()