# 🧬 AstroBioHubb Articles API - Documentación de Endpoints

## Descripción

La **Articles API** de AstroBioHubb proporciona endpoints completos para la gestión, procesamiento y análisis de artículos científicos de biología espacial, integrados con **Google Gemini** para análisis de IA.

## 📁 Archivos HTTP Disponibles

### 1. `articles_api.http` - **Completo**
- ✅ Todos los endpoints disponibles
- ✅ Casos de uso completos
- ✅ Ejemplos de respuestas
- ✅ Pruebas de error y validación

### 2. `articles_quick_test.http` - **Rápido**
- ⚡ Pruebas básicas y comunes
- 🔍 Casos de uso típicos
- 📊 Flujo completo simplificado

### 3. `articles_gemini_test.http` - **IA**
- 🤖 Pruebas específicas con Gemini
- 📝 Resúmenes y análisis de IA
- 🔍 Insights automáticos

## 🚀 Cómo Usar

### **Paso 1: Configuración**
```bash
# 1. Asegúrate de que el servidor esté ejecutándose
python app/main.py

# 2. Verifica que MongoDB esté conectado
# 3. Configura GEMINI_API_KEY en tu .env
```

### **Paso 2: Seleccionar Archivo**
- **Para pruebas completas**: `articles_api.http`
- **Para pruebas rápidas**: `articles_quick_test.http`
- **Para probar IA**: `articles_gemini_test.http`

### **Paso 3: Ejecutar en VS Code**
1. Abre el archivo `.http` en VS Code
2. Instala la extensión "REST Client"
3. Haz clic en "Send Request" sobre cada endpoint

## 📋 Endpoints Disponibles

### **🔍 Búsqueda y Listado**
```http
GET /api/v1/articles/
GET /api/v1/articles/?conditions=microgravity&limit=10
GET /api/v1/articles/?organisms=Arabidopsis%20thaliana
```

### **📄 Artículos Específicos**
```http
GET /api/v1/articles/{article_id}
GET /api/v1/articles/PMC123456
GET /api/v1/articles/507f1f77bcf86cd799439011
```

### **🤖 Procesamiento con IA**
```http
POST /api/v1/articles/process
POST /api/v1/articles/bulk/process
```

### **📝 Resúmenes Inteligentes**
```http
POST /api/v1/articles/{id}/summary?summary_type=executive
POST /api/v1/articles/{id}/summary?summary_type=technical
POST /api/v1/articles/{id}/summary?summary_type=educational
```

### **🔍 Insights Automáticos**
```http
GET /api/v1/articles/{id}/insights
GET /api/v1/articles/{id}/related?limit=10
```

## 🎯 Casos de Uso Comunes

### **1. Búsqueda Básica**
```http
# Buscar artículos sobre microgravity
GET /api/v1/articles/?conditions=microgravity&limit=10
```

### **2. Análisis Completo**
```http
# 1. Buscar artículos
GET /api/v1/articles/?conditions=microgravity&limit=5

# 2. Obtener detalle
GET /api/v1/articles/{id}

# 3. Generar resumen
POST /api/v1/articles/{id}/summary?summary_type=executive

# 4. Obtener insights
GET /api/v1/articles/{id}/insights

# 5. Encontrar relacionados
GET /api/v1/articles/{id}/related?limit=5
```

### **3. Procesamiento Masivo**
```http
# Procesar múltiples artículos
POST /api/v1/articles/bulk/process
Content-Type: application/json

[
  "PMC111111",
  "PMC222222",
  "PMC333333"
]
```

## 🔧 Filtros Disponibles

### **Organismos**
```http
GET /api/v1/articles/?organisms=Arabidopsis%20thaliana&organisms=Mus%20musculus
```

### **Condiciones Espaciales**
```http
GET /api/v1/articles/?conditions=microgravity&conditions=radiation
```

### **Rango de Años**
```http
GET /api/v1/articles/?year_start=2020&year_end=2024
```

### **Revistas**
```http
GET /api/v1/articles/?journals=Nature&journals=Science
```

### **Misiones Espaciales**
```http
GET /api/v1/articles/?mission=ISS
```

## 🤖 Integración con Gemini

### **Procesamiento Automático**
- ✅ Extracción de entidades biológicas
- ✅ Análisis de contenido científico
- ✅ Generación de embeddings semánticos

### **Resúmenes Inteligentes**
- 📝 **Executive**: Resumen ejecutivo breve
- 🔬 **Technical**: Análisis técnico detallado
- 🎓 **Educational**: Divulgación científica
- 📊 **Structured**: Organizado por secciones

### **Insights Automáticos**
- 🔍 Hallazgos clave identificados
- 💡 Implicaciones científicas
- ⚠️ Limitaciones del estudio
- 🚀 Direcciones futuras

## 📊 Respuestas Esperadas

### **Listado de Artículos**
```json
{
  "total": 150,
  "limit": 20,
  "skip": 0,
  "count": 20,
  "articles": [
    {
      "_id": "507f1f77bcf86cd799439011",
      "title": "Effects of microgravity on plant growth",
      "authors": ["Smith, J.", "Johnson, A."],
      "year": "2023",
      "journal": "Nature",
      "pmcid": "PMC123456",
      "abstract": "This study examines...",
      "organisms": ["Arabidopsis thaliana"],
      "conditions": ["microgravity"],
      "keywords": ["space biology", "plant growth"]
    }
  ]
}
```

### **Resumen Generado**
```json
{
  "article_id": "507f1f77bcf86cd799439011",
  "summary_type": "executive",
  "summary": {
    "title": "Resumen Ejecutivo",
    "key_findings": [
      "La microgravedad afecta significativamente el crecimiento de las plantas",
      "Se observaron cambios en la expresión génica"
    ],
    "implications": [
      "Importante para misiones espaciales de larga duración",
      "Relevante para agricultura en el espacio"
    ],
    "recommendations": [
      "Desarrollar sistemas de cultivo adaptados",
      "Investigar variedades resistentes"
    ]
  }
}
```

## 🚨 Códigos de Error

- **200**: Éxito
- **400**: Parámetros inválidos
- **404**: Artículo no encontrado
- **429**: Rate limit de Gemini
- **500**: Error interno del servidor

## 🔍 Troubleshooting

### **Error 429 (Rate Limit)**
```bash
# Gemini tiene límites de rate, espera unos segundos
# El sistema tiene retry automático implementado
```

### **Error 500 (Gemini)**
```bash
# Verifica que GEMINI_API_KEY esté configurada
# Revisa los logs del servidor
```

### **Respuestas Vacías**
```bash
# Verifica que el artículo tenga contenido
# Comprueba que Gemini esté funcionando
```

## 📈 Monitoreo y Métricas

### **Tiempos de Respuesta Esperados**
- 🔍 Búsquedas: 1-3 segundos
- 📄 Artículos específicos: 0.5-1 segundo
- 🤖 Procesamiento: 10-30 segundos
- 📝 Resúmenes: 5-15 segundos
- 🔍 Insights: 10-20 segundos

### **Logs a Revisar**
```bash
# Logs del servidor
tail -f logs/astrobiohubb.log

# Logs de Gemini
grep "Gemini" logs/astrobiohubb.log
```

## 🎯 Próximas Mejoras

- [ ] **Cache inteligente** para respuestas de Gemini
- [ ] **Batch processing** optimizado
- [ ] **Métricas de calidad** de resúmenes
- [ ] **Filtros avanzados** por entidades
- [ ] **Exportación** de resultados

---

**¡Explora la biología espacial con el poder de la IA!** 🚀🧬

