import pytest
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ServerSelectionTimeoutError
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "space_biology")

client = AsyncIOMotorClient(MONGO_URI)
db = client[MONGO_DB]


async def check_connection():
    """Verifica si MongoDB está accesible."""
    try:
        await client.admin.command("ping")
        return True
    except ServerSelectionTimeoutError:
        return False


@pytest.mark.asyncio
async def test_mongo_connection():
    """Prueba que MongoDB esté disponible"""
    assert await check_connection() is True


@pytest.mark.asyncio
async def test_insert_and_find_document():
    """Prueba insertar y recuperar un documento"""
    collection = db["test_collection"]

    # Documento de prueba
    doc = {"title": "Space Biology Test", "field": "Astrobiology"}
    result = await collection.insert_one(doc)
    assert result.inserted_id is not None

    # Buscar el documento
    found = await collection.find_one({"_id": result.inserted_id})
    assert found is not None
    assert found["title"] == "Space Biology Test"

    # Limpieza (opcional)
    await collection.delete_one({"_id": result.inserted_id})
