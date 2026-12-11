# SRICU — Sistema de Reporte de Incidentes Universitarios

Plataforma web multiplataforma (**Linux y Windows**) para el reporte, geolocalización y seguimiento de incidencias de infraestructura y servicios dentro del campus universitario (**Instituto Tecnológico Superior de San Pedro de las Colonias**).

## Características principales

* **Gestión por roles:**
  * **Alumnos y Profesores:** Creación de reportes con fotografía obligatoria (hasta 25 MB), selección de ubicación en el mapa, votación (apoyo) y comentarios.
  * **Departamentos:** Dashboard privado con métricas (KPIs), filtrado de incidentes asignados a su área y cierre de reportes con fotografía de evidencia y nota de resolución.
* **Geolocalización y Capa Vectorial GeoJSON:**
  * Mapa interactivo con **Leaflet** conectado a los mosaicos de **OpenStreetMap** y delimitación estricta de coordenadas (*Bounding Box*) del campus.
  * Capa vectorial **`campus.geojson`** superpuesta con los polígonos y etiquetas de los edificios internos (`Edificio A`, `Edificio B`, `Edificio Sur`, `Aulas extra`, `Edificio Noroeste`), con autocompletado de referencia al hacer clic sobre ellos.
* **Seguridad y validación:** Autenticación mediante JWT almacenado en sesión PHP, protección CSRF en formularios, validación MIME real de imágenes y escape de HTML en popups.

---

## Stack Tecnológico

* **Backend (API REST):** Python 3.10+, FastAPI, MySQL, JWT (`HS256`).
* **Base de Datos:** MySQL 8.0+.
* **Frontend:** PHP 8.1+ (cURL, sesiones nativas), HTML5/CSS3, Leaflet.js.
* **Cartografía:** OpenStreetMap, GeoJSON (`geojson.io`).
---

## Requisitos Previos (Linux y Windows)

    Python 3.10 o superior (en Windows, marcar la opción "Add Python to PATH" durante la instalación).

    MySQL Server 8.0+ activo y accesible en localhost:3306.

    PHP 8.1 o superior con las extensiones curl y fileinfo habilitadas en php.ini, además de los siguientes límites para permitir la subida de fotografías de hasta 25 MB:
        extension=curl
        extension=fileinfo
        upload_max_filesize = 30M
        post_max_size = 35M
---

## Instalación y Ejecución
1. Base de datos MySQL

Crea la base de datos campus_incidentes y carga las tablas y datos de prueba desde la raíz del proyecto:

    mysql -u root -p < scripts/init_db.sql
    mysql -u root -p campus_incidentes < scripts/seed_test_data.sql

2. Configurar variables de entorno (.env)

Copia la plantilla .env.example a .env y edita tu contraseña de MySQL y clave secreta JWT:

Linux:
    cp .env.example .env

Windows:
    copy .env.example .env

3. Instalar dependencias (requiriments.txt) y ejecutar Backend

Crea un entorno virtual e instala las librerías listadas en dependencies/requiriments.txt:

Linux:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r dependencies/requiriments.txt
    uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

Windows:
    python -m venv .venv
    .venv\Scripts\activate
    pip install --upgrade pip
    pip install -r dependencies\requiriments.txt
    uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

API activa en: http://127.0.0.1:8000

Documentación interactiva (Swagger): http://127.0.0.1:8000/docs

4. Ejecutar Frontend (PHP)

Verifica en config.php las URLs de conexión:

    const API_BASE = '[http://127.0.0.1:8000](http://127.0.0.1:8000)';
    const TILE_URL = '[https://tile.openstreetmap.org/](https://tile.openstreetmap.org/){z}/{x}/{y}.png';

En una segunda terminal (tanto en Linux como en Windows), levanta el servidor integrado de PHP desde la raíz del proyecto:
    php -S localhost:8080

Abre en tu navegador: http://localhost:8080/login.php


## Estructura del Proyecto

```text
ProyecSRICU/
├── app/                          # Backend FastAPI
│   ├── main.py                   # Punto de entrada, CORS, routers, /media y /tiles
│   ├── core/                     # Configuración (.env) y seguridad (bcrypt / JWT)
│   ├── db/                       # Conexión y modelos de base de datos
│   ├── routers/                  # Endpoints: /auth, /incidentes, /dashboard, /mapa, /departamentos
│   ├── schemas/                  # Esquemas de validación Pydantic
│   └── services/                 # Almacenamiento por chunks y procesamiento de imágenes
├── dependencies/
│   └── requiriments.txt          # Dependencias de Python (FastAPI, Uvicorn, PyMySQL, etc.)
├── scripts/
│   ├── init_db.sql               # Esquema de la base de datos MySQL
│   ├── seed_test_data.sql        # Datos iniciales de prueba
│   └── map.osm                   # Extracto crudo de OpenStreetMap del campus
├── storage/
│   ├── incidentes/               # Fotografías subidas y evidencias (ignorado en Git)
│   └── map_tiles/                # Carpeta opcional para mosaicos locales ({z}/{x}/{y}.png)
├── lib/                          # Cliente HTTP cURL (api.php) y helpers de sesión (auth.php)
├── partials/                     # Plantillas cabecera.php y pie.php
├── assets/                       # Estilos CSS y recursos locales
├── index.php / login.php         # Acceso y redirección principal
├── feed.php / incidente.php      # Listado general y detalle con comentarios
├── reportar.php                  # Formulario de reporte con selector en mapa y GeoJSON
├── mapa.php                      # Mapa general de incidentes con pines y edificios
├── dashboard.php                 # Panel de gestión para departamentos
├── campus.geojson                # Polígonos vectoriales y nombres de edificios del campus
├── config.php                    # Configuración de API_BASE y TILE_URL
└── .env.example                  # Plantilla de variables de entorno

