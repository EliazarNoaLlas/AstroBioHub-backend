# 🔍 AstroBioHubb Search API Documentation

## Overview

The AstroBioHubb Search API provides powerful search capabilities for scientific articles related to space biology research. The API supports multiple search modes including hybrid, keyword, and semantic search with advanced filtering options.

## Base Configuration

```http
Base URL: http://localhost:8000
API Version: /api/v1
```

---

## 📚 Search Endpoints

### 1. Basic Article Search

Search for scientific articles using different search modes.

**Endpoint:** `POST /api/v1/search/search/`

#### Request Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `query` | string | ✅ | - | Search query string |
| `mode` | string | ✅ | - | Search mode: `hybrid`, `keyword`, `semantic` |
| `limit` | integer | ❌ | 10 | Maximum number of results (1-100) |
| `offset` | integer | ❌ | 0 | Number of results to skip |
| `filters` | object | ❌ | - | Advanced filtering options |

#### Search Modes

- **`hybrid`**: Combines multiple search algorithms for comprehensive results
- **`keyword`**: Traditional keyword-based search using MongoDB text search
- **`semantic`**: Advanced semantic search using BM25 + WordNet expansion

#### Example Requests

**1. Basic Search**
```http
POST http://localhost:8000/api/v1/search/search/
Content-Type: application/json

{
  "query": "microgravity",
  "mode": "hybrid",
  "limit": 5,
  "offset": 0
}
```

**2. Advanced Filtered Search**
```http
POST http://localhost:8000/api/v1/search/search/
Content-Type: application/json

{
  "query": "plant growth in space",
  "mode": "keyword",
  "limit": 20,
  "offset": 0,
  "filters": {
    "year_from": 2015,
    "year_to": 2024,
    "organisms": ["plants"],
    "topics": ["botany", "agriculture"]
  }
}
```

**3. Semantic Search**
```http
POST http://localhost:8000/api/v1/search/search/
Content-Type: application/json

{
  "query": "radiation DNA damage",
  "mode": "semantic",
  "limit": 15
}
```

#### Response Format

```json
{
  "query": "string",
  "mode": "string",
  "results_count": "integer",
  "results": [
    {
      "id": "string",
      "pmcid": "string",
      "title": "string",
      "abstract": "string",
      "authors": ["string"],
      "year": "string",
      "keywords": ["string"],
      "organisms": ["string"],
      "score": "number"
    }
  ]
}
```

#### Example Response

```json
{
  "query": "radiation DNA damage",
  "mode": "semantic",
  "results_count": 15,
  "results": [
    {
      "id": "68e15044b84f6ffd3dade9d2",
      "pmcid": "PMC3911009",
      "title": "Resistance of Bacillus subtilis Spore DNA to Lethal Ionizing Radiation Damage Relies Primarily on Spore Core Components and DNA Repair, with Minor Effects of Oxygen Radical Detoxification",
      "abstract": "The roles of various core components, including α/β/γ-type small acid-soluble spore proteins (SASP), dipicolinic acid (DPA), core water content, and DNA repair by apurinic/apyrimidinic (AP) endonucleases or nonhomologous end joining (NHEJ), in Bacillus subtilis spore resistance to different types of ionizing radiation including X rays, protons, and high-energy charged iron ions have been studied...",
      "authors": [
        "Ralf Moeller",
        "Marina Raguse",
        "Günther Reitz"
      ],
      "year": "",
      "keywords": [],
      "organisms": [],
      "score": 36.65305503387566
    }
  ]
}
```

#### HTTP Status Codes

| Code | Description |
|------|-------------|
| `200` | Success - Results returned |
| `400` | Bad Request - Invalid parameters |
| `422` | Validation Error - Invalid request format |
| `500` | Internal Server Error |

---

### 2. Academic Overview Generation

Generate comprehensive academic overviews of research topics using AI-powered analysis.

**Endpoint:** `POST /api/v1/search/search/overview`

