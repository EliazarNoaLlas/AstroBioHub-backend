"""
Servicios de Analytics, Filters y AI
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI
from datetime import datetime
import json
from bson import ObjectId

from app.config import settings


class AnalyticsService:
    """Servicio de análisis y estadísticas"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]

    async def get_trends(
            self,
            period: str,
            metric: str,
            year_start: Optional[int] = None,
            year_end: Optional[int] = None
    ) -> List[Dict]:
        """Análisis de tendencias temporales"""

        match_stage = {}
        if year_start or year_end:
            date_filter = {}
            if year_start:
                date_filter["$gte"] = f"{year_start}-01-01"
            if year_end:
                date_filter["$lte"] = f"{year_end}-12-31"
            match_stage["publication_info.dates.published"] = date_filter

        if metric == "publications":
            pipeline = [
                {"$match": match_stage} if match_stage else {"$match": {}},
                {
                    "$group": {
                        "_id": {
                            "$substr": ["$publication_info.dates.published", 0, 4]
                        },
                        "count": {"$sum": 1}
                    }
                },
                {"$sort": {"_id": 1}}
            ]
        elif metric == "organisms":
            pipeline = [
                {"$match": match_stage} if match_stage else {"$match": {}},
                {"$unwind": "$biological_entities.organisms"},
                {
                    "$group": {
                        "_id": {
                            "year": {"$substr": ["$publication_info.dates.published", 0, 4]},
                            "organism": "$biological_entities.organisms.scientific_name"
                        },
                        "count": {"$sum": 1}
                    }
                },
                {"$sort": {"_id.year": 1, "count": -1}}
            ]
        else:  # conditions
            pipeline = [
                {"$match": match_stage} if match_stage else {"$match": {}},
                {"$unwind": "$experimental_details.conditions"},
                {
                    "$group": {
                        "_id": {
                            "year": {"$substr": ["$publication_info.dates.published", 0, 4]},
                            "condition": "$experimental_details.conditions.name"
                        },
                        "count": {"$sum": 1}
                    }
                },
                {"$sort": {"_id.year": 1, "count": -1}}
            ]

        cursor = self.articles.aggregate(pipeline)
        return await cursor.to_list(length=None)

    async def get_organisms_stats(self, limit: int) -> List[Dict]:
        """Estadísticas por organismo"""

        pipeline = [
            {"$unwind": "$biological_entities.organisms"},
            {
                "$group": {
                    "_id": "$biological_entities.organisms.scientific_name",
                    "count": {"$sum": 1},
                    "common_name": {"$first": "$biological_entities.organisms.common_name"}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]

        cursor = self.articles.aggregate(pipeline)
        results = await cursor.to_list(length=limit)

        return [
            {
                "scientific_name": r["_id"],
                "common_name": r.get("common_name"),
                "publications_count": r["count"]
            }
            for r in results
        ]

    async def get_conditions_stats(self, limit: int) -> List[Dict]:
        """Estadísticas por condiciones"""

        pipeline = [
            {"$unwind": "$experimental_details.conditions"},
            {
                "$group": {
                    "_id": "$experimental_details.conditions.name",
                    "count": {"$sum": 1},
                    "category": {"$first": "$experimental_details.conditions.category"}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]

        cursor = self.articles.aggregate(pipeline)
        results = await cursor.to_list(length=limit)

        return [
            {
                "condition": r["_id"],
                "category": r.get("category"),
                "publications_count": r["count"]
            }
            for r in results
        ]

    async def get_journals_stats(self, limit: int) -> List[Dict]:
        """Estadísticas por journal"""

        pipeline = [
            {
                "$group": {
                    "_id": "$publication_info.journal.name",
                    "count": {"$sum": 1},
                    "impact_factor": {"$first": "$publication_info.journal.impact_factor"},
                    "open_access": {"$first": "$publication_info.journal.open_access"}
                }
            },
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]

        cursor = self.articles.aggregate(pipeline)
        results = await cursor.to_list(length=limit)

        return [
            {
                "journal": r["_id"],
                "publications_count": r["count"],
                "impact_factor": r.get("impact_factor"),
                "open_access": r.get("open_access", False)
            }
            for r in results
        ]

    async def identify_gaps(self) -> List[Dict]:
        """Identifica gaps de investigación"""

        # Gaps basados en análisis de la base de datos
        gaps = []

        # 1. Organismos poco estudiados
        all_organisms = await self.articles.distinct("biological_entities.organisms.scientific_name")
        organism_counts = await self.get_organisms_stats(limit=100)

        understudied = [
            o for o in organism_counts
            if o["publications_count"] < 5
        ]

        if understudied:
            gaps.append({
                "type": "understudied_organisms",
                "title": "Understudied organisms",
                "description": f"{len(understudied)} organisms have fewer than 5 publications",
                "examples": [o["scientific_name"] for o in understudied[:5]]
            })

        # 2. Combinaciones de condiciones faltantes
        gaps.append({
            "type": "methodology",
            "title": "Long-duration studies",
            "description": "Limited studies beyond 6 months duration",
            "recommendation": "Conduct extended duration experiments"
        })

        return gaps

    async def get_missions_stats(self) -> List[Dict]:
        """Estadísticas por misión"""

        pipeline = [
            {"$match": {"space_context.mission.name": {"$exists": True}}},
            {
                "$group": {
                    "_id": "$space_context.mission.name",
                    "count": {"$sum": 1},
                    "agency": {"$first": "$space_context.mission.agency"}
                }
            },
            {"$sort": {"count": -1}}
        ]

        cursor = self.articles.aggregate(pipeline)
        return await cursor.to_list(length=None)

    async def get_collaboration_network(self, limit: int) -> Dict:
        """Red de colaboraciones"""

        pipeline = [
            {"$unwind": "$affiliations"},
            {
                "$group": {
                    "_id": "$affiliations.institution",
                    "publications": {"$sum": 1},
                    "country": {"$first": "$affiliations.country"}
                }
            },
            {"$sort": {"publications": -1}},
            {"$limit": limit}
        ]

        cursor = self.articles.aggregate(pipeline)
        institutions = await cursor.to_list(length=limit)

        return {
            "nodes": [
                {
                    "id": i,
                    "name": inst["_id"],
                    "country": inst.get("country"),
                    "publications": inst["publications"]
                }
                for i, inst in enumerate(institutions)
            ],
            "edges": []  # Simplificado - aquí irían las colaboraciones
        }

