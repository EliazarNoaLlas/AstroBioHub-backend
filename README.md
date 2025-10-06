# 🚀 AstroBioHubb

> **Plataforma inteligente para búsqueda y análisis de artículos científicos en biología espacial**

AstroBioHubb es una API avanzada que combina búsqueda semántica con análisis impulsado por IA para explorar la literatura científica en biología espacial. Integra múltiples metodologías de búsqueda, procesamiento con Google Gemini, y visualización de grafos de conocimiento.

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-4.4+-green.svg)](https://www.mongodb.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-teal.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Tabla de Contenidos

- [Características Principales](#-características-principales)
- [Arquitectura del Sistema](#-arquitectura-del-sistema)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [API Reference](#-api-reference)
- [Búsqueda Semántica](#-búsqueda-semántica)
- [Procesamiento con IA](#-procesamiento-con-ia)
- [Grafo de Conocimiento](#-grafo-de-conocimiento)
- [Ejemplos de Uso](#-ejemplos-de-uso)
- [Rendimiento](#-rendimiento)
- [Troubleshooting](#-troubleshooting)
- [Contribuciones](#-contribuciones)
- [Licencia](#-licencia)

---

## ✨ Características Principales

### 🔍 Búsqueda Avanzada
- **Búsqueda Híbrida**: Combina múltiples algoritmos para resultados óptimos
- **Búsqueda por Keywords**: Búsqueda tradicional basada en MongoDB
- **Búsqueda Semántica**: BM25 + expansión con WordNet (sin embeddings)
- **Filtros Avanzados**: Por organismo, año, revista, condiciones espaciales, misiones

### 🤖 Inteligencia Artificial
- **Procesamiento con Gemini**: Análisis automático de artículos científicos
- **Resúmenes Inteligentes**: Executive, técnico, educativo y estructurado
- **Extracción de Entidades**: Organismos, condiciones, conceptos biológicos
- **Insights Automáticos**: Hallazgos clave, implicaciones, limitaciones

### 🕸️ Visualización de Conocimiento
- **Grafo de Referencias**: Visualización interactiva de relaciones
- **Análisis de Colaboraciones**: Mapeo de autores y conexiones
- **Exploración Temática**: Identificación de conceptos emergentes
- **Navegación Intuitiva**: Interfaz visual drag-and-drop

### 📊 Análisis y Métricas
- **Análisis Académico**: Generación de overviews comprehensivos
- **Detección de Gaps**: Identificación de brechas de investigación
- **Papers Relacionados**: Recomendaciones basadas en similitud
- **Métricas de Calidad**: Scoring avanzado de relevancia

---
## 🏗️ Imagenes de Prueba del API REST 

![img.png](img.png)
![img_1.png](img_1.png)
![img_2.png](img_2.png)
![img_3.png](img_3.png)
![img_4.png](img_4.png)
![img_5.png](img_5.png)
![img_6.png](img_6.png)

## 🏗️ Imagenes de Prueba del API REST  con el FRONT END
![img_7.png](img_7.png)
![img_8.png](img_8.png)
![img_9.png](img_9.png)
![img_10.png](img_10.png)
![img_11.png](img_11.png)

## 🏗️ Arquitectura del Sistema

```
app/
│   config.py                    # Configuración global
│   main.py                      # Punto de entrada de la aplicación
│   routers.py                   # Registro de routers
│   __init__.py
│   
├───api/                         # Dependencias de API
│       deps.py                  # Inyección de dependencias
│       papers.py                # Endpoints de papers
│       
├───core/                        # Núcleo de la aplicación
│       config.py                # Configuración core
│       __init__.py
│       
├───database/                    # Conectores de base de datos
│       neo4j.py                 # Conexión Neo4j
│       __init__.py
│       
├───models/                      # Modelos de datos
│       responses.py             # Modelos de respuesta
│       schemas.py               # Schemas Pydantic
│       __init__.py
│       
├───routers/                     # Endpoints de la API
│       ai.py                    # Endpoints de IA
│       analytics.py             # Endpoints de analytics
│       articles.py              # Endpoints de artículos
│       filters.py               # Endpoints de filtros
│       search.py                # Endpoints de búsqueda
│       __init__.py
│       
├───services/                    # Lógica de negocio
│       ai_service.py            # Servicio de IA
│       analytics_service.py    # Servicio de analytics
│       article_service.py       # Servicio de artículos
│       articles_api.http        # Tests HTTP
│       filters_service.py       # Servicio de filtros
│       gemini_service.py        # Integración Gemini
│       llm_service.py           # Servicio LLM general
│       overview_generator.py   # Generador de overviews
│       paper_processor.py       # Procesador de papers
│       search_service.py        # Servicio de búsqueda
│       __init__.py
│       
└───utils/                       # Utilidades
        pmc_fetcher.py           # Descarga de PMC
        xml_parser.py            # Parser XML
        __init__.py
```

---

## 🚀 Instalación

### Requisitos Previos

- Python 3.8 o superior
- MongoDB 4.4 o superior
- Google Gemini API Key

### Instalación Rápida

```bash
# 1. Clonar el repositorio
git clone https://github.com/yourusername/astrobiohubb.git
cd astrobiohubb

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar búsqueda semántica
python setup_semantic_search.py

# 5. Descargar recursos NLTK
python -c "import nltk; nltk.download('wordnet'); nltk.download('omw-1.4'); nltk.download('punkt'); nltk.download('stopwords')"
```

### Dependencias Principales

```txt
fastapi>=0.100.0
uvicorn>=0.23.0
motor>=3.3.0
pymongo>=4.5.0
google-generativeai>=0.3.0
rank-bm25>=0.2.2
nltk>=3.8
pydantic>=2.0.0
```

---

## ⚙️ Configuración

### Variables de Entorno

Crea un archivo `.env` en la raíz del proyecto:

```env
# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=astrobiohubb
MONGODB_COLLECTION=articles

# Google Gemini API
GEMINI_API_KEY=your_gemini_api_key_here

# Server Configuration
HOST=0.0.0.0
PORT=8000
DEBUG=True

# Rate Limiting
MAX_REQUESTS_PER_MINUTE=100
GEMINI_REQUESTS_PER_MINUTE=10
```

### Iniciar el Servidor

```bash
# Desarrollo
python app/main.py

# Producción con Uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Health Check

```bash
curl http://localhost:8000/api/v1/health
```

---

## 📚 API Reference

### Base URL

```
http://localhost:8000/api/v1
```

### Endpoints Principales

#### 🔍 Búsqueda de Artículos

**POST** `/search/search/`

Busca artículos científicos con múltiples modos de búsqueda.

**Request Body:**
```json
{
  "query": "microgravity effects on bone density",
  "mode": "semantic",
  "limit": 10,
  "offset": 0,
  "filters": {
    "year_from": 2015,
    "year_to": 2024,
    "organisms": ["Mus musculus"],
    "topics": ["bone biology"]
  }
}
```

**Modos de Búsqueda:**
- `hybrid`: Combina keyword + semantic
- `keyword`: Búsqueda tradicional MongoDB
- `semantic`: BM25 + expansión semántica

**Response:**
```json
{
  "query": "microgravity effects on bone density",
  "mode": "semantic",
  "results_count": 10,
  "results": [
    {
      "id": "507f1f77bcf86cd799439011",
      "pmcid": "PMC1234567",
      "title": "Effects of spaceflight on bone...",
      "abstract": "This study examines...",
      "authors": ["Smith, J.", "Doe, A."],
      "year": "2023",
      "score": 42.5
    }
  ]
}
```

#### 📊 Overview Académico

**POST** `/search/search/overview`

Genera un análisis académico comprehensivo de un tema.

**Request Body:**
```json
{
  "query": "effects of spaceflight on human immune system",
  "mode": "academic"
}
```

**Response:**
```json
{
  "title": "Academic Overview: Spaceflight Effects on Immune System",
  "sections": [...],
  "relevantResults": [...],
  "researchGaps": [...],
  "relatedPapers": [...]
}
```

#### 📄 Gestión de Artículos

**GET** `/articles/`

Lista y filtra artículos disponibles.

**Query Parameters:**
- `conditions`: Condiciones espaciales (e.g., "microgravity")
- `organisms`: Organismos estudiados (e.g., "Arabidopsis thaliana")
- `year_start` / `year_end`: Rango de años
- `journals`: Revistas específicas
- `mission`: Misión espacial
- `limit` / `skip`: Paginación

**GET** `/articles/{article_id}`

Obtiene detalles de un artículo específico.

#### 🤖 Procesamiento con IA

**POST** `/articles/process`

Procesa un artículo individual con Gemini.

**POST** `/articles/bulk/process`

Procesa múltiples artículos en lote.

**POST** `/articles/{id}/summary`

Genera resúmenes inteligentes.

**Query Parameters:**
- `summary_type`: `executive`, `technical`, `educational`, `structured`

**GET** `/articles/{id}/insights`

Obtiene insights automáticos del artículo.

**GET** `/articles/{id}/related`

Encuentra artículos relacionados.

---

## 🧠 Búsqueda Semántica

### Metodología BM25 + WordNet

AstroBioHubb implementa una búsqueda semántica innovadora que **no requiere embeddings vectoriales**, utilizando:

#### 1. Expansión Semántica
```python
Query Original: "weightlessness bone density"
↓
Expansión con Sinónimos (WordNet):
↓
Query Expandida: "weightlessness bone density microgravity 
skeletal structure osseous tissue osteoporosis"
```

#### 2. Ranking BM25 (Okapi)

El algoritmo BM25 calcula relevancia probabilística:

- **k1 = 1.2**: Saturación de frecuencia de términos
- **b = 0.75**: Normalización por longitud de documento

#### 3. Ventajas sobre Embeddings

| Aspecto | Embeddings SBERT | BM25 + Semantic |
|---------|------------------|-----------------|
| Velocidad | Lenta (GPU) | Rápida (CPU) |
| Memoria | Alta | Baja |
| Precisión | Alta (contexto denso) | Media-alta (sinónimos) |
| Setup | Complejo | Simple |
| GPU | Recomendada | No necesaria |

### Ejemplo de Uso

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/search/search/",
    json={
        "query": "How does weightlessness affect bone density?",
        "mode": "semantic",
        "limit": 10
    }
)

results = response.json()
print(f"Found {results['results_count']} articles")
for article in results['results']:
    print(f"- {article['title']} (score: {article['score']})")
```

### Configuración Avanzada

```python
# Ajustar parámetros BM25
from rank_bm25 import BM25Okapi

bm25 = BM25Okapi(
    corpus,
    k1=1.5,  # Mayor énfasis en frecuencia
    b=0.75   # Normalización estándar
)
```

---

## 🤖 Procesamiento con IA

### Integración con Google Gemini

AstroBioHubb utiliza Gemini para análisis avanzado de artículos científicos:

#### Capacidades de Gemini

1. **Extracción de Entidades**
   - Organismos estudiados
   - Condiciones espaciales
   - Técnicas experimentales
   - Conceptos biológicos

2. **Generación de Resúmenes**
   - **Executive**: Para decisiones rápidas
   - **Technical**: Para científicos especializados
   - **Educational**: Para divulgación
   - **Structured**: Organizado por secciones

3. **Análisis de Insights**
   - Hallazgos clave
   - Implicaciones científicas
   - Limitaciones del estudio
   - Direcciones futuras

### Ejemplo: Generar Resumen

```python
import requests

# Buscar artículo
search_response = requests.post(
    "http://localhost:8000/api/v1/search/search/",
    json={"query": "microgravity", "mode": "semantic", "limit": 1}
)

article_id = search_response.json()["results"][0]["id"]

# Generar resumen ejecutivo
summary_response = requests.post(
    f"http://localhost:8000/api/v1/articles/{article_id}/summary",
    params={"summary_type": "executive"}
)

summary = summary_response.json()
print(summary["summary"]["key_findings"])
```

### Rate Limiting

- **Búsqueda General**: 100 requests/minuto
- **Gemini Processing**: 10 requests/minuto
- **Retry Automático**: Implementado para errores 429

### Tiempos de Respuesta

| Operación | Tiempo Típico |
|-----------|---------------|
| Búsqueda | 1-3 segundos |
| Procesamiento | 10-30 segundos |
| Resúmenes | 5-15 segundos |
| Insights | 10-20 segundos |

---

## 🕸️ Grafo de Conocimiento

### Visualización de Referencias

El grafo de conocimiento mapea relaciones entre artículos, conceptos y autores.

#### Estructura del Grafo

```
        🟣 Artículo Principal
              ↙  ↓  ↘
         🟪 Referencias (10)
           ↙  ↓  ↘
      🟢 Organismos (8)
      🔴 Conceptos (20+)
      🔵 Autores (30+)
```

#### Tipos de Nodos

| Tipo | Color | Descripción |
|------|-------|-------------|
| 🟣 Principal | Púrpura | Artículo central |
| 🟪 Referencias | Púrpura Oscuro | Artículos citados |
| 🟢 Organismos | Verde | Especies estudiadas |
| 🔴 Conceptos | Rosa | Temas y conceptos |
| 🔵 Autores | Azul | Investigadores |

#### Relaciones

- **cites**: Artículo → Referencias
- **studies**: Referencias → Organismos
- **about**: Referencias → Conceptos
- **authored_by**: Referencias → Autores

### Análisis del Grafo

El sistema proporciona métricas automáticas:

```json
{
  "total_references": 10,
  "organisms_identified": 8,
  "key_concepts": 20,
  "authors": 30,
  "dominant_themes": [
    "Space Biology (40%)",
    "Microbiology (30%)",
    "Radiation (20%)"
  ]
}
```

### Casos de Uso

1. **Revisión de Literatura**: Ver contexto completo de un campo
2. **Análisis de Campo**: Identificar temas emergentes
3. **Colaboraciones**: Mapear redes de investigadores

---

## 💻 Ejemplos de Uso

### Python

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. Búsqueda básica
def search_articles(query, mode="semantic"):
    response = requests.post(
        f"{BASE_URL}/search/search/",
        json={"query": query, "mode": mode, "limit": 10}
    )
    return response.json()

# 2. Búsqueda con filtros
def advanced_search(query, year_from=2020):
    response = requests.post(
        f"{BASE_URL}/search/search/",
        json={
            "query": query,
            "mode": "hybrid",
            "filters": {
                "year_from": year_from,
                "organisms": ["Arabidopsis thaliana"]
            }
        }
    )
    return response.json()

# 3. Generar overview académico
def generate_overview(query):
    response = requests.post(
        f"{BASE_URL}/search/search/overview",
        json={"query": query, "mode": "academic"}
    )
    return response.json()

# 4. Obtener insights
def get_insights(article_id):
    response = requests.get(
        f"{BASE_URL}/articles/{article_id}/insights"
    )
    return response.json()

# Uso
results = search_articles("radiation DNA damage")
print(f"Found {results['results_count']} articles")

overview = generate_overview("spaceflight immune system")
print(f"Overview: {overview['title']}")
```

### JavaScript/Node.js

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api/v1';

// Búsqueda básica
async function searchArticles(query, mode = 'semantic') {
  const response = await axios.post(`${BASE_URL}/search/search/`, {
    query,
    mode,
    limit: 10
  });
  return response.data;
}

// Generar resumen
async function generateSummary(articleId, type = 'executive') {
  const response = await axios.post(
    `${BASE_URL}/articles/${articleId}/summary`,
    {},
    { params: { summary_type: type } }
  );
  return response.data;
}

// Uso
(async () => {
  const results = await searchArticles('microgravity bone');
  console.log(`Found ${results.results_count} articles`);
  
  const articleId = results.results[0].id;
  const summary = await generateSummary(articleId);
  console.log(summary.summary.key_findings);
})();
```

### cURL

```bash
# Búsqueda básica
curl -X POST "http://localhost:8000/api/v1/search/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "microgravity effects",
    "mode": "semantic",
    "limit": 5
  }'

# Búsqueda con filtros
curl -X POST "http://localhost:8000/api/v1/search/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "plant growth space",
    "mode": "hybrid",
    "filters": {
      "year_from": 2020,
      "organisms": ["Arabidopsis thaliana"]
    }
  }'

# Generar overview
curl -X POST "http://localhost:8000/api/v1/search/search/overview" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "radiation DNA damage",
    "mode": "academic"
  }'

# Obtener artículo
curl "http://localhost:8000/api/v1/articles/507f1f77bcf86cd799439011"

# Generar resumen
curl -X POST "http://localhost:8000/api/v1/articles/507f1f77bcf86cd799439011/summary?summary_type=executive"
```

---

## 📊 Rendimiento

### Benchmarks

| Operación | Documentos | Tiempo | Score Típico |
|-----------|-----------|---------|--------------|
| Keyword Search | 10,000+ | 200-500ms | 10-30 |
| Semantic Search | 1,000+ | 500-1500ms | 20-50 |
| Hybrid Search | 5,000+ | 800-2000ms | 15-40 |
| Gemini Processing | 1 | 10-30s | N/A |

### Interpretación de Scores

- **High Score (>30)**: Coincidencia altamente relevante
- **Medium Score (10-30)**: Relevancia moderada
- **Low Score (<10)**: Coincidencia débil

### Optimizaciones

```python
# 1. Cache de consultas (Redis recomendado)
# 2. Índices MongoDB optimizados
db.articles.createIndex({ "title": "text", "abstract": "text" })

# 3. Batch processing para Gemini
# 4. Rate limiting inteligente
```

---

## 🔧 Troubleshooting

### Problemas Comunes

#### Error de Conexión MongoDB

```bash
Error: Cannot connect to MongoDB

Solución:
1. Verificar que MongoDB esté ejecutándose
   systemctl status mongod
2. Revisar MONGODB_URL en .env
3. Comprobar permisos de usuario
```

#### Error 429 (Rate Limit Gemini)

```bash
Error: Rate limit exceeded

Solución:
1. El sistema tiene retry automático
2. Esperar unos segundos entre requests
3. Ajustar GEMINI_REQUESTS_PER_MINUTE en .env
```

#### Sin Resultados en Búsqueda Semántica

```bash
Verificar:
1. NLTK WordNet instalado
   python -c "import nltk; nltk.download('wordnet')"
2. MongoDB tiene artículos
3. Artículos tienen título y abstract
```

#### Error de Importación rank-bm25

```bash
pip install rank-bm25
```

### Logs y Debugging

```bash
# Ver logs del servidor
tail -f logs/astrobiohubb.log

# Logs específicos de Gemini
grep "Gemini" logs/astrobiohubb.log

# Logs de búsqueda semántica
grep "Semantic Search" logs/astrobiohubb.log
```

### Testing

```bash
# Probar instalación completa
python test_semantic_search.py

# Verificar componentes
pytest tests/

# Test de endpoints
python -m pytest tests/test_api.py -v
```

---

## 🤝 Contribuciones

¡Las contribuciones son bienvenidas! Por favor sigue estos pasos:

1. **Fork** el repositorio
2. **Crea** una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. **Commit** tus cambios (`git commit -m 'Add AmazingFeature'`)
4. **Push** a la rama (`git push origin feature/AmazingFeature`)
5. **Abre** un Pull Request

### Guía de Contribución

- Añade tests para nuevas funcionalidades
- Actualiza la documentación
- Sigue el estilo de código PEP 8
- Incluye docstrings en funciones

---

## 📄 Licencia

Este proyecto está licenciado bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 📞 Soporte y Contacto

- **Documentación**: [API Docs](http://localhost:8000/docs)
- **Issues**: [GitHub Issues](https://github.com/yourusername/astrobiohubb/issues)
- **Email**: support@astrobiohubb.com

---

## 🎯 Roadmap

### En Desarrollo
- [ ] Cache inteligente con Redis
- [ ] Batch processing optimizado para Gemini
- [ ] Métricas de calidad de resúmenes
- [ ] Filtros avanzados por entidades
- [ ] Exportación de resultados (PDF, CSV)

### Futuro
- [ ] Integración con Wikipedia API
- [ ] Expansión con ConceptNet
- [ ] Reranking neural ligero
- [ ] API de embeddings opcional
- [ ] Dashboard de analytics

---

## 🙏 Agradecimientos

- Google Gemini por el procesamiento de IA
- MongoDB por la base de datos flexible
- rank-bm25 por el algoritmo de ranking
- NLTK por WordNet y procesamiento de lenguaje
- FastAPI por el framework web moderno

---

<div align="center">

**[⬆ Volver arriba](#-astrobiohubb)**

Hecho con ❤️ para la comunidad científica

🚀 **Explora el conocimiento científico con el poder de la IA** 🧬

</div>