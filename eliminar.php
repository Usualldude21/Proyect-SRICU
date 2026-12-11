<?php
/**
 * Elimina un incidente (y sus comentarios/imágenes) desde un departamento.
 */
declare(strict_types=1);

require_once __DIR__ . '/lib/auth.php';
requiere_rol('departamento');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Location: dashboard.php');
    exit;
}

validar_csrf();

$incidenteId = (int) ($_POST['incidente_id'] ?? 0);

if ($incidenteId > 0) {
    $respuesta = api()->pedir('DELETE', "/incidentes/{$incidenteId}");
    if (!$respuesta['ok']) {
        $_SESSION['aviso'] = mensaje_error($respuesta);
        header('Location: incidente.php?id=' . $incidenteId);
        exit;
    }
}

header('Location: dashboard.php');
exit;