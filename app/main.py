"""
===============================================================================
🌌 Proyecto: AstroBioHubb - Space Biology Knowledge Engine
📂 Archivo: main.py
🎯 Propósito:
    Este archivo define el punto de entrada principal de la aplicación FastAPI
    que impulsa el backend del proyecto AstroBioHubb. Gestiona la inicialización
    del servidor, la conexión a MongoDB, la configuración de middleware, el
    registro de routers y los endpoints globales de salud y diagnóstico.

👨‍💻 Autor: Eliazar Noa Llascanoa
🏢 Empresa/Organización: Universidad Nacional de San Agustín / Proyecto AstroBioHubb
🗓️ Fecha de creación: 04/10/2025
🧩 Versión: 1.0.0
🛠️ Última modificación: 04/10/2025
===============================================================================
"""

# ==============================================================================
# 📦 Importaciones de librerías estándar y externas
# ==============================================================================

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from typing import Optional

# Importación de FastAPI y componentes esenciales
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Cliente asíncrono de MongoDB
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ServerSelectionTimeoutError

# Respuestas personalizadas de Starlette (usadas en handlers)
from starlette.responses import JSONResponse

# Configuración de variables de entorno y parámetros del proyecto
from app.config import settings

# Routers principales de la aplicación
from app.routers import search, articles, analytics, filters_router, ai_router


# ==============================================================================
# 🔧 Configuración de logging global
# ==============================================================================

# Se establece el formato general del log, con hora, nivel y mensaje.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

# Se crea el logger principal de la aplicación.
logger = logging.getLogger("astrobiohubb-api")

# Variable global para calcular el tiempo de actividad (uptime)
APP_START_TIME = time.time()


