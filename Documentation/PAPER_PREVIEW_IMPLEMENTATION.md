# 📄 Implementación de Vista Previa de Artículos (Paper Preview)

## 🎯 Objetivo
Implementar una funcionalidad completa de vista previa de artículos científicos con un modal atractivo que muestre información detallada tanto en modo Discover como Academic.

---

## ✨ Componentes Implementados

### 1. **PaperPreviewModal.jsx**
Nuevo componente modal que muestra la vista previa de un artículo.

**Ubicación:** `AstroBioHub-Frontend/src/components/PaperPreviewModal.jsx`

#### Características Principales:

✅ **Dos Modos de Vista:**
- **Discover Mode** (verde): Vista simplificada y accesible
- **Academic Mode** (azul): Vista técnica con más detalles

✅ **Funcionalidades:**
- Modal con backdrop blur
- Cierre con tecla ESC
- Cierre al hacer clic fuera del modal
- Prevención de scroll del body cuando está abierto
- Animaciones suaves de entrada/salida
- Diseño responsive

✅ **Datos Mostrados (Discover):**
- Título del artículo
- Autores
- Año de publicación
- Topics/temas principales (chips con colores)
- Resumen (summary)

✅ **Datos Mostrados (Academic):**
- Autores (lista completa)
- Highlights/hallazgos destacados
- Abstract completo
- Results
- Conclusions

#### Estructura del Componente:

```jsx
<PaperPreviewModal
  isOpen={boolean}           // Controla visibilidad
  onClose={function}         // Función para cerrar
  previewData={object}       // Datos del preview
  mode={string}              // 'discover' o 'academic'
/>
```

---

### 2. **SearchResults.jsx** (Actualizado)

#### Cambios Implementados:

✅ **Estado del Modal:**
```javascript
const [previewModalOpen, setPreviewModalOpen] = useState(false);
const [currentPreviewData, setCurrentPreviewData] = useState(null);
```

✅ **Funciones de Control:**
```javascript
const handleOpenPreview = (previewData) => {
  setCurrentPreviewData(previewData);
  setPreviewModalOpen(true);
};

const handleClosePreview = () => {
  setPreviewModalOpen(false);
  setTimeout(() => setCurrentPreviewData(null), 300);
};
```

✅ **Integración del Modal:**
```jsx
<PaperPreviewModal
  isOpen={previewModalOpen}
  onClose={handleClosePreview}
  previewData={currentPreviewData}
  mode={selectedMode}
/>
```

---

### 3. **SearchResultCard** (Actualizado)

#### Mejoras:

✅ **Estado de carga:**
```javascript
const [isLoadingPreview, setIsLoadingPreview] = React.useState(false);
```

✅ **Botón de Vista Previa Mejorado:**
- Muestra spinner mientras carga
- Se deshabilita durante la carga
- Indicador visual de estado

```jsx
<button
  onClick={handlePreviewClick}
  disabled={isLoadingPreview}
  className={cn(
    "flex items-center gap-1.5 bg-green-600 hover:bg-green-700...",
    isLoadingPreview && "opacity-50 cursor-not-allowed"
  )}
>
  {isLoadingPreview ? (
    <>
      <svg className="w-4 h-4 animate-spin">...</svg>
      Cargando...
    </>
  ) : (
    <>
      <svg>...</svg>
      Ver detalles
    </>
  )}
</button>
```

---

## 🔌 Integración con Backend

### Endpoint Utilizado:
```http
POST /api/v1/search/papers/preview
Content-Type: application/json

{
  "paper_id": "PMC4136787",
  "mode": "discover"  // o "academic"
}
```

### Respuesta Esperada (Discover):
```json
{
  "authors": ["Author 1", "Author 2"],
  "year": "2014",
  "title": "Title of the paper",
  "topics": ["topic1", "topic2", "topic3"],
  "summary": "Brief summary of the paper..."
}
```

### Respuesta Esperada (Academic):
```json
{
  "authors": ["Author 1", "Author 2", "..."],
  "highlights": ["Highlight 1", "Highlight 2"],
  "abstract": "Full abstract text...",
  "results": "Results section text...",
  "conclusions": "Conclusions section text..."
}
```

