<?php
/**
 * Encabezado compartido: recibe $titulo y dibuja la barra de navegación.
 */
require_once __DIR__ . '/../lib/auth.php';
requiere_sesion();
$usuario = $_SESSION['usuario'];
$es_departamento = $usuario['rol'] === 'departamento';
$es_creador = in_array($usuario['rol'], ['alumno', 'profesor'], true);
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?= e($titulo ?? 'SRICU') ?> · SRICU</title>
    <link rel="stylesheet" href="assets/estilos.css">
    <?php if (!empty($usar_leaflet)): ?>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <?php endif; ?>
</head>
<body>
<header class="barra">
    <a class="logo" href="feed.php">SR<span class="logo-icu">ICU</span></a>
    <nav class="nav">
        <a href="feed.php">Incidentes</a>
        <a href="mapa.php">Mapa</a>
        <?php if ($es_creador): ?>
            <a class="btn btn-primario" href="reportar.php">+ Reportar</a>
        <?php elseif ($es_departamento): ?>
            <a class="btn btn-primario" href="dashboard.php">Mi departamento</a>
        <?php endif; ?>
    </nav>
    <div class="usuario">
        <span class="usuario-nombre"><?= e($usuario['nombre_completo']) ?></span>
        <span class="usuario-rol rol-<?= e($usuario['rol']) ?>"><?= e($usuario['rol']) ?></span>
        <a class="btn btn-salir" href="logout.php">Salir</a>
    </div>
</header>
<main class="contenido">
<?php if (!empty($_SESSION['aviso'])): $aviso = $_SESSION['aviso']; unset($_SESSION['aviso']); ?>
    <div class="alerta alerta-error"><?= e($aviso) ?></div>
<?php endif; ?>
