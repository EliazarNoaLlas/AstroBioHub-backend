# BiologicalEntitiesEnhancer con Grok

Clase para extraer, generar y actualizar entidades biológicas en artículos científicos de biología espacial usando Grok (xAI).

## 🚀 Características

- **Extracción de entidades biológicas**: Organismos, genes y proteínas
- **Integración con Grok**: Usando la API de xAI (Elon Musk's AI company)
- **Validación de datos**: Normalización y validación de entidades extraídas
- **Prevención de duplicados**: Combina entidades existentes con nuevas
- **Procesamiento flexible**: Individual o masivo de artículos

## 🛠️ Instalación

### Dependencias

```bash
pip install requests pymongo unidecode
```

### Variables de entorno

```bash
export GROK_API_KEY="tu_api_key_de_grok_aqui"
export MONGODB_URI="mongodb://localhost:27017/"
```

## 📖 Uso básico

### Procesamiento de todos los artículos

```python
from Preprocesamiento.agregar_bio_entities import BiologicalEntitiesEnhancer

# Crear instancia
enhancer = BiologicalEntitiesEnhancer()

# Conectar y procesar
enhancer.connect()
enhancer.enhance_all_articles()
enhancer.close()
```

### Procesamiento de un artículo específico

```python
# Procesar artículo por PMCID
entities = enhancer.enhance_single_article("PMC4703638")

print(f"Organismos: {len(entities['organisms'])}")
print(f"Genes: {len(entities['genes'])}")
print(f"Proteínas: {len(entities['proteins'])}")
```

### Configuración personalizada

```python
enhancer = BiologicalEntitiesEnhancer(
    mongo_uri="mongodb://localhost:27017/",
    database="space_biology",
    collection="articles",
    grok_model="grok-beta"  # Modelo de Grok
)
```

## 🏗️ Estructura de datos

### Organismos

```json
{
  "scientific_name": "Mus musculus",
  "common_name": "House mouse",
  "strain": "C57BL/6",
  "taxonomy_id": "10090",
  "model_organism": true,
  "space_flown": true,
  "study_role": "primary",
  "sample_size": 45,
  "age_weeks": 8,
  "sex": "male",
  "weight_grams": 25.3
}
```

### Genes

```json
{
  "symbol": "HSP70",
  "name": "Heat Shock Protein 70",
  "gene_id": "15511",
  "organism": "Mus musculus",
  "function": "Molecular chaperone involved in stress response",
  "expression_change": {
    "direction": "upregulated",
    "fold_change": 2.3,
    "condition": "post-flight"
  }
}
```

### Proteínas

```json
{
  "name": "Corticosterone",
  "type": "hormone",
  "function": "Stress hormone",
  "measurement": {
    "value": 145.6,
    "unit": "ng/ml",
    "method": "ELISA",
    "timepoint": "pre-flight"
  }
}
```

## 🔧 Métodos principales

### `enhance_all_articles(force_regenerate=False, max_articles=None)`

Procesa todos los artículos en la colección MongoDB.

**Parámetros:**
- `force_regenerate`: Si True, regenera entidades incluso si ya existen
- `max_articles`: Número máximo de artículos a procesar (útil para pruebas)

### `enhance_single_article(pmcid, force_regenerate=False)`

Procesa un artículo específico por PMCID.

**Parámetros:**
- `pmcid`: PMCID del artículo a procesar
- `force_regenerate`: Si True, regenera entidades incluso si ya existen

**Retorna:**
- `dict`: Entidades biológicas extraídas

### `generate_biological_entities_with_llm(title, abstract, introduction, methods, sections)`

Genera entidades biológicas usando Grok.

**Parámetros:**
- `title`: Título del artículo
- `abstract`: Resumen del artículo
- `introduction`: Introducción (opcional)
- `methods`: Sección de métodos (opcional)
- `sections`: Secciones adicionales (opcional)

**Retorna:**
- `dict`: Entidades biológicas extraídas

## 🛠️ Validación de datos

La clase incluye métodos de validación automática:

- **Organismos**: Verifica nombres científicos válidos y campos requeridos
- **Genes**: Valida símbolos de genes y nombres
- **Proteínas**: Verifica nombres y campos básicos

## 🎯 Modelos de Grok disponibles

- **grok-beta**: Modelo principal de Grok (recomendado)

## 📊 Ejemplo de salida

```
🧬 Procesando 150 artículos para entidades biológicas...
✅ PMC4703638: 5 entidades biológicas actualizadas
✅ PMC1234567: 3 entidades biológicas actualizadas
⏭️ PMC9876543: Ya tiene entidades biológicas, saltando

=== RESUMEN FINAL ===
🔹 Artículos actualizados: 25
🤖 Entidades generadas con Grok: 25
⏭️ Artículos saltados: 125
📊 Total procesados: 150
```

## 🚨 Consideraciones importantes

1. **API Key de Grok**: Necesitas una API key válida de xAI
2. **Rate Limits**: Grok tiene límites de velocidad que se respetan automáticamente
3. **Calidad de datos**: La calidad depende del contenido del artículo
4. **Validación**: Siempre revisa las entidades extraídas para verificar precisión

## 🔍 Debugging

Para debugging, configura el logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📝 Scripts de uso

### Script principal
```bash
python agregar_bio_entities.py
```

### Configuraciones avanzadas
```bash
python configuracion_grok.py
```

### Pruebas
```bash
python probar_grok_bio_entities.py
```

## 🔧 Configuraciones disponibles

### Ultra Económica
- Modelo: grok-beta
- Pausa: 2 segundos entre requests
- Lotes pequeños

### Balanceada
- Modelo: grok-beta
- Pausa: 1 segundo entre requests
- Límite moderado

### Premium
- Modelo: grok-beta
- Pausa: 0.5 segundos entre requests
- Límite alto

## 💡 Ventajas de Grok

1. **Velocidad**: Grok es conocido por su rapidez
2. **Innovación**: Modelo más reciente con capacidades avanzadas
3. **Flexibilidad**: API compatible con OpenAI
4. **Costo-efectivo**: Precios competitivos

## 🛡️ Protecciones implementadas

- ✅ Detección automática de errores de quota
- ✅ Pausas automáticas en caso de rate limiting
- ✅ Límites configurables de artículos
- ✅ Manejo graceful de errores
- ✅ Configuraciones económicas por defecto

## 📄 Notas de desarrollo

- La clase sigue el mismo patrón que `KeywordEnhancer` para consistencia
- Se integra con la estructura de datos existente de MongoDB
- Maneja errores gracefully y continúa procesamiento
- Evita duplicados usando identificadores únicos por categoría
- Usa la API REST de Grok con requests HTTP

## 🤝 Contribuciones

Para contribuir:

1. Fork el repositorio
2. Crea una rama para tu feature
3. Añade tests si es necesario
4. Envía un pull request

## 📄 Licencia

Este proyecto sigue la misma licencia que el proyecto principal.