#### Request Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `query` | string | ✅ | - | Research topic to analyze |
| `mode` | string | ✅ | - | Overview mode: `academic` |
| `limit` | integer | ❌ | 10 | Number of articles to analyze |

#### Example Request

```http
POST http://localhost:8000/api/v1/search/search/overview
Content-Type: application/json

{
  "query": "effects of spaceflight on human immune system",
  "mode": "academic"
}
```

#### Response Format

```json
{
  "title": "string",
  "sections": [
    {
      "contentBlocks": [
        {
          "segments": [
            {
              "type": "text|reference",
              "text": "string",
              "citations": [1, 2, 3]
            }
          ]
        }
      ]
    }
  ],
  "relevantResults": [
    {
      "title": "string",
      "orderPaperReference": 1,
      "id": "string",
      "segments": [
        {
          "text": "string",
          "image": null
        }
      ]
    }
  ],
  "researchGaps": [
    {
      "title": "string",
      "orderPaperReference": 1,
      "id": "string",
      "descriptionGap": "string",
      "nextSteps": ["string"]
    }
  ],
  "relatedPapers": [
    {
      "id": "string",
      "orderPaperReference": 1,
      "authors": ["string"],
      "year": "string",
      "title": "string",
      "publicationPlace": "string",
      "typeResearch": "string"
    }
  ]
}
```

---

## 🔧 Advanced Features

### Semantic Search Technology

The semantic search mode uses advanced BM25 ranking combined with WordNet semantic expansion:

1. **Query Expansion**: Automatically expands search terms with synonyms and related concepts
2. **BM25 Ranking**: Uses the Okapi BM25 algorithm for superior relevance scoring
3. **No Embeddings Required**: Efficient processing without heavy machine learning models

#### Example Semantic Expansion

**Original Query:** "effects of spaceflight on human immune system"

**Expanded Query:** "spaceflight effect core human immune space travel homo set up impression upshot consequence gist organization burden effectuate personal effects human being spacefaring force scheme event effects organisation outcome system of rules nonhuman result system man resistant arrangement issue essence"

### Filtering Options

Advanced filtering capabilities allow precise result refinement:

```json
{
  "filters": {
    "year_from": 2015,           // Articles from 2015 onwards
    "year_to": 2024,             // Articles up to 2024
    "organisms": ["plants", "mice"],  // Specific organisms studied
    "topics": ["botany", "genetics"], // Research topics
    "authors": ["Smith", "Jones"],    // Specific authors
    "journals": ["Nature", "Science"] // Specific journals
  }
}
```

---

## 📊 Performance Metrics

### Response Times

| Search Mode | Typical Response Time | Max Articles |
|-------------|----------------------|--------------|
| `keyword` | 200-500ms | 10,000+ |
| `semantic` | 500-1500ms | 1,000+ |
| `hybrid` | 800-2000ms | 5,000+ |

### Score Interpretation

Search results include relevance scores:

- **High Score (>30)**: Highly relevant matches
- **Medium Score (10-30)**: Moderately relevant matches  
- **Low Score (<10)**: Weakly relevant matches

---

## 🚀 Usage Examples

### Python Client Example

