# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    NEO4J_URI: str = "neo4j://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "12345678"
    NEO4J_DATABASE: str = "neo4j"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
