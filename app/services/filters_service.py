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


class FiltersService:
    """Servicio de filtros"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.articles = db[settings.ARTICLES_COLLECTION]

    async def get_suggestions(self, query: Optional[str] = None) -> Dict:
        """Sugerencias de filtros dinámicos"""

        suggestions = {}

        # Organismos
        organisms = await self.articles.distinct("biological_entities.organisms.scientific_name")
        if query:
            organisms = [o for o in organisms if query.lower() in o.lower()]
        suggestions["organisms"] = sorted(organisms)[:20]

        # Condiciones
        conditions = await self.articles.distinct("experimental_details.conditions.name")
        if query:
            conditions = [c for c in conditions if query.lower() in c.lower()]
        suggestions["conditions"] = sorted(conditions)[:20]

        # Journals
        journals = await self.articles.distinct("publication_info.journal.name")
        suggestions["journals"] = sorted(journals)[:20]

        # Años
        years_pipeline = [
            {
                "$group": {
                    "_id": None,
                    "min_year": {
                        "$min": {"$substr": ["$publication_info.dates.published", 0, 4]}
                    },
                    "max_year": {
                        "$max": {"$substr": ["$publication_info.dates.published", 0, 4]}
                    }
                }
            }
        ]

        cursor = self.articles.aggregate(years_pipeline)
        years_data = await cursor.to_list(length=1)

        if years_data:
            suggestions["year_range"] = {
                "min": int(years_data[0].get("min_year", 2000)),
                "max": int(years_data[0].get("max_year", datetime.now().year))
            }

        # Misiones
        missions = await self.articles.distinct("space_context.mission.name")
        suggestions["missions"] = sorted([m for m in missions if m])[:20]

        return suggestions

    async def get_predefined_filters(self) -> List[Dict]:
        """Filtros preconfigurados"""

        current_year = datetime.now().year

        return [
            {
                "name": "Recent Research (Last 5 Years)",
                "filters": {
                    "year_start": current_year - 5,
                    "year_end": current_year
                }
            },
            {
                "name": "Mouse Studies",
                "filters": {
                    "organisms": ["Mus musculus"]
                }
            },
            {
                "name": "Microgravity Research",
                "filters": {
                    "conditions": ["Microgravity"]
                }
            },
            {
                "name": "ISS Experiments",
                "filters": {
                    "mission": "ISS"
                }
            },
            {
                "name": "High Impact Journals",
                "filters": {
                    "journals": ["Nature", "Science", "Cell", "PLOS ONE"]
                }
            }
        ]
