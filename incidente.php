<?php
/**
 * Detalle de un incidente: fotos, votos, hilo de comentarios y cierre.
 */
declare(strict_types=1);

$titulo = 'Detalle';
require_once __DIR__ . '/partials/cabecera.php';

$id = (int) ($_GET['id'] ?? 0);
$resultado = api()->get("/incidentes/{$id}");
if (!$resultado['ok']) {
    if ($resultado['estado'] === 401) {
        cerrar_sesion();
    }
    echo '<div class="alerta alerta-error">' . e(mensaje_error($resultado)) . '</div>';
    require __DIR__ . '/partials/pie.php';
    exit;
}

$incidente = $resultado['cuerpo'];
$es_departamento = $_SESSION['usuario']['rol'] === 'departamento';
$es_de_mi_departamento = $es_departamento
    && (int) $incidente['departamento_id'] === (int) ($_SESSION['usuario']['departamento_id'] ?? 0);
$puede_cerrar = $es_de_mi_departamento && $incidente['estado'] !== 'completado';
$volver = 'feed.php';
?>

<article class="tarjeta detalle">
    <header class="detalle-cabecera">
        <div>
            <div class="incidente-meta">
                <span class="estado"><?= $incidente['estado'] === 'completado' ? '✔ Completado' : '⏳ Pendiente' ?></span>
                <span class="departamento"><?= e($incidente['departamento_nombre']) ?></span>
                <span class="autor">reportado por <?= e($incidente['autor_nombre']) ?></span>
                <span class="fecha"><?= e(fecha_legible($incidente['fecha_publicacion'])) ?></span>
            </div>
            <h1><?= e($incidente['titulo']) ?></h1>
            <p class="descripcion"><?= e($incidente['descripcion']) ?></p>
        </div>

        <div class="incidente-votos <?= $incidente['voto_propio'] ? 'votado' : '' ?>">
            <form method="post" action="votar.php">
                <?= csrf_campo() ?>
                <input type="hidden" name="incidente_id" value="<?= (int) $incidente['id'] ?>">
                <input type="hidden" name="volver" value="incidente.php?id=<?= (int) $incidente['id'] ?>">
                <input type="hidden" name="tenia_voto" value="<?= $incidente['voto_propio'] ? '1' : '0' ?>">
                <button type="submit" class="btn-voto" title="<?= $incidente['voto_propio'] ? 'Quitar mi voto' : 'Apoyar' ?>">▲</button>
            </form>
            <span class="votos-cantidad"><?= (int) $incidente['total_votos'] ?></span>
            <span class="votos-texto">apoyos</span>
        </div>
    </header>

    <ul class="datos-extra">
        <li><strong>Ubicación:</strong> lat <?= e((string) $incidente['latitud']) ?>, lng <?= e((string) $incidente['longitud']) ?></li>
        <?php if ($incidente['referencia_lugar']): ?>
            <li><strong>Referencia:</strong> <?= e($incidente['referencia_lugar']) ?></li>
        <?php endif; ?>
        <li><strong>Última actualización:</strong> <?= e(fecha_legible($incidente['fecha_actualizacion'])) ?></li>
        <?php if ($incidente['estado'] === 'completado' && $incidente['fecha_resolucion']): ?>
            <li><strong>Resuelto:</strong> <?= e(fecha_legible($incidente['fecha_resolucion'])) ?></li>
        <?php endif; ?>
        <li><a href="mapa.php#pin-<?= (int) $incidente['id'] ?>">Ver en el mapa →</a></li>
    </ul>

    <?php if ($incidente['imagenes']): ?>
        <section class="galeria">
            <h2>Evidencia</h2>
            <div class="galeria-imagenes">
                <?php foreach ($incidente['imagenes'] as $imagen): ?>
                    <figure class="evidencia tipo-<?= e($imagen['tipo_evidencia']) ?>">
                        <img src="<?= e(ApiCliente::urlAbsoluta($imagen['url'])) ?>"
                             alt="<?= e($imagen['nombre_original']) ?>">
                        <figcaption>
                            <?= $imagen['tipo_evidencia'] === 'resolucion' ? 'Evidencia de resolución' : 'Foto del reporte' ?>
                            · <?= e($imagen['nombre_original']) ?>
                        </figcaption>
                    </figure>
                <?php endforeach; ?>
            </div>
        </section>
    <?php endif; ?>
