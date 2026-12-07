<?php
/**
 * Configuración global del frontend PHP de SRICU.
 *
 * El frontend consume la API FastAPI del backend mediante cURL del lado
 * del servidor, por lo que el navegador nunca habla directamente con la API
 * y el token JWT vive únicamente en la sesión de PHP.
 */

declare(strict_types=1);

// URL base del backend FastAPI (ajustar si el backend corre en otro host/puerto).
const API_BASE = 'http://127.0.0.1:8000';

// URL de los mosaicos del mapa Leaflet.
// Online:  'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
// Offline: API_BASE . '/tiles/{z}/{x}/{y}.png'  (requiere mosaicos descargados).
const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

// Zona horaria para formatear fechas que llegan de la API.
date_default_timezone_set('America/Monterrey');

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}
