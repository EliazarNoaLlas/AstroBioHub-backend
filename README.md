# 🚀 AstroBioHubb

> **Intelligent platform for searching and analysing scientific articles in space biology**

AstroBioHubb is an advanced API that combines semantic search with AI-powered analysis to explore scientific literature in space biology. It integrates multiple search methodologies, processing with Google Gemini, and knowledge graph visualisation.

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-4.4+-green.svg)](https://www.mongodb.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-teal.svg)](https://fastapi.tiangolo.com/)
[![Licence](https://img.shields.io/badge/Licence-MIT-yellow.svg)](LICENCE)

---

## 📋 Table of Contents

- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [API Reference](#-api-reference)
- [Semantic Search](#-semantic-search)
- [AI Processing](#-ai-processing)
- [Knowledge Graph](#-knowledge-graph)
- [Usage Examples](#-usage-examples)
- [Performance](#-performance)
- [Troubleshooting](#-troubleshooting)
- [Contributions](#-contributions)
- [Licence](#-licence)

---

## ✨ Key Features

### 🔍 Advanced Search
- **Hybrid Search**: Combines multiple algorithms for optimal results
- **Keyword Search**: Traditional MongoDB-based search
- **Semantic Search**: BM25 + expansion with WordNet (no embeddings)
- **Advanced Filters**: By organism, year, journal, space conditions, missions

### 🤖 Artificial Intelligence
- **Gemini Processing**: Automatic analysis of scientific articles
- **Intelligent Summaries**: Executive, technical, educational and structured
- **Entity Extraction**: Organisms, conditions, biological concepts
- **Automatic Insights**: Key findings, implications, limitations

### 🕸️ Knowledge Visualisation
- **Reference Graph**: Interactive visualisation of relationships
- **Collaboration Analysis**: Mapping of authors and connections
- **Thematic Exploration**: Identification of emerging concepts
- **Intuitive Navigation**: Visual drag-and-drop interface

### 📊 Analysis and Metrics
- **Academic Analysis**: Generation of comprehensive overviews
- **Gap Detection**: Identification of research gaps
- **Related Papers**: Recommendations based on similarity
- **Quality Metrics**: Advanced relevance scoring

---
## 🏗️ REST API Test Images 

![img.png](img.png)
![img_1.png](img_1.png)
![img_2.png](img_2.png)
![img_3.png](img_3.png)
![img_4.png](img_4.png)
![img_5.png](img_5.png)
![img_6.png](img_6.png)

## 🏗️ REST API Test Images with FRONT END
![img_7.png](img_7.png)
![img_8.png](img_8.png)
![img_9.png](img_9.png)
![img_10.png](img_10.png)
![img_11.png](img_11.png)

## 🏗️ System Architecture

```
app/
│   config.py                    # Global configuration
│   main.py                      # Application entry point
│   routers.py                   # Router registration
│   __init__.py
│   
├───api/                         # API dependencies
│       deps.py                  # Dependency injection
│       papers.py                # Paper endpoints
│       
├───core/                        # Application core
│       config.py                # Core configuration
│       __init__.py
│       
├───database/                    # Database connectors
│       neo4j.py                 # Neo4j connection
│       __init__.py
│       
├───models/                      # Data models
│       responses.py             # Response models
│       schemas.py               # Pydantic schemas
│       __init__.py
│       
├───routers/                     # API endpoints
│       ai.py                    # AI endpoints
│       analytics.py             # Analytics endpoints
│       articles.py              # Article endpoints
│       filters.py               # Filter endpoints
│       search.py                # Search endpoints
│       __init__.py
│       
├───services/                    # Business logic
│       ai_service.py            # AI service
│       analytics_service.py    # Analytics service
│       article_service.py       # Article service
│       articles_api.http        # HTTP tests
│       filters_service.py       # Filter service
│       gemini_service.py        # Gemini integration
│       llm_service.py           # General LLM service
│       overview_generator.py   # Overview generator
│       paper_processor.py       # Paper processor
│       search_service.py        # Search service
│       __init__.py
│       
└───utils/                       # Utilities
        pmc_fetcher.py           # PMC download
        xml_parser.py            # XML parser
        __init__.py
```

---

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- MongoDB 4.4 or higher
- Google Gemini API Key

### Quick Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/astrobiohubb.git
cd astrobiohubb

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure semantic search
python setup_semantic_search.py

# 5. Download NLTK resources
python -c "import nltk; nltk.download('wordnet'); nltk.download('omw-1.4'); nltk.download('punkt'); nltk.download('stopwords')"
```

### Main Dependencies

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

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the project root:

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

### Start the Server

```bash
# Development
python app/main.py

# Production with Uvicorn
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

### Main Endpoints

#### 🔍 Article Search

**POST** `/search/search/`

Search for scientific articles with multiple search modes.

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

**Search Modes:**
- `hybrid`: Combines keyword + semantic
- `keyword`: Traditional MongoDB search
- `semantic`: BM25 + semantic expansion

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

#### 📊 Academic Overview

**POST** `/search/search/overview`

Generates a comprehensive academic analysis of a topic.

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

#### 📄 Article Management

**GET** `/articles/`

List and filter available articles.

**Query Parameters:**
- `conditions`: Space conditions (e.g., "microgravity")
- `organisms`: Studied organisms (e.g., "Arabidopsis thaliana")
- `year_start` / `year_end`: Year range
- `journals`: Specific journals
- `mission`: Space mission
- `limit` / `skip`: Pagination

**GET** `/articles/{article_id}`

Retrieve details of a specific article.

#### 🤖 AI Processing

**POST** `/articles/process`

Process an individual article with Gemini.

**POST** `/articles/bulk/process`

Process multiple articles in batch.

**POST** `/articles/{id}/summary`

Generate intelligent summaries.

**Query Parameters:**
- `summary_type`: `executive`, `technical`, `educational`, `structured`

**GET** `/articles/{id}/insights`

Retrieve automatic insights from the article.

**GET** `/articles/{id}/related`

Find related articles.

---

## 🧠 Semantic Search

### BM25 + WordNet Methodology

AstroBioHubb implements an innovative semantic search that **does not require vector embeddings**, utilising:

#### 1. Semantic Expansion
```python
Original Query: "weightlessness bone density"
↓
Expansion with Synonyms (WordNet):
↓
Expanded Query: "weightlessness bone density microgravity 
skeletal structure osseous tissue osteoporosis"
```

#### 2. BM25 Ranking (Okapi)

The BM25 algorithm calculates probabilistic relevance:

- **k1 = 1.2**: Term frequency saturation
- **b = 0.75**: Normalisation by document length

#### 3. Advantages over Embeddings

| Aspect | SBERT Embeddings | BM25 + Semantic |
|---------|------------------|-----------------|
| Speed | Slow (GPU) | Fast (CPU) |
| Memory | High | Low |
| Precision | High (dense context) | Medium-high (synonyms) |
| Setup | Complex | Simple |
| GPU | Recommended | Not necessary |

### Usage Example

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

### Advanced Configuration

```python
# Adjust BM25 parameters
from rank_bm25 import BM25Okapi

bm25 = BM25Okapi(
    corpus,
    k1=1.5,  # Greater emphasis on frequency
    b=0.75   # Standard normalisation
)
```

---

## 🤖 AI Processing

### Integration with Google Gemini

AstroBioHubb uses Gemini for advanced analysis of scientific articles:

#### Gemini Capabilities

1. **Entity Extraction**
   - Studied organisms
   - Space conditions
   - Experimental techniques
   - Biological concepts

2. **Summary Generation**
   - **Executive**: For quick decisions
   - **Technical**: For specialised scientists
   - **Educational**: For dissemination
   - **Structured**: Organised by sections

3. **Insight Analysis**
   - Key findings
   - Scientific implications
   - Study limitations
   - Future directions

### Example: Generate Summary

```python
import requests

# Search for article
search_response = requests.post(
    "http://localhost:8000/api/v1/search/search/",
    json={"query": "microgravity", "mode": "semantic", "limit": 1}
)

article_id = search_response.json()["results"][0]["id"]

# Generate executive summary
summary_response = requests.post(
    f"http://localhost:8000/api/v1/articles/{article_id}/summary",
    params={"summary_type": "executive"}
)

summary = summary_response.json()
print(summary["summary"]["key_findings"])
```

### Rate Limiting

- **General Search**: 100 requests/minute
- **Gemini Processing**: 10 requests/minute
- **Automatic Retry**: Implemented for 429 errors

### Response Times

| Operation | Typical Time |
|-----------|---------------|
| Search | 1-3 seconds |
| Processing | 10-30 seconds |
| Summaries | 5-15 seconds |
| Insights | 10-20 seconds |

---

## 🕸️ Knowledge Graph

### Reference Visualisation

The knowledge graph maps relationships between articles, concepts and authors.

#### Graph Structure

```
        🟣 Main Article
              ↙  ↓  ↘
         🟪 References (10)
           ↙  ↓  ↘
      🟢 Organisms (8)
      🔴 Concepts (20+)
      🔵 Authors (30+)
```

#### Node Types

| Type | Colour | Description |
|------|-------|-------------|
| 🟣 Main | Purple | Central article |
| 🟪 References | Dark Purple | Cited articles |
| 🟢 Organisms | Green | Studied species |
| 🔴 Concepts | Pink | Topics and concepts |
| 🔵 Authors | Blue | Researchers |

#### Relationships

- **cites**: Article → References
- **studies**: References → Organisms
- **about**: References → Concepts
- **authored_by**: References → Authors

### Graph Analysis

The system provides automatic metrics:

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

### Use Cases

1. **Literature Review**: See complete context of a field
2. **Field Analysis**: Identify emerging themes
3. **Collaborations**: Map researcher networks

---

## 💻 Usage Examples

### Python

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. Basic search
def search_articles(query, mode="semantic"):
    response = requests.post(
        f"{BASE_URL}/search/search/",
        json={"query": query, "mode": mode, "limit": 10}
    )
    return response.json()

# 2. Search with filters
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

# 3. Generate academic overview
def generate_overview(query):
    response = requests.post(
        f"{BASE_URL}/search/search/overview",
        json={"query": query, "mode": "academic"}
    )
    return response.json()

# 4. Retrieve insights
def get_insights(article_id):
    response = requests.get(
        f"{BASE_URL}/articles/{article_id}/insights"
    )
    return response.json()

# Usage
results = search_articles("radiation DNA damage")
print(f"Found {results['results_count']} articles")

overview = generate_overview("spaceflight immune system")
print(f"Overview: {overview['title']}")
```

### JavaScript/Node.js

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api/v1';

// Basic search
async function searchArticles(query, mode = 'semantic') {
  const response = await axios.post(`${BASE_URL}/search/search/`, {
    query,
    mode,
    limit: 10
  });
  return response.data;
}

// Generate summary
async function generateSummary(articleId, type = 'executive') {
  const response = await axios.post(
    `${BASE_URL}/articles/${articleId}/summary`,
    {},
    { params: { summary_type: type } }
  );
  return response.data;
}

// Usage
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
# Basic search
curl -X POST "http://localhost:8000/api/v1/search/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "microgravity effects",
    "mode": "semantic",
    "limit": 5
  }'

# Search with filters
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

# Generate overview
curl -X POST "http://localhost:8000/api/v1/search/search/overview" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "radiation DNA damage",
    "mode": "academic"
  }'

# Retrieve article
curl "http://localhost:8000/api/v1/articles/507f1f77bcf86cd799439011"

# Generate summary
curl -X POST "http://localhost:8000/api/v1/articles/507f1f77bcf86cd799439011/summary?summary_type=executive"
```

---

## 📊 Performance

### Benchmarks

| Operation | Documents | Time | Typical Score |
|-----------|-----------|---------|--------------|
| Keyword Search | 10,000+ | 200-500ms | 10-30 |
| Semantic Search | 1,000+ | 500-1500ms | 20-50 |
| Hybrid Search | 5,000+ | 800-2000ms | 15-40 |
| Gemini Processing | 1 | 10-30s | N/A |

### Score Interpretation

- **High Score (>30)**: Highly relevant match
- **Medium Score (10-30)**: Moderate relevance
- **Low Score (<10)**: Weak match

### Optimisations

```python
# 1. Query cache (Redis recommended)
# 2. Optimised MongoDB indices
db.articles.createIndex({ "title": "text", "abstract": "text" })

# 3. Batch processing for Gemini
# 4. Intelligent rate limiting
```

---

## 🔧 Troubleshooting

### Common Problems

#### MongoDB Connection Error

```bash
Error: Cannot connect to MongoDB

Solution:
1. Verify that MongoDB is running
   systemctl status mongod
2. Check MONGODB_URL in .env
3. Check user permissions
```

#### Error 429 (Rate Limit Gemini)

```bash
Error: Rate limit exceeded

Solution:
1. The system has automatic retry
2. Wait a few seconds between requests
3. Adjust GEMINI_REQUESTS_PER_MINUTE in .env
```

#### No Results in Semantic Search

```bash
Check:
1. NLTK WordNet installed
   python -c "import nltk; nltk.download('wordnet')"
2. MongoDB has articles
3. Articles have title and abstract
```

#### rank-bm25 Import Error

```bash
pip install rank-bm25
```

### Logs and Debugging

```bash
# View server logs
tail -f logs/astrobiohubb.log

# Specific Gemini logs
grep "Gemini" logs/astrobiohubb.log

# Semantic search logs
grep "Semantic Search" logs/astrobiohubb.log
```

### Testing

```bash
# Test complete installation
python test_semantic_search.py

# Verify components
pytest tests/

# Endpoint tests
python -m pytest tests/test_api.py -v
```

---

## 🤝 Contributions

Contributions are welcome! Please follow these steps:

1. **Fork** the repository
2. **Create** a branch for your feature (`git checkout -b feature/AmazingFeature`)
3. **Commit** your changes (`git commit -m 'Add AmazingFeature'`)
4. **Push** to the branch (`git push origin feature/AmazingFeature`)
5. **Open** a Pull Request

### Contribution Guide

- Add tests for new functionality
- Update documentation
- Follow PEP 8 code style
- Include docstrings in functions

---

## 📄 Licence

This project is licenced under the MIT Licence - see the [LICENCE](LICENCE) file for more details.

---

## 📞 Support and Contact

- **Documentation**: [API Docs](http://localhost:8000/docs)
- **Issues**: [GitHub Issues](https://github.com/yourusername/astrobiohubb/issues)
- **Email**: support@astrobiohubb.com

---

## 🎯 Roadmap

### In Development
- [ ] Intelligent caching with Redis
- [ ] Optimised batch processing for Gemini
- [ ] Summary quality metrics
- [ ] Advanced entity filters
- [ ] Result export (PDF, CSV)

### Future
- [ ] Wikipedia API integration
- [ ] Expansion with ConceptNet
- [ ] Lightweight neural reranking
- [ ] Optional embeddings API
- [ ] Analytics dashboard

---

## 🙏 Acknowledgements

- Google Gemini for AI processing
- MongoDB for flexible database
- rank-bm25 for ranking algorithm
- NLTK for WordNet and language processing
- FastAPI for modern web framework

---

<div align="center">

**[⬆ Back to top](#-astrobiohubb)**

Made with ❤️ for the scientific community

🚀 **Explore scientific knowledge with the power of AI** 🧬

</div>