<?php
/**
 * Proxy de imágenes: sirve las fotos de incidentes que guarda el backend.
 *
 * Necesario cuando el frontend se expone por internet (túnel o hosting),
 * porque la URL interna de la API (127.0.0.1) solo existe en la máquina
 * donde corre el backend.
 */
declare(strict_types=1);

require_once __DIR__ . '/config.php';

$ruta = (string) ($_GET['ruta'] ?? '');

// Solo rutas seguras: AAAA/archivo.ext o AAAA/MM/archivo.ext, sin salir de medios.
if (!preg_match('#^\d{4}/(?:\d{2}/)?[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$#', $ruta)) {
    http_response_code(400);
    exit('Ruta de imagen no válida');
}

$sesion = curl_init(API_BASE . '/media/' . $ruta);
curl_setopt_array($sesion, [
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT => 15,
    CURLOPT_FOLLOWLOCATION => false,
]);
$datos = curl_exec($sesion);
$estado = (int) curl_getinfo($sesion, CURLINFO_RESPONSE_CODE);
$tipo = (string) curl_getinfo($sesion, CURLINFO_CONTENT_TYPE);
curl_close($sesion);

if ($estado !== 200 || $datos === false) {
    http_response_code(404);
    exit('Imagen no encontrada');
}

$tiposPermitidos = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
if (!in_array($tipo, $tiposPermitidos, true)) {
    $tipo = 'application/octet-stream';
}

header('Content-Type: ' . $tipo);
header('Cache-Control: public, max-age=86400');
echo $datos;
