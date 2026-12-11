<?php
/**
 * Panel del departamento: KPIs e incidentes pendientes por atender.
 */
declare(strict_types=1);

$titulo = 'Mi departamento';
require_once __DIR__ . '/lib/auth.php';
requiere_rol('departamento');
require_once __DIR__ . '/partials/cabecera.php';

$estado = $_GET['estado'] ?? 'no_completado';
if (!in_array($estado, ['no_completado', 'completado', 'todos'], true)) {
    $estado = 'no_completado';
}

$resumen = api()->get('/dashboard/resumen')['cuerpo'] ?? [
    'pendientes' => 0, 'completados' => 0, 'votos_recibidos' => 0, 'comentarios' => 0,
];
$pendientes = api()->get('/dashboard/pendientes?estado=' . urlencode($estado) . '&por_pagina=50')['cuerpo'] ?? [];
$nombre_departamento = '';
foreach ($pendientes as $item) {
    $nombre_departamento = $item['departamento_nombre'];
    break;
}
?>

<section class="cabecera-seccion">
    <h1><?= e($nombre_departamento ?: 'Mi departamento') ?></h1>
    <nav class="filtros">
        <a class="btn <?= $estado === 'no_completado' ? 'btn-primario' : '' ?>" href="dashboard.php?estado=no_completado">Pendientes</a>
        <a class="btn <?= $estado === 'completado' ? 'btn-primario' : '' ?>" href="dashboard.php?estado=completado">Completados</a>
        <a class="btn <?= $estado === 'todos' ? 'btn-primario' : '' ?>" href="dashboard.php?estado=todos">Todos</a>
    </nav>
</section>

<section class="kpis">
    <div class="kpi">
        <span class="kpi-cifra"><?= (int) $resumen['pendientes'] ?></span>
        <span class="kpi-nombre">Pendientes</span>
    </div>
    <div class="kpi">
        <span class="kpi-cifra"><?= (int) $resumen['completados'] ?></span>
        <span class="kpi-nombre">Completados</span>
    </div>
    <div class="kpi">
        <span class="kpi-cifra"><?= (int) $resumen['votos_recibidos'] ?></span>
        <span class="kpi-nombre">Apoyos recibidos</span>
    </div>
    <div class="kpi">
        <span class="kpi-cifra"><?= (int) $resumen['comentarios'] ?></span>
        <span class="kpi-nombre">Comentarios</span>
    </div>
</section>

<h2 class="subseccion">Reportes asignados (ordenados por apoyos)</h2>

<?php if (!$pendientes): ?>
    <div class="tarjeta vacio">No hay reportes en esta vista. Buen trabajo. 🎉</div>
<?php endif; ?>

<div class="listado">
    <?php foreach ($pendientes as $item): ?>
        <article class="tarjeta incidente estado-<?= e($item['estado']) ?>">
            <div class="incidente-votos">
                <span class="votos-cantidad"><?= (int) $item['total_votos'] ?></span>
                <span class="votos-texto">apoyos</span>
            </div>
            <div class="incidente-cuerpo">
                <div class="incidente-meta">
                    <span class="estado"><?= $item['estado'] === 'completado' ? '✔ Completado' : '⏳ Pendiente' ?></span>
                    <span class="autor">por <?= e($item['autor_nombre']) ?></span>
                    <span class="fecha"><?= e(fecha_legible($item['fecha_publicacion'])) ?></span>
                </div>
                <h2><a href="incidente.php?id=<?= (int) $item['id'] ?>"><?= e($item['titulo']) ?></a></h2>
                <p class="descripcion"><?= e($item['descripcion']) ?></p>
                <div class="incidente-pie">
                    <a class="ver-mas" href="incidente.php?id=<?= (int) $item['id'] ?>">
                        <?= $item['estado'] === 'completado' ? 'Ver evidencia →' : 'Atender y cerrar →' ?>
                    </a>
                </div>
            </div>
        </article>
    <?php endforeach; ?>
</div>

<?php require __DIR__ . '/partials/pie.php'; ?>
