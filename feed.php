<?php
/**
 * Feed público de incidentes con filtros, paginación y votos de apoyo.
 */
declare(strict_types=1);

$titulo = 'Incidentes';
require_once __DIR__ . '/partials/cabecera.php';

$pagina = max(1, (int) ($_GET['pagina'] ?? 1));
$estado = $_GET['estado'] ?? '';
$departamento = (int) ($_GET['departamento_id'] ?? 0);
$busqueda = trim((string) ($_GET['busqueda'] ?? ''));

// Filtros para la API.
$parametros = ['pagina=' . $pagina, 'por_pagina=10'];
if (in_array($estado, ['no_completado', 'completado'], true)) {
    $parametros[] = 'estado=' . $estado;
}
if ($departamento > 0) {
    $parametros[] = 'departamento_id=' . $departamento;
}
if ($busqueda !== '') {
    $parametros[] = 'busqueda=' . urlencode($busqueda);
}

$resultado = api()->get('/incidentes?' . implode('&', $parametros));
if (!$resultado['ok']) {
    if ($resultado['estado'] === 401) {
        cerrar_sesion();
    }
    echo '<div class="alerta alerta-error">' . e(mensaje_error($resultado)) . '</div>';
    require __DIR__ . '/partials/pie.php';
    exit;
}

$feed = $resultado['cuerpo'];
$items = $feed['items'] ?? [];

// Catálogo de departamentos para el filtro.
$departamentos = api()->get('/departamentos')['cuerpo'] ?? [];

// Filtros activos para reconstruir enlaces.
$filtros = [];
if ($busqueda !== '') {
    $filtros['busqueda'] = $busqueda;
}
if ($departamento > 0) {
    $filtros['departamento_id'] = $departamento;
}
if (in_array($estado, ['no_completado', 'completado'], true)) {
    $filtros['estado'] = $estado;
}
$enlace_pagina = function (int $num) use ($filtros): string {
    return 'feed.php?' . http_build_query(array_merge($filtros, ['pagina' => $num]));
};
?>

<section class="cabecera-seccion">
    <h1>Incidentes del campus</h1>
    <form class="filtros" method="get" action="feed.php">
        <input type="search" name="busqueda" placeholder="Buscar en título o descripción…"
               value="<?= e($busqueda) ?>">
        <select name="estado">
            <option value="">Todos los estados</option>
            <option value="no_completado" <?= $estado === 'no_completado' ? 'selected' : '' ?>>Pendientes</option>
            <option value="completado" <?= $estado === 'completado' ? 'selected' : '' ?>>Completados</option>
        </select>
        <select name="departamento_id">
            <option value="">Todos los departamentos</option>
            <?php foreach ($departamentos as $dep): ?>
                <option value="<?= (int) $dep['id'] ?>" <?= $departamento === (int) $dep['id'] ? 'selected' : '' ?>>
                    <?= e($dep['nombre']) ?>
                </option>
            <?php endforeach; ?>
        </select>
        <button class="btn" type="submit">Filtrar</button>
    </form>
</section>

<?php if (!$items): ?>
    <div class="tarjeta vacio">No hay incidentes que coincidan con los filtros.</div>
<?php endif; ?>

<div class="listado">
    <?php foreach ($items as $item): ?>
        <article class="tarjeta incidente estado-<?= e($item['estado']) ?>">
            <div class="incidente-votos <?= $item['voto_propio'] ? 'votado' : '' ?>">
                <form method="post" action="votar.php">
                    <?= csrf_campo() ?>
                    <input type="hidden" name="incidente_id" value="<?= (int) $item['id'] ?>">
                    <input type="hidden" name="volver" value="<?= e($_SERVER['REQUEST_URI'] ?? 'feed.php') ?>">
                    <input type="hidden" name="tenia_voto" value="<?= $item['voto_propio'] ? '1' : '0' ?>">
                    <button type="submit" class="btn-voto" title="<?= $item['voto_propio'] ? 'Quitar mi voto' : 'Apoyar este incidente' ?>">
                        ▲
                    </button>
                </form>
                <span class="votos-cantidad"><?= (int) $item['total_votos'] ?></span>
            </div>

            <?php if (!empty($item['imagen_portada'])): ?>
                <a class="incidente-portada" href="incidente.php?id=<?= (int) $item['id'] ?>">
                    <img src="<?= e(ApiCliente::urlAbsoluta($item['imagen_portada'])) ?>" alt="Foto del incidente">
                </a>
            <?php endif; ?>

            <div class="incidente-cuerpo">
                <div class="incidente-meta">
                    <span class="estado"><?= $item['estado'] === 'completado' ? '✔ Completado' : '⏳ Pendiente' ?></span>
                    <span class="departamento"><?= e($item['departamento_nombre']) ?></span>
                    <span class="autor">por <?= e($item['autor_nombre']) ?></span>
                    <span class="fecha"><?= e(fecha_legible($item['fecha_publicacion'])) ?></span>
                </div>
                <h2><a href="incidente.php?id=<?= (int) $item['id'] ?>"><?= e($item['titulo']) ?></a></h2>
                <p class="descripcion"><?= e($item['descripcion']) ?></p>
                <div class="incidente-pie">
                    <?php if ($item['referencia_lugar']): ?>
                        <span class="lugar">📍 <?= e($item['referencia_lugar']) ?></span>
                    <?php endif; ?>
                    <span class="comentarios-count">💬 <?= (int) $item['total_comentarios'] ?></span>
                    <a class="ver-mas" href="incidente.php?id=<?= (int) $item['id'] ?>">Ver detalle →</a>
                </div>
            </div>
        </article>
    <?php endforeach; ?>
</div>

<?php if (($feed['total_paginas'] ?? 1) > 1): ?>
<nav class="paginacion">
    <?php if ($pagina > 1): ?>
        <a class="btn" href="<?= e($enlace_pagina($pagina - 1)) ?>">← Anterior</a>
    <?php endif; ?>
    <span>Página <?= (int) $feed['pagina'] ?> de <?= (int) $feed['total_paginas'] ?> (<?= (int) $feed['total'] ?> reportes)</span>
    <?php if ($pagina < (int) $feed['total_paginas']): ?>
        <a class="btn" href="<?= e($enlace_pagina($pagina + 1)) ?>">Siguiente →</a>
    <?php endif; ?>
</nav>
<?php endif; ?>

<?php require __DIR__ . '/partials/pie.php'; ?>
