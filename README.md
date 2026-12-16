# SRICU — Sistema de Reporte de Incidentes Universitarios

Plataforma web multiplataforma (**Linux y Windows**) para el reporte, geolocalización y seguimiento de incidencias de infraestructura y servicios dentro del campus del **Instituto Tecnológico Superior de San Pedro de las Colonias**.

**Versión:** 1.0.0 · **Estado:** MVP funcional · **Repositorio:** <https://github.com/Usualldude21/Proyect-SRICU>

---

## Tabla de contenido

1. [Descripción](#1-descripción)
2. [Características principales](#2-características-principales)
3. [Stack tecnológico](#3-stack-tecnológico)
4. [Arquitectura general](#4-arquitectura-general)
5. [Estructura del proyecto](#5-estructura-del-proyecto)
6. [Requisitos previos](#6-requisitos-previos)
7. [Instalación y ejecución](#7-instalación-y-ejecución)
8. [Roles y credenciales de prueba](#8-roles-y-credenciales-de-prueba)
9. [API REST](#9-api-rest)
10. [Flujo de trabajo Git](#10-flujo-de-trabajo-git)
11. [Autores](#11-autores)

---

## 1. Descripción

SRICU permite a **alumnos y profesores** reportar incidentes del campus con fotografía obligatoria y ubicación geográfica, y a los **departamentos responsables** darles seguimiento, recibir apoyo de la comunidad mediante votos, comentar, cerrar los casos con evidencia de resolución y consultar métricas de su área.

El sistema se compone de un **backend FastAPI** (API REST + MySQL) y un **frontend PHP** que actúa como cliente y proxy de la API, de modo que el navegador nunca accede directamente al backend ni al token JWT.

---

## 2. Características principales

* **Gestión por roles**
  * **Alumno y profesor:** creación de reportes con fotografía obligatoria (hasta 25 MB), selección de ubicación en el mapa, votación (apoyo) y comentarios.
  * **Departamento:** dashboard privado con KPIs, filtrado de incidentes asignados a su área y cierre de reportes con fotografía de evidencia y nota de resolución.
* **Geolocalización y capa vectorial GeoJSON**
  * Mapa interactivo con **Leaflet** conectado a mosaicos de **OpenStreetMap** y delimitación estricta de coordenadas (*Bounding Box*) del campus.
  * Capa vectorial `campus.geojson` con polígonos y etiquetas de los edificios internos (`Edificio A`, `Edificio B`, `Edificio Sur`, `Aulas extra`, `Edificio Noroeste`), con autocompletado de referencia al hacer clic.
  * Soporte de mosaicos locales (`storage/map_tiles/`) para operar sin internet.
* **Seguridad y validación**
  * Autenticación mediante **JWT (HS256)** almacenado en la sesión de PHP.
  * Protección **CSRF** en formularios.
  * Validación MIME real de imágenes y escape de HTML en popups.
  * Contraseñas con hash **bcrypt**.

---

## 3. Stack tecnológico

| Capa | Tecnología |
|---|---|
| Backend (API REST) | Python 3.10+, FastAPI 0.115, SQLAlchemy 2.0, PyMySQL, JWT (HS256) |
| Base de datos | MySQL 8.0+ |
| Frontend | PHP 8.1+ (cURL, sesiones nativas), HTML5, CSS3, JavaScript |
| Cartografía | Leaflet.js, OpenStreetMap, GeoJSON |
| Almacenamiento de imágenes | Sistema de archivos local por chunks (`storage/incidentes/AAAA/MM/`) |

Dependencias exactas del backend: [`dependencies/requiriments.txt`](dependencies/requiriments.txt).

---

## 4. Arquitectura general

```text
+-----------------------+        HTTP (cURL, servidor a servidor)        +------------------------+
|      Navegador        |  --->  PHP (frontend, puerto 8080)  --->      |  FastAPI (puerto 8000) |
| HTML/CSS/JS + Leaflet |  <---  Sesión PHP + proxy media     <---      |  SQLAlchemy + MySQL    |
+-----------------------+                                               +-----------+------------+
        |                                                                           |
        | mosaicos OSM                                                              | archivos
        v                                                                           v
 tile.openstreetmap.org                                              storage/incidentes/AAAA/MM/
```

* El navegador solo habla con PHP; PHP habla con FastAPI mediante `lib/api.php` (cURL).
* El JWT vive en la sesión de PHP y nunca se expone al navegador.
* `config.php` define `API_BASE` y `TILE_URL`.

---

## 5. Estructura del proyecto

```text
ProyecSRICU/
├── app/                          # Backend FastAPI
│   ├── main.py                   # Punto de entrada, CORS, routers, /media y /tiles
│   ├── core/                     # config.py (.env, rutas) y security.py (bcrypt/JWT)
│   ├── db/                       # database.py (motor y sesiones) y models.py (ORM)
│   ├── routers/                  # auth, incidentes, dashboard, departamentos, mapa
│   ├── schemas/                  # Esquemas Pydantic
│   └── services/                 # storage_service.py e image_processor.py
├── dependencies/
│   └── requiriments.txt          # Dependencias de Python
├── scripts/
│   ├── init_db.sql               # Esquema de la base de datos MySQL
│   ├── seed_test_data.sql        # Datos iniciales de prueba
│   ├── seed_local_test.py        # Siembra alternativa vía SQLAlchemy
│   └── map.osm                   # Extracto crudo de OpenStreetMap del campus
├── storage/
│   ├── incidentes/               # Fotografías y evidencias (ignorado en Git)
│   └── map_tiles/                # Mosaicos locales opcionales ({z}/{x}/{y}.png)
├── lib/                          # api.php (cliente cURL) y auth.php (sesión)
├── partials/                     # cabecera.php y pie.php
├── assets/                       # estilos.css y vendor/ (Leaflet local)
├── index.php / login.php         # Acceso y redirección principal
├── feed.php / incidente.php      # Listado general y detalle con comentarios
├── reportar.php                  # Formulario de reporte con mapa y GeoJSON
├── mapa.php                      # Mapa general de incidentes con pines
├── dashboard.php                 # Panel de gestión para departamentos
├── campus.geojson                # Polígonos y nombres de edificios del campus
├── config.php                    # API_BASE y TILE_URL
└── .env.example                  # Plantilla de variables de entorno
```

---

## 6. Requisitos previos

* **Python 3.10+** (en Windows, marcar *Add Python to PATH*).
* **MySQL Server 8.0+** activo en `localhost:3306`.
* **PHP 8.1+** con las extensiones `curl` y `fileinfo` habilitadas en `php.ini`, y estos límites para fotografías de hasta 25 MB:

```ini
extension=curl
extension=fileinfo
upload_max_filesize = 30M
post_max_size = 35M
```

---

## 7. Instalación y ejecución

### 7.1 Crear la base de datos y cargar datos de prueba

```bash
mysql -u root -p < scripts/init_db.sql
mysql -u root -p campus_incidentes < scripts/seed_test_data.sql
```

### 7.2 Configurar variables de entorno

```bash
cp .env.example .env      # Linux
copy .env.example .env    # Windows
```

Editar `.env` con la contraseña real de MySQL y una clave JWT segura:

```env
DATABASE_URL=mysql+pymysql://root:TU_PASSWORD@localhost:3306/campus_incidentes
JWT_SECRET_KEY=cambia_esta_clave_secreta_muy_larga_y_segura
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=480
CAMPUS_MIN_LAT=25.761110
CAMPUS_MAX_LAT=25.764170
CAMPUS_MIN_LNG=-103.016330
CAMPUS_MAX_LNG=-103.008370
MAX_UPLOAD_SIZE_MB=25
CORS_ORIGINS=http://localhost:8080,http://localhost,http://127.0.0.1:8080
```

### 7.3 Instalar dependencias y ejecutar el backend

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r dependencies/requiriments.txt
.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r dependencies\requiriments.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

* API: <http://127.0.0.1:8000>
* Swagger: <http://127.0.0.1:8000/docs>
* ReDoc: <http://127.0.0.1:8000/redoc>

### 7.4 Ejecutar el frontend PHP

En una segunda terminal, desde la raíz del proyecto:

```bash
php -S localhost:8080
```

Abrir: <http://localhost:8080/login.php>

> `config.php` usa `API_BASE = http://127.0.0.1:8000`. Si el backend corre en otro puerto/host, ajustar esa constante o definir la variable de entorno `SRICU_API_BASE`.

---

## 8. Roles y credenciales de prueba

El sistema define tres roles: **alumno**, **profesor** y **departamento**.

| Rol | Correo de ejemplo |
|---|---|
| Alumno | `sofia.mendoza@universidad.edu.mx` |
| Profesor | `carlos.ramirez@universidad.edu.mx` |
| Departamento (Mantenimiento) | `mantenimiento@universidad.edu.mx` |
| Departamento (Soporte TI) | `soporte.ti@universidad.edu.mx` |
| Departamento (Conserjería) | `conserjeria@universidad.edu.mx` |
| Departamento (Seguridad) | `seguridad@universidad.edu.mx` |

Las contraseñas de prueba vigentes se entregan en el documento **`Credenciales_Acceso.pdf`** del paquete de entrega (no se publican en este repositorio por seguridad).

---

## 9. API REST

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/auth/login` | Inicio de sesión; devuelve JWT. |
| `GET` | `/auth/me` | Datos del usuario autenticado. |
| `GET` | `/incidentes` | Feed paginado de incidentes. |
| `POST` | `/incidentes` | Crear reporte con fotografía. |
| `GET` | `/incidentes/{id}` | Detalle con hilo de comentarios. |
| `DELETE` | `/incidentes/{id}` | Eliminar incidente (autor/departamento). |
| `POST` | `/incidentes/{id}/voto` | Apoyar un incidente (1 voto por usuario). |
| `DELETE` | `/incidentes/{id}/voto` | Quitar el voto. |
| `POST` | `/votar` | Alias de votación. |
| `GET` | `/incidentes/{id}/comentarios` | Listar comentarios. |
| `POST` | `/incidentes/{id}/comentarios` | Publicar comentario o nota oficial. |
| `PATCH` | `/incidentes/{id}/completar` | Cerrar incidente con nota y evidencia. |
| `GET` | `/dashboard/resumen` | KPIs del departamento autenticado. |
| `GET` | `/dashboard/pendientes` | Incidentes pendientes del departamento. |
| `GET` | `/mapa` | Pines y límites del campus para Leaflet. |
| `GET` | `/departamentos` | Catálogo de departamentos activos. |
| `GET` | `/media/...` | Archivos de imagen servidos por el backend. |
| `GET` | `/tiles/...` | Mosaicos locales del mapa (modo offline). |

---

## 10. Flujo de trabajo Git

| Rama | Propósito |
|---|---|
| `main` | Versión estable y entregable. |
| `develop` | Integración de features antes de pasar a `main`. |
| `feature/*` | Desarrollo de funcionalidades o correcciones. |
| `testing` | Integración y pruebas. |

Convención de commits: mensajes descriptivos en español, con prefijo cuando aplique (`feat:`, `fix:`, `docs:`, `frontend:`, `backend:`).

Versionado: **SemVer** (`v1.0.0` para la entrega final).

---

## 11. Autores

| Integrante | Cuenta de GitHub |
|---|---|
| Usualldude32 | [@Usualldude21](https://github.com/Usualldude21) |
| Maddoc-hacker | [@Maddoc-hacker](https://github.com/Maddoc-hacker) |

**Institución:** Instituto Tecnológico Superior de San Pedro de las Colonias
**Materia / Proyecto:** SRICU — Sistema de Reporte de Incidentes Universitarios
