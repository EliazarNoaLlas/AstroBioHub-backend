# 🕸️ Grafo de Conocimiento - AstroBioHubb

## Descripción

El **Grafo de Conocimiento** es una nueva funcionalidad de AstroBioHubb que visualiza las relaciones entre artículos científicos, organismos estudiados y conceptos clave de manera interactiva.

## Características

### 🎯 **Visualización Interactiva**
- **Nodos de Artículos** (🟣): Representan papers científicos
- **Nodos de Organismos** (🟢): Muestran especies estudiadas
- **Nodos de Conceptos** (🔴): Indican temas y keywords
- **Conexiones**: Relaciones entre entidades

### 🛠️ **Controles del Grafo**
- **🕸️ Generar Grafo**: Crea el grafo basado en resultados de búsqueda
- **🗑️ Limpiar**: Elimina el grafo actual
- **🔄 Auto Layout**: Aplica layout automático circular
- **Zoom**: Control deslizante para ajustar el nivel de zoom

### 📊 **Información del Grafo**
- Estadísticas de nodos y conexiones
- Leyenda de colores y tipos
- Contador de entidades por tipo

## Cómo Usar

### 1. **Realizar Búsqueda**
```
1. Ve a la pestaña "🔍 Búsqueda de Artículos"
2. Ingresa tu consulta (ej: "microgravity effects on plants")
3. Selecciona modo de búsqueda (semantic, keyword, hybrid)
4. Haz clic en "🔍 Buscar"
```

### 2. **Generar Grafo**
```
1. Ve a la pestaña "🕸️ Grafo de Conocimiento"
2. Haz clic en "🕸️ Generar Grafo"
3. El grafo se creará automáticamente basado en los resultados
```

### 3. **Explorar Relaciones**
```
• Arrastra nodos para reposicionarlos
• Usa el zoom para acercar/alejar
• Haz clic en "🔄 Auto Layout" para reorganizar
• Observa las conexiones entre entidades
```

## Tipos de Nodos

### 📄 **Artículos Científicos** (🟣)
- **Color**: Púrpura
- **Contenido**: Título del paper
- **Conexiones**: Con organismos estudiados y conceptos

### 🧬 **Organismos** (🟢)
- **Color**: Verde
- **Contenido**: Nombre científico de la especie
- **Conexiones**: Con artículos que los estudian

### 🏷️ **Conceptos/Temas** (🔴)
- **Color**: Rosa
- **Contenido**: Keywords y temas de investigación
- **Conexiones**: Con artículos relacionados

## Tipos de Conexiones

- **"studies"**: Artículo estudia organismo
- **"about"**: Artículo trata sobre concepto
- **"relates"**: Relación entre conceptos

## Ejemplo de Uso

```python
# 1. Búsqueda: "space biology research"
# 2. Resultados: 5 artículos sobre biología espacial
# 3. Organismos: Arabidopsis, Mus musculus, Drosophila
# 4. Conceptos: microgravity, radiation, spaceflight
# 5. Grafo muestra:
#    - 5 nodos de artículos (centro)
#    - 3 nodos de organismos (periferia)
#    - 3 nodos de conceptos (intermedio)
#    - Conexiones basadas en relaciones reales
```

## Ventajas

### 🔍 **Análisis Visual**
- Identifica patrones en la investigación
- Descubre relaciones ocultas entre conceptos
- Visualiza el panorama completo de un tema

### 🎯 **Navegación Intuitiva**
- Interfaz gráfica intuitiva
- Exploración interactiva
- Zoom y pan para detalles

### 📈 **Insights Científicos**
- Organismos más estudiados
- Conceptos más frecuentes
- Artículos más conectados

## Requisitos Técnicos

- **PySide6**: Para la interfaz gráfica
- **QGraphicsView**: Para el renderizado del grafo
- **Math**: Para cálculos de posicionamiento
- **JSON**: Para manejo de datos

## Estructura del Código

```
AstroBioHubbUI.py
├── KnowledgeGraphNode      # Nodos del grafo
├── KnowledgeGraphEdge       # Aristas del grafo  
├── KnowledgeGraphView       # Vista del grafo
├── KnowledgeGraphWidget     # Widget principal
└── create_knowledge_graph_tab()  # Pestaña del grafo
```

## Próximas Mejoras

- [ ] **Filtros dinámicos**: Mostrar/ocultar tipos de nodos
- [ ] **Búsqueda en grafo**: Buscar nodos específicos
- [ ] **Exportar grafo**: Guardar como imagen o JSON
- [ ] **Layouts avanzados**: Force-directed, hierarchical
- [ ] **Animaciones**: Transiciones suaves
- [ ] **Tooltips**: Información detallada al hacer hover

## Contribuir

Para agregar nuevas funcionalidades al grafo:

1. **Nuevos tipos de nodos**: Extender `KnowledgeGraphNode`
2. **Nuevas conexiones**: Modificar `KnowledgeGraphEdge`
3. **Layouts personalizados**: Implementar en `KnowledgeGraphView`
4. **Filtros**: Agregar controles en `KnowledgeGraphWidget`

---

**¡Explora el conocimiento científico de manera visual e interactiva!** 🚀

