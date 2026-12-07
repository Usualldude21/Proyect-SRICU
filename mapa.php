<?php
/**
 * Mapa del campus con todos los incidentes como pines.
 */
declare(strict_types=1);

$titulo = 'Mapa';
$usar_leaflet = true;
require_once __DIR__ . '/partials/cabecera.php';

$estado_filtro = $_GET['estado'] ?? 'todos';
if (!in_array($estado_filtro, ['no_completado', 'completado', 'todos'], true)) {
    $estado_filtro = 'todos';
}

$resultado = api()->get('/mapa?estado=' . urlencode($estado_filtro));
if (!$resultado['ok']) {
    if ($resultado['estado'] === 401) {
        cerrar_sesion();
    }
    echo '<div class="alerta alerta-error">' . e(mensaje_error($resultado)) . '</div>';
    require __DIR__ . '/partials/pie.php';
    exit;
}

$datos = $resultado['cuerpo'];
$limites = $datos['limites_campus'];
$pines = $datos['pines'];
?>

<section class="cabecera-seccion">
    <h1>Mapa de incidentes</h1>
    <nav class="filtros">
        <a class="btn <?= $estado_filtro === 'todos' ? 'btn-primario' : '' ?>" href="mapa.php?estado=todos">Todos</a>
        <a class="btn <?= $estado_filtro === 'no_completado' ? 'btn-primario' : '' ?>" href="mapa.php?estado=no_completado">Pendientes</a>
        <a class="btn <?= $estado_filtro === 'completado' ? 'btn-primario' : '' ?>" href="mapa.php?estado=completado">Completados</a>
    </nav>
</section>

<div id="mapa-campus" class="mapa mapa-grande"></div>
<p class="nota">Pines rojos: pendientes · Pines verdes: completados. Haz clic en un pin para ver el reporte.</p>

<script>
(function () {
    var limites = <?= json_encode($limites, JSON_UNESCAPED_UNICODE) ?>;
    var pines = <?= json_encode($pines, JSON_UNESCAPED_UNICODE) ?>;

    var esquina1 = [limites.min_lat, limites.min_lng];
    var esquina2 = [limites.max_lat, limites.max_lng];

    var mapa = L.map('mapa-campus', {
        maxBounds: L.latLngBounds(esquina1, esquina2).pad(0.2),
        maxBoundsViscosity: 0.8
    });
    mapa.fitBounds([esquina1, esquina2]);

    L.tileLayer('<?= TILE_URL ?>', {
        attribution: '&copy; Colaboradores de OpenStreetMap',
        maxZoom: 19
    }).addTo(mapa);

    L.rectangle([esquina1, esquina2], {
        color: '#2563eb', weight: 2, fill: false, dashArray: '6 6'
    }).addTo(mapa);

    var iconoPendiente = L.divIcon({
        className: 'pin pin-pendiente',
        html: '<span>⬤</span>',
        iconSize: [18, 18], iconAnchor: [9, 9]
    });
    var iconoCompletado = L.divIcon({
        className: 'pin pin-completado',
        html: '<span>✔</span>',
        iconSize: [18, 18], iconAnchor: [9, 9]
    });

    pines.forEach(function (pin) {
        var marcador = L.marker([pin.latitud, pin.longitud], {
            icon: pin.estado === 'completado' ? iconoCompletado : iconoPendiente
        }).addTo(mapa);
        marcador.bindPopup(
            '<strong>' + pin.titulo + '</strong><br>' +
            pin.departamento_nombre + ' · ▲ ' + pin.total_votos + ' apoyos<br>' +
            '<a href="incidente.php?id=' + pin.id + '">Ver detalle →</a>'
        );
        marcador._icon.id = 'pin-' + pin.id;
    });
})();
</script>

<?php require __DIR__ . '/partials/pie.php'; ?>