---

## 🎨 Diseño Visual

### Modo Discover (Verde)

```
┌─────────────────────────────────────┐
│ [X] Vista Previa Rápida             │
│ Title of the Paper                  │
│ (Header con gradiente verde)        │
├─────────────────────────────────────┤
│                                     │
│ 👥 Autores: Author 1, Author 2      │
│ 📅 Año: 2014                        │
│ ─────────────────────────────────── │
│                                     │
│ 🏷️ Temas Principales:               │
│ [●topic1] [●topic2] [●topic3]       │
│                                     │
│ 📄 Resumen:                         │
│ ┌─────────────────────────────┐    │
│ │ Summary text...             │    │
│ └─────────────────────────────┘    │
│                                     │
├─────────────────────────────────────┤
│        [Cerrar] [Ver completo]      │
└─────────────────────────────────────┘
```

### Modo Academic (Azul)

```
┌─────────────────────────────────────┐
│ [X] Vista Previa Académica          │
│ (Header con gradiente azul)         │
├─────────────────────────────────────┤
│                                     │
│ 👥 Autores                          │
│ [Author 1] [Author 2] [Author 3]    │
│                                     │
│ ⭐ Hallazgos Destacados             │
│ ① Finding 1...                      │
│ ② Finding 2...                      │
│                                     │
│ 📄 Abstract                         │
│ Abstract text...                    │
│                                     │
│ 📊 Resultados                       │
│ Results text...                     │
│                                     │
│ ✅ Conclusiones                     │
│ Conclusions text...                 │
│                                     │
├─────────────────────────────────────┤
│        [Cerrar] [Ver completo]      │
└─────────────────────────────────────┘
```

---

## 🚀 Flujo de Uso

### Para el Usuario:

1. **Búsqueda de Artículos**
   - Usuario realiza búsqueda
   - Se muestran resultados en cards

2. **Click en "Ver detalles"**
   - Botón cambia a "Cargando..." con spinner
   - Se realiza llamada al backend

3. **Vista Previa**
   - Modal aparece con animación suave
   - Se muestra información según el modo
   - Usuario puede leer resumen

4. **Cierre del Modal**
   - Click en "X"
   - Click fuera del modal
   - Tecla ESC
   - Click en "Cerrar"

### Para el Desarrollador:

```javascript
// 1. Usuario hace click en "Ver detalles"
handlePreviewClick() {
  // 2. Se activa loading state
  setIsLoadingPreview(true);
  
  // 3. Llamada al backend
  const result = await getPaperPreview(paperId);
  
  // 4. Si es exitoso, abrir modal
  if (result.success) {
    onOpenPreview(result.data);
  }
  
  // 5. Desactivar loading
  setIsLoadingPreview(false);
}
```

---

## 🎯 Estados del Sistema

### 1. **Estado Inicial**
- Modal cerrado
- Botón "Ver detalles" visible
- Sin datos de preview cargados

### 2. **Estado de Carga**
- Botón muestra "Cargando..." con spinner
- Botón deshabilitado
- Usuario no puede hacer click múltiples veces

### 3. **Estado de Preview Abierto**
- Modal visible con datos
- Backdrop blur activo
- Scroll del body deshabilitado
- ESC key listener activo

### 4. **Estado de Cierre**
- Animación de salida (300ms)
- Datos se limpian después de la animación
- Scroll del body restaurado

---

## 📋 Propiedades de PaperPreviewModal

| Prop | Tipo | Requerido | Descripción |
|------|------|-----------|-------------|
| `isOpen` | boolean | ✅ | Controla la visibilidad del modal |
| `onClose` | function | ✅ | Función callback para cerrar el modal |
| `previewData` | object | ✅ | Datos del preview del artículo |
| `mode` | string | ✅ | Modo de vista: 'discover' o 'academic' |

---

## 🎨 Paleta de Colores

