# app/api/papers.py
from fastapi import APIRouter, Depends, HTTPException
from neo4j import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from app.api.deps import get_neo4j_session

router = APIRouter(tags=["papers"])

class PaperIn(BaseModel):
    title: str
    abstract: Optional[str] = None
    year: Optional[int] = None

class PaperOut(PaperIn):
    pass

@router.get("/", response_model=List[PaperOut])
async def list_papers(session: AsyncSession = Depends(get_neo4j_session)):
    # Usamos properties(p) -> devuelve mapa de propiedades limpio (fácil de serializar)
    query = "MATCH (p:Paper) RETURN properties(p) AS paper LIMIT 25"
    result = await session.run(query)
    records = await result.to_list()  # lista de Records
    papers = [r["paper"] for r in records]
    return papers

@router.post("/", response_model=PaperOut, status_code=201)
async def create_paper(paper: PaperIn, session: AsyncSession = Depends(get_neo4j_session)):
    query = "CREATE (p:Paper $props) RETURN properties(p) AS paper"
    # pasar parámetros como named kwargs
    result = await session.run(query, props=paper.dict())
    record = await result.single()
    if not record:
        raise HTTPException(status_code=500, detail="Error creando Paper en Neo4j")
    return record["paper"]
