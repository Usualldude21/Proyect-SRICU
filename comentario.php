<?php
/**
 * Publica un comentario en un incidente (POST) y regresa al detalle.
 */
declare(strict_types=1);

require_once __DIR__ . '/lib/auth.php';
requiere_sesion();

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Location: feed.php');
    exit;
}

validar_csrf();

$incidenteId = (int) ($_POST['incidente_id'] ?? 0);
$contenido = trim((string) ($_POST['contenido'] ?? ''));

if ($incidenteId > 0 && $contenido !== '') {
    $respuesta = api()->post("/incidentes/{$incidenteId}/comentarios", ['contenido' => $contenido]);
    if (!$respuesta['ok']) {
        $_SESSION['aviso'] = mensaje_error($respuesta);
    }
}

header('Location: incidente.php?id=' . $incidenteId);
exit;
