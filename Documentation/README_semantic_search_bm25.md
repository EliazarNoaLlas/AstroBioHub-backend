# Búsqueda Semántica con BM25 + Semantic Expansion

Nueva metodología de búsqueda semántica que no requiere embeddings vectoriales, utilizando expansión de consulta con sinónimos y ranking BM25.

## 🚀 Características

- **Sin embeddings**: No requiere modelos de embeddings pesados
- **Expansión semántica**: Usa WordNet para expandir consultas con sinónimos
- **Ranking BM25**: Algoritmo de ranking textual avanzado
- **Eficiencia**: Procesamiento rápido sin GPU
- **Flexibilidad**: Fácil de configurar y extender

## 🧠 Metodología

### 1. **Expansión Semántica**
- Toma la consulta original
- Busca sinónimos en WordNet
- Incluye antónimos para contexto
- Genera una consulta expandida

### 2. **Ranking BM25**
- Tokeniza documentos (título + abstract)
- Aplica algoritmo BM25 (Okapi BM25)
- Calcula puntajes de relevancia
- Rankea resultados por similitud

### 3. **Ventajas sobre Embeddings**
- No requiere modelos pre-entrenados pesados
- No necesita GPU
- Procesamiento más rápido
- Menor uso de memoria

## 📦 Instalación

### 1. **Instalar dependencias**
```bash
python setup_semantic_search.py
```

### 2. **Dependencias manuales**
```bash
pip install rank-bm25 nltk
```

### 3. **Descargar recursos NLTK**
```python
import nltk
nltk.download("wordnet")
nltk.download("omw-1.4")
nltk.download("punkt")
nltk.download("stopwords")
```

## 🔧 Uso

### API Endpoint
```http
POST /api/v1/search/search/
Content-Type: application/json

{
  "query": "How does weightlessness affect bone density?",
  "mode": "semantic",
  "limit": 10
}
```

### Ejemplo de respuesta
```json
{
  "query": "How does weightlessness affect bone density?",
  "mode": "semantic",
  "results_count": 5,
  "results": [
    {
      "title": "Effects of spaceflight on bone density in mice",
      "pmcid": "PMC1234567",
      "score": 0.85,
      "abstract": "This study investigates...",
      "authors": [...],
      "keywords": [...]
    }
  ]
}
```

## 🧪 Pruebas

### 1. **Probar instalación**
```bash
python test_semantic_search.py
```

### 2. **Verificar componentes**
- ✅ Conexión a MongoDB
- ✅ Expansión semántica con WordNet
- ✅ Búsqueda semántica BM25

## 📊 Comparación de Metodologías

| Aspecto | Embeddings SBERT | BM25 + Semantic Expansion |
|---------|------------------|---------------------------|
| **Base teórica** | Representación vectorial densa | Modelo probabilístico |
| **Requiere embeddings** | ✅ Sí | ❌ No |
| **Velocidad** | Lenta (miles de artículos) | Rápida (texto plano) |
| **Dependencias** | sentence-transformers, numpy | rank-bm25, nltk |
| **Precisión semántica** | Alta (contexto denso) | Media-alta (sinónimos) |
| **Uso de memoria** | Alto | Bajo |
| **GPU requerida** | Recomendada | No |

## 🔍 Flujo de Búsqueda

```mermaid
graph TD
    A[Consulta Original] --> B[Expansión con Sinónimos]
    B --> C[Tokenización]
    C --> D[Corpus de Documentos]
    D --> E[BM25 Ranking]
    E --> F[Puntajes de Relevancia]
    F --> G[Resultados Ordenados]
```

## 🛠️ Configuración Avanzada

### Parámetros BM25
```python
# En el código, puedes ajustar parámetros BM25
bm25 = BM25Okapi(corpus, k1=1.2, b=0.75)
```

### Expansión de Consulta Personalizada
```python
def _expand_query_with_synonyms(self, query: str) -> str:
    # Personalizar expansión aquí
    words = self._tokenize(query)
    expanded = set(words)
    
    # Agregar lógica personalizada
    for word in words:
        # Tu lógica de expansión
        pass
    
    return " ".join(expanded)
```

## 🚀 Extensiones Futuras

### 1. **Expansión Mejorada**
- Integración con Wikipedia API
- Uso de ConceptNet
- Expansión con LLMs (Gemini/OpenAI)

### 2. **Reranking Neural**
- Reranking ligero sin embeddings
- Combinación BM25 + contexto
- Modelos de reranking especializados

### 3. **Optimizaciones**
- Cache de consultas expandidas
- Índices de texto optimizados
- Procesamiento en lotes

## 🔧 Debugging

### Logs Detallados
El sistema incluye logging detallado:
```
🔍 Iniciando búsqueda semántica BM25 para: weightlessness bone density
📝 Consulta expandida: weightlessness bone density microgravity skeletal...
📚 Documentos encontrados: 150
🧠 Corpus preparado con 150 documentos
🔤 Tokens de consulta: ['weightlessness', 'bone', 'density', ...]
📊 Puntajes BM25 calculados: 150
✅ Top 10 resultados encontrados
```

### Problemas Comunes

1. **Error de importación NLTK**
   ```bash
   python -c "import nltk; nltk.download('wordnet')"
   ```

2. **Error de rank-bm25**
   ```bash
   pip install rank-bm25
   ```

3. **Sin resultados**
   - Verificar que hay artículos en MongoDB
   - Comprobar que títulos y abstracts existen

## 📈 Rendimiento

### Benchmarks Típicos
- **Consulta simple**: ~50-100ms
- **Consulta compleja**: ~100-200ms
- **1000 documentos**: ~200-500ms
- **10000 documentos**: ~1-3 segundos

### Optimizaciones
- Cache de consultas expandidas
- Índices MongoDB optimizados
- Procesamiento en lotes
- Filtros de documentos

## 🤝 Contribuciones

Para contribuir:
1. Fork el repositorio
2. Crea una rama para tu feature
3. Añade tests para nuevas funcionalidades
4. Envía un pull request

## 📄 Licencia

Este proyecto sigue la misma licencia que el proyecto principal.

