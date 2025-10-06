# Instrucciones para Reiniciar el Backend

## Problemas Corregidos

### 1. ✅ Error de CORS
- **Problema**: El backend no permitía requests desde `localhost:5173` (Vite dev server)
- **Solución**: Agregado `localhost:5173` y `127.0.0.1:5173` a la lista de CORS_ORIGINS en `app/config.py`

### 2. ✅ Estructura de Endpoints
- **Problema**: El frontend estaba usando endpoints incorrectos
- **Solución**: Actualizado `API_BASE_URL` para usar `/api/v1` como prefijo base

### 3. ✅ Error de HTML Anidado
- **Problema**: Elementos `<p>` anidados en SummaryDiscoverPage causaban errores de hidratación
- **Solución**: Corregido el HTML para evitar elementos `<p>` anidados

## Pasos para Reiniciar el Backend

### 1. Detener el servidor backend actual
```bash
# Si está corriendo con uvicorn directamente
Ctrl + C

# O si está corriendo en un proceso separado
pkill -f "uvicorn"
```

### 2. Reiniciar el backend
```bash
# Desde la raíz del proyecto
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# O usando el archivo main.py directamente
python main.py
```

### 3. Verificar que el backend esté funcionando
```bash
# Verificar que el servidor responda
curl http://localhost:8000/

# Verificar endpoints de búsqueda
curl http://localhost:8000/api/v1/search/autocomplete?q=test&limit=5
```

## Configuración Actualizada

### Backend (app/config.py)
```python
CORS_ORIGINS: List[str] = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",  # Vite dev server
    "http://127.0.0.1:5173",  # Vite dev server
]
```

### Frontend (src/services/api.js)
```javascript
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
```

## Endpoints Disponibles

Una vez reiniciado el backend, los siguientes endpoints estarán disponibles:

- `POST /api/v1/search/` - Búsqueda principal
- `POST /api/v1/search/overview` - Generar overview
- `GET /api/v1/search/autocomplete` - Autocompletado
- `GET /api/v1/search/history` - Historial de búsquedas
- `GET /api/v1/search/saved` - Búsquedas guardadas
- `POST /api/v1/search/saved` - Guardar búsqueda
- `DELETE /api/v1/search/saved/{search_id}` - Eliminar búsqueda
- `POST /api/v1/search/papers/preview` - Vista previa de artículos

## Prueba de la Integración

1. **Asegurar que ambos servidores estén corriendo:**
   - Backend: `http://localhost:8000`
   - Frontend: `http://localhost:5173`

2. **Probar la búsqueda:**
   - Ir a `http://localhost:5173`
   - Escribir "microgravity" en el SearchBar
   - Verificar que se realicen las llamadas a la API sin errores de CORS

3. **Verificar en la consola del navegador:**
   - No debería haber errores de CORS
   - Las requests deberían llegar al backend correctamente
   - Los resultados deberían mostrarse en la interfaz

## Troubleshooting

### Si persisten errores de CORS:
1. Verificar que el backend se haya reiniciado correctamente
2. Limpiar cache del navegador
3. Verificar que ambos servidores estén en los puertos correctos

### Si los endpoints no funcionan:
1. Verificar que la URL base sea `http://localhost:8000/api/v1`
2. Comprobar que el backend esté respondiendo en `/docs` para ver la documentación de la API

### Si hay problemas de datos:
1. Verificar que MongoDB esté corriendo
2. Comprobar que la colección `articles` tenga datos
3. Revisar logs del backend para errores específicos