</article>

<?php if ($puede_cerrar): ?>
<section class="tarjeta cerrar">
    <h2>Cerrar incidente</h2>
    <p class="nota">Marca este reporte como completado, describe la solución y adjunta una foto de evidencia (opcional).</p>
    <form method="post" action="completar.php" enctype="multipart/form-data" class="formulario formulario-cierre">
        <?= csrf_campo() ?>
        <input type="hidden" name="incidente_id" value="<?= (int) $incidente['id'] ?>">
        <label for="comentario_cierre">Nota de cierre (opcional)</label>
        <textarea id="comentario_cierre" name="comentario_cierre" rows="3" maxlength="2000"
                  placeholder="Describe cómo se resolvió el incidente…"></textarea>
        <label for="foto_evidencia">Fotografía de evidencia (JPEG, PNG o WEBP, máx. 25 MB)</label>
        <input type="file" id="foto_evidencia" name="foto_evidencia" accept="image/jpeg,image/png,image/webp">
        <button type="submit" class="btn btn-exito">✔ Marcar como completado</button>
    </form>
</section>
<?php endif; ?>

<?php if ($es_de_mi_departamento): ?>
<section class="tarjeta">
    <h2>Zona de administración</h2>
    <p class="nota">Esta acción eliminará permanentemente el reporte, su hilo de comentarios, votos y fotografías.</p>
    <form method="post" action="eliminar.php"
          onsubmit="return confirm('¿Seguro que deseas eliminar este reporte y todos sus comentarios? Esta acción no se puede deshacer.');">
        <?= csrf_campo() ?>
        <input type="hidden" name="incidente_id" value="<?= (int) $incidente['id'] ?>">
        <button type="submit" class="btn btn-peligro">🗑 Eliminar reporte</button>
    </form>
</section>
<?php endif; ?>

<section class="tarjeta comentarios">
    <h2>Seguimiento (<?= count($incidente['comentarios']) ?>)</h2>

    <?php if (!$incidente['comentarios']): ?>
        <p class="vacio">Aún no hay comentarios. Sé el primero en dar seguimiento.</p>
    <?php endif; ?>

    <ol class="hilo">
        <?php foreach ($incidente['comentarios'] as $comentario): ?>
            <li class="comentario <?= $comentario['es_nota_oficial'] ? 'oficial' : '' ?>">
                <div class="comentario-cabecera">
                    <strong><?= e($comentario['autor_nombre']) ?></strong>
                    <span class="rol rol-<?= e($comentario['autor_rol']) ?>"><?= e($comentario['autor_rol']) ?></span>
                    <?php if ($comentario['es_nota_oficial']): ?>
                        <span class="etiqueta-oficial">nota oficial</span>
                    <?php endif; ?>
                    <span class="fecha"><?= e(fecha_legible($comentario['fecha_comentario'])) ?></span>
                </div>
                <p><?= e($comentario['contenido']) ?></p>
            </li>
        <?php endforeach; ?>
    </ol>

    <form method="post" action="comentario.php" class="formulario">
        <?= csrf_campo() ?>
        <input type="hidden" name="incidente_id" value="<?= (int) $incidente['id'] ?>">
        <label for="contenido">Agregar comentario</label>
        <textarea id="contenido" name="contenido" rows="3" maxlength="2000" required
                  placeholder="<?= $es_departamento ? 'Se publicará como nota oficial de tu departamento…' : 'Escribe tu comentario…' ?>"></textarea>
        <button type="submit" class="btn btn-primario">Publicar</button>
    </form>
</section>

<?php require __DIR__ . '/partials/pie.php'; ?>
