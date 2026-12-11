<?php
/**
 * Alterna el voto de apoyo del usuario sobre un incidente (POST).
 *
 * El formulario envía "tenia_voto" para decidir si se agrega o se quita.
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
$volver = (string) ($_POST['volver'] ?? 'feed.php');
$teniaVoto = ($_POST['tenia_voto'] ?? '0') === '1';

// Solo rutas internas del propio frontend.
if (str_contains($volver, '://') || str_starts_with($volver, '/')) {
    $volver = 'feed.php';
}

if ($incidenteId > 0) {
    if ($teniaVoto) {
        api()->pedir('DELETE', "/incidentes/{$incidenteId}/voto");
    } else {
        api()->post("/incidentes/{$incidenteId}/voto", []);
    }
}

header('Location: ' . ltrim($volver, '/'));
exit;
