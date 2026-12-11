<?php
/**
 * Configuración global del frontend PHP de SRICU.
 *
 * El frontend consume la API FastAPI del backend mediante cURL del lado
 * del servidor, por lo que el navegador nunca habla directamente con la API
 * y el token JWT vive únicamente en la sesión de PHP.
 */

declare(strict_types=1);

// URL base del backend FastAPI. Se puede sobrescribir sin editar el código:
//   SRICU_API_BASE=http://192.168.1.50:8000 php -S 127.0.0.1:8080 -t .
$apiBase = $_SERVER['SRICU_API_BASE'] ?? getenv('SRICU_API_BASE');
define(
    'API_BASE',
    is_string($apiBase) && $apiBase !== '' ? rtrim($apiBase, '/') : 'http://127.0.0.1:8000'
);

// URL de los mosaicos del mapa Leaflet.
// Modo online: calles, edificios y etiquetas de OpenStreetMap.
// Para volver al modo offline, usar: API_BASE . '/tiles/{z}/{x}/{y}.png'
define('TILE_URL', 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png');

// Zona horaria para formatear fechas que llegan de la API.
date_default_timezone_set('America/Monterrey');

if (session_status() === PHP_SESSION_NONE) {
    session_set_cookie_params([
        'httponly' => true,
        'samesite' => 'Lax',
    ]);
    session_start();
}

// Buffer de salida: permite enviar headers (redirects, 401) aunque la página
// ya haya empezado a imprimir HTML.
ob_start();