### Modo Discover
- **Primary**: `green-600` (#059669)
- **Background**: `green-50` (#f0fdf4)
- **Border**: `green-200` (#bbf7d0)
- **Chips**: `green-50` + border `green-200`

### Modo Academic
- **Primary**: `blue-600` (#2563eb)
- **Secondary**: `indigo-600` (#4f46e5)
- **Background**: `blue-50` (#eff6ff)
- **Highlights**: `amber-50` (#fffbeb) + `amber-500` (#f59e0b)

### Neutral
- **Backdrop**: `black/60` con blur
- **Text**: `gray-700` - `gray-900`
- **Borders**: `gray-200`

---

## ⌨️ Keyboard Shortcuts

| Tecla | Acción |
|-------|--------|
| `ESC` | Cerrar modal |
| `Tab` | Navegar entre elementos focusables |

---

## 🔧 Funciones Útiles del Store

### `getPaperPreview(paperId)`

```javascript
const { getPaperPreview } = useAppStore();

const result = await getPaperPreview('PMC4136787');

if (result.success) {
  // result.data contiene los datos del preview
  console.log(result.data);
} else {
  // result.error contiene el mensaje de error
  console.error(result.error);
}
```

---

## 🧪 Testing Manual

### Casos de Prueba:

1. **Preview Discover Mode**
   ```javascript
   - Abrir modal en modo discover
   - Verificar que se muestren topics
   - Verificar que se muestre summary
   - Verificar colores verdes
   ```

2. **Preview Academic Mode**
   ```javascript
   - Abrir modal en modo academic
   - Verificar highlights
   - Verificar abstract, results, conclusions
   - Verificar colores azules
   ```

3. **Loading State**
   ```javascript
   - Click en "Ver detalles"
   - Verificar spinner
   - Verificar botón deshabilitado
   - Verificar que no se pueda hacer click múltiple
   ```

4. **Modal Interactions**
   ```javascript
   - Cerrar con ESC
   - Cerrar con click fuera
   - Cerrar con botón X
   - Cerrar con botón "Cerrar"
   - Verificar que scroll se restaure
   ```

5. **Error Handling**
   ```javascript
   - Simular error del backend
   - Verificar que se muestre en consola
   - Verificar que loading state se desactive
   ```

---

## 🐛 Troubleshooting

### Modal no se abre
- Verificar que `isOpen` sea `true`
- Verificar que `previewData` no sea `null`
- Revisar consola por errores

### Datos no se muestran
- Verificar estructura de `previewData`
- Verificar que coincida con el formato esperado
- Revisar respuesta del backend

### Modal no se cierra
- Verificar que `onClose` esté definida
- Verificar listeners de ESC y click outside
- Revisar z-index si hay conflictos

### Animaciones no funcionan
- Verificar que Tailwind esté configurado correctamente
- Verificar que las clases de transición estén aplicadas
- Revisar timing del setTimeout en handleClosePreview

---

## 📚 Archivos Relacionados

- `AstroBioHub-Frontend/src/components/PaperPreviewModal.jsx`
- `AstroBioHub-Frontend/src/components/SearchResults.jsx`
- `AstroBioHub-Frontend/src/store/useAppStore.js`
- `AstroBioHub-Frontend/src/services/searchService.js`

---

## 🚀 Futuras Mejoras Sugeridas

1. **Funcionalidad "Ver artículo completo"**
   - Redirección a página de detalle completo
   - Integración con router

2. **Compartir Preview**
   - Botón para compartir
   - Copy link functionality

3. **Favoritos**
   - Botón para guardar en favoritos
   - Indicador de artículo guardado

4. **Export**
   - Exportar como PDF
   - Exportar como texto

5. **Citation**
   - Botón para copiar citación
   - Diferentes formatos (APA, MLA, etc.)

6. **Toast Notifications**
   - Notificación de error si falla el preview
   - Notificación de éxito al copiar

7. **Skeleton Loading**
   - Mostrar skeleton mientras carga
   - Mejor UX que solo spinner

---

**Última actualización:** 07 de Octubre, 2025  
**Versión:** 1.0.0  
**Autor:** AI Assistant


