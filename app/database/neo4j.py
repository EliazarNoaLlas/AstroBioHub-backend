# app/db/neo4j.py
from neo4j import AsyncGraphDatabase, AsyncDriver
from app.core.config import settings
import logging

async def create_neo4j_driver() -> AsyncDriver:
    """
    Crea y verifica el driver async.
    Lanza excepción si no puede conectar.
    """
    uri = settings.NEO4J_URI
    auth = (settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    driver = AsyncGraphDatabase.driver(uri, auth=auth)
    # Verifica conectividad (útil durante startup)
    await driver.verify_connectivity()
    logging.info("Neo4j driver creado y conectado a %s", uri)
    return driver
