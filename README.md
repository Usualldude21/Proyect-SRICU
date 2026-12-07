# SRICU · Frontend PHP

Frontend en PHP puro (sin framework) del sistema de reporte de incidentes
universitarios. Consume la API FastAPI de la rama `backend` mediante cURL
del lado del servidor, guardando el JWT en la sesión de PHP.

## Requisitos

- PHP 8.1 o superior (extensión `curl` habilitada, incluida por defecto)
- Backend FastAPI corriendo (rama `backend`)

## Puesta en marcha

1. Levanta el backend (desde la rama `backend`):

   ```
   .venv\Scripts\python -m uvicorn app.main:app --port 8000
   ```

2. Levanta este frontend (desde la rama `frontend`):

   ```
   php -S localhost:8080
   ```

3. Abre <http://localhost:8080/login.php> y entra con una cuenta sembrada
   (ver `scripts/seed_test_data.sql` del backend). Contraseña de prueba: `password`.

## Páginas

| Página | Rol | Función |
|---|---|---|
| `login.php` | todos | Inicio de sesión contra `/auth/login` |
| `feed.php` | todos | Feed con filtros, búsqueda, paginación y votos |
| `incidente.php?id=` | todos | Detalle, galería, comentarios y votación |
| `reportar.php` | alumno, profesor | Nuevo reporte con foto y punto en el mapa |
| `mapa.php` | todos | Croquis Leaflet con todos los pines |
| `dashboard.php` | departamento | KPIs e incidentes por atender |

## Configuración

`config.php` define la URL de la API (`API_BASE`) y la fuente de mosaicos
del mapa (`TILE_URL`). Para modo 100% offline cambia `TILE_URL` a
`API_BASE . '/tiles/{z}/{x}/{y}.png'` (requiere mosaicos descargados en el
backend).

## Estructura

```
config.php          Configuración (URL de la API, tiles, sesión)
lib/api.php          Cliente cURL hacia la API con token Bearer
lib/auth.php         Sesión, roles y helpers (e, fecha_legible, errores)
partials/            Cabecera y pie compartidos
assets/estilos.css   Estilos globales
```

Las acciones (votar, comentar, completar) se envían por POST a sus
respectivos scripts PHP, que llaman a la API y redirigen de vuelta.