# ==============================================================================
# ⚙️ Ciclo de vida de la aplicación (inicio y cierre)
# ==============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestiona el ciclo de vida de la aplicación.

    🔹 Al iniciar:
        - Crea una conexión asíncrona a MongoDB usando motor.
        - Valida la conexión mediante un comando "ping".

    🔹 Al cerrar:
        - Cierra correctamente la conexión con MongoDB.

    Este patrón asegura que la base de datos esté disponible antes
    de aceptar solicitudes, y que los recursos se liberen correctamente.
    """
    logger.info("🟢 Iniciando aplicación y estableciendo conexión con MongoDB...")

    # Opciones de configuración para la conexión a MongoDB
    mongo_options = {
        "serverSelectionTimeoutMS": 5000,
        "connectTimeoutMS": 10000,
        "socketTimeoutMS": None,
        "maxPoolSize": 50,
        "minPoolSize": 1,
    }

    # Inicializa el cliente MongoDB y lo almacena en el estado global de la app
    client = AsyncIOMotorClient(settings.MONGODB_URI, **mongo_options)
    app.state.mongodb_client = client
    app.state.db = client[settings.DATABASE_NAME]

    # Verifica la conexión antes de continuar
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=5.0)
        logger.info(f"✅ Conectado exitosamente a MongoDB: {settings.DATABASE_NAME}")
    except Exception as exc:
        logger.exception("❌ Falló la conexión a MongoDB: %s", exc)
        raise RuntimeError("🚨 No se pudo conectar a MongoDB. Abortando aplicación.") from exc

    # Bloque de ejecución principal
    try:
        yield
    finally:
        # Cierra la conexión al finalizar el ciclo de vida
        logger.info("🔌 Cerrando conexión MongoDB...")
        client.close()
        logger.info("✅ Conexión cerrada correctamente.")


# ==============================================================================
# 🚀 Creación e inicialización de la aplicación FastAPI
# ==============================================================================

# Se crea la instancia principal de la aplicación FastAPI.
# Esta incluye metadatos, versión y la gestión del ciclo de vida (lifespan).
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API REST para búsqueda y análisis de investigaciones en biología espacial",
    version=settings.VERSION,
    lifespan=lifespan,
    debug=settings.DEBUG,
)


# ==============================================================================
# 🌍 Configuración de CORS (Cross-Origin Resource Sharing)
# ==============================================================================

# Permite el acceso a la API desde dominios externos, útil para el frontend React.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================================================================
# 🧩 Dependencias comunes
# ==============================================================================

def get_db(request: Request):
    """
    Devuelve la conexión activa a la base de datos MongoDB.

    Si no existe una conexión activa (por ejemplo, si el servidor no la inició correctamente),
    se lanza una excepción HTTP 503 para indicar que la base de datos no está disponible.
    """
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available")
    return db


# ==============================================================================
# 📡 Registro de Routers
# ==============================================================================

# Cada router representa un módulo funcional de la API:
# - search: búsqueda de papers
# - articles: información de artículos
# - analytics: estadísticas y métricas
# - filters: filtros de búsqueda
# - ai: integración con modelos de IA (ej. LLMs)
routers = [
    (search.router, "search", "Search"),
    (articles.router, "articles", "Articles"),
    (analytics.router, "analytics", "Analytics"),
    (filters_router, "filters", "Filters"),
    (ai_router, "ai", "AI"),
]

# Registro dinámico de routers para mayor escalabilidad
for router, prefix, tag in routers:
    app.include_router(router, prefix=f"{settings.API_V1_STR}/{prefix}", tags=[tag])


# ==============================================================================
# 🏠 Endpoint raíz (información general del servicio)
# ==============================================================================

@app.get("/", tags=["Root"])
async def root():
    """
    Endpoint principal del servicio.

    Retorna información básica del estado operativo de la API,
    incluyendo su nombre, versión, estado y tiempo de actividad.
    """
    uptime = round(time.time() - APP_START_TIME, 2)
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "operational",
        "uptime_seconds": uptime,
        "docs_url": "/docs",
        "openapi_url": "/openapi.json",
    }


# ==============================================================================
# 💓 Endpoints de salud (health checks)
# ==============================================================================

@app.get("/health", tags=["Health"])
async def health(request: Request):
    """
    Verifica el estado general del servicio y la conexión con MongoDB.
    Se utiliza para monitoreo en entornos de producción (e.g. Kubernetes).
    """
    client: Optional[AsyncIOMotorClient] = getattr(request.app.state, "mongodb_client", None)
    if not client:
        return JSONResponse(status_code=503, content={"status": "unhealthy", "database": "disconnected"})

    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=2.0)
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        logger.warning("⚠️ Health check: DB ping failed → %s", exc)
        return JSONResponse(status_code=503, content={"status": "unhealthy", "database": "disconnected"})


@app.get("/health/liveness", tags=["Health"])
def liveness():
    """
    Comprueba si el servicio está vivo (respondiendo peticiones).
    No realiza verificación de base de datos.
    """
    return {"status": "alive"}


@app.get("/health/readiness", tags=["Health"])
async def readiness(request: Request):
    """
    Verifica si el servicio está listo para recibir tráfico (base de datos disponible).
    """
    client: Optional[AsyncIOMotorClient] = getattr(request.app.state, "mongodb_client", None)
    if not client:
        return JSONResponse(status_code=503, content={"ready": False})
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=2.0)
        return {"ready": True}
    except Exception:
        return JSONResponse(status_code=503, content={"ready": False})


# ==============================================================================
# ⚠️ Manejadores globales de errores
# ==============================================================================

@app.exception_handler(ServerSelectionTimeoutError)
async def mongo_timeout_handler(request: Request, exc: ServerSelectionTimeoutError):
    """
    Captura errores específicos relacionados con tiempo de espera de MongoDB.
    Devuelve una respuesta HTTP 503 cuando la base de datos no responde a tiempo.
    """
    logger.error("❌ MongoDB timeout: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "MongoDB unavailable"})


@app.middleware("http")
async def global_exception_handler(request: Request, call_next):
    """
    Middleware global para capturar errores no manejados.

    Garantiza que cualquier excepción inesperada sea registrada y que
    el cliente reciba una respuesta coherente con código 500.
    """
    try:
        return await call_next(request)
    except Exception as e:
        logger.exception("🔥 Unhandled error: %s", e)
        return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


# ==============================================================================
# ▶️ Ejecución directa del servidor (modo desarrollo)
# ==============================================================================

if __name__ == "__main__":
    import uvicorn

    logger.info("🚀 Iniciando AstroBioHubb API (modo directo)...")
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
