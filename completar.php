<?php
/**
 * Cierra un incidente con foto de evidencia (multipart hacia la API).
 */
declare(strict_types=1);

require_once __DIR__ . '/lib/auth.php';
requiere_rol('departamento');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Location: dashboard.php');
    exit;
}

$incidenteId = (int) ($_POST['incidente_id'] ?? 0);
$foto = ApiCliente::archivo($_FILES['foto_evidencia'] ?? []);

if ($incidenteId > 0) {
    $campos = [];
    if ($foto !== null) {
        $campos['foto_evidencia'] = $foto;
    }
    $respuesta = api()->pedir('PATCH', "/incidentes/{$incidenteId}/completar", $campos ?: null, $foto !== null);
    if (!$respuesta['ok']) {
        $_SESSION['aviso'] = mensaje_error($respuesta);
        header('Location: incidente.php?id=' . $incidenteId);
        exit;
    }
}

header('Location: incidente.php?id=' . $incidenteId);
exit;