```python
import requests
import json

# Basic search
def search_articles(query, mode="semantic", limit=10):
    url = "http://localhost:8000/api/v1/search/search/"
    payload = {
        "query": query,
        "mode": mode,
        "limit": limit
    }
    
    response = requests.post(url, json=payload)
    return response.json()

# Advanced search with filters
def advanced_search(query, filters=None):
    url = "http://localhost:8000/api/v1/search/search/"
    payload = {
        "query": query,
        "mode": "hybrid",
        "limit": 20,
        "filters": filters or {}
    }
    
    response = requests.post(url, json=payload)
    return response.json()

# Generate academic overview
def generate_overview(query):
    url = "http://localhost:8000/api/v1/search/search/overview"
    payload = {
        "query": query,
        "mode": "academic"
    }
    
    response = requests.post(url, json=payload)
    return response.json()

# Example usage
results = search_articles("microgravity effects on bone density")
print(f"Found {results['results_count']} articles")

# Advanced search
filtered_results = advanced_search(
    "plant growth space", 
    filters={"year_from": 2020, "organisms": ["plants"]}
)

# Academic overview
overview = generate_overview("space radiation effects on DNA")
print(f"Overview title: {overview['title']}")
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api/v1';

// Basic search function
async function searchArticles(query, mode = 'semantic', limit = 10) {
  try {
    const response = await axios.post(`${BASE_URL}/search/search/`, {
      query,
      mode,
      limit
    });
    return response.data;
  } catch (error) {
    console.error('Search error:', error.response?.data || error.message);
    throw error;
  }
}

// Academic overview generation
async function generateOverview(query) {
  try {
    const response = await axios.post(`${BASE_URL}/search/search/overview`, {
      query,
      mode: 'academic'
    });
    return response.data;
  } catch (error) {
    console.error('Overview generation error:', error.response?.data || error.message);
    throw error;
  }
}

// Example usage
async function main() {
  // Search for articles
  const searchResults = await searchArticles('radiation DNA damage');
  console.log(`Found ${searchResults.results_count} articles`);
  
  // Generate overview
  const overview = await generateOverview('effects of spaceflight on human immune system');
  console.log(`Overview: ${overview.title}`);
}

main().catch(console.error);
```

### cURL Examples

```bash
# Basic search
curl -X POST "http://localhost:8000/api/v1/search/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "microgravity",
    "mode": "semantic",
    "limit": 5
  }'

# Advanced search with filters
curl -X POST "http://localhost:8000/api/v1/search/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "plant growth in space",
    "mode": "hybrid",
    "limit": 20,
    "filters": {
      "year_from": 2015,
      "year_to": 2024,
      "organisms": ["plants"],
      "topics": ["botany"]
    }
  }'

# Generate academic overview
curl -X POST "http://localhost:8000/api/v1/search/search/overview" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "effects of spaceflight on human immune system",
    "mode": "academic"
  }'
```

---

## ⚠️ Error Handling

### Common Error Responses

**400 Bad Request**
```json
{
  "detail": "Invalid search parameters"
}
```

**422 Validation Error**
```json
{
  "detail": [
    {
      "loc": ["body", "query"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**500 Internal Server Error**
```json
{
  "detail": "Internal Server Error: Database connection failed"
}
```

### Rate Limiting

- **Default**: 100 requests per minute per IP
- **Academic Overview**: 10 requests per minute per IP
- **Headers**: Rate limit information included in response headers

---

## 🔒 Authentication

Currently, the API operates without authentication. Future versions may implement:

- API key authentication
- OAuth 2.0 integration
- Role-based access control

---

## 📈 Monitoring and Analytics

### Search Analytics

The API tracks search analytics including:

- Search query patterns
- Popular research topics
- Response time metrics
- Error rates

### Health Check

```http
GET /api/v1/health
```

Returns API status and database connectivity information.

---

## 🆕 Recent Updates

### Version 1.2.0 (Latest)
- ✅ Implemented BM25 semantic search with WordNet expansion
- ✅ Added academic overview generation with AI analysis
- ✅ Enhanced filtering capabilities
- ✅ Improved error handling and validation
- ✅ Rate limiting implementation

### Version 1.1.0
- ✅ Added hybrid search mode
- ✅ Implemented advanced filtering
- ✅ Enhanced response formatting

### Version 1.0.0
- ✅ Initial release with basic keyword search
- ✅ MongoDB integration
- ✅ RESTful API design

---

## 📞 Support

For technical support, bug reports, or feature requests:

- **Documentation**: [API Docs](http://localhost:8000/docs)
- **Issues**: GitHub Issues
- **Contact**: [Your Contact Information]

---

## 📄 License

This API is part of the AstroBioHubb project. Please refer to the main project license for usage terms and conditions.

