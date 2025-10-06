# app/api/deps.py
from typing import AsyncGenerator
from fastapi import Request
from neo4j import AsyncSession
from app.core.config import settings

async def get_neo4j_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """
    Dependencia que provee una AsyncSession para cada request.
    Uso: session: AsyncSession = Depends(get_neo4j_session)
    """
    driver = request.app.state.neo4j_driver
    # especifica database si usas multibase
    async with driver.session(database=settings.NEO4J_DATABASE) as session:
        yield session
