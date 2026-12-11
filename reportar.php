<?php
/**
- Crear un nuevo reporte de incidente con foto y ubicación en el mapa.
 */
declare(strict_types=1);

require_once __DIR__ . '/lib/auth.php';
requiere_rol('alumno', 'profesor');

$titulo = 'Nuevo reporte';
$usar_leaflet = true;

$error = null;

// Catálogo de departamentos y límites del campus.
$departamentos = api()->get('/departamentos')['cuerpo'] ?? [];
$limites = api()->get('/mapa')['cuerpo']['limites_campus'] ?? [
    'min_lat' => 25.761110, 'max_lat' => 25.764170,
    'min_lng' => -103.016330, 'max_lng' => -103.008370,
];

$ruta_geojson = __DIR__ . '/campus.geojson';
$edificios = is_file($ruta_geojson)
    ? json_decode((string) file_get_contents($ruta_geojson), true)
    : null;

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    validar_csrf();
    $foto = ApiCliente::archivo($_FILES['foto'] ?? []);
    $campos = [
        'titulo' => trim((string) ($_POST['titulo'] ?? '')),
        'descripcion' => trim((string) ($_POST['descripcion'] ?? '')),
        'departamento_id' => (string) ((int) ($_POST['departamento_id'] ?? 0)),
        'latitud' => (string) ((float) ($_POST['latitud'] ?? 0)),
        'longitud' => (string) ((float) ($_POST['longitud'] ?? 0)),
        'referencia_lugar' => trim((string) ($_POST['referencia_lugar'] ?? '')),
    ];
    if ($foto !== null) {
        $campos['foto'] = $foto;
    }

    if ($foto === null) {
        $error = 'La fotografía del incidente es obligatoria.';
    } else {
        $respuesta = api()->pedir('POST', '/incidentes', $campos, true);
        if ($respuesta['ok']) {
            header('Location: incidente.php?id=' . (int) $respuesta['cuerpo']['id']);
            exit;
        }
        if ($respuesta['estado'] === 401) {
            cerrar_sesion();
        }
        $error = mensaje_error($respuesta);
    }
}

require_once __DIR__ . '/partials/cabecera.php';
?>

<section class="cabecera-seccion">
    <h1>Reportar un incidente</h1>
    <p class="nota">Haz clic en el mapa para marcar dónde ocurre el problema. Solo se aceptan puntos dentro del campus.</p>
</section>

<?php if ($error): ?>
    <div class="alerta alerta-error"><?= e($error) ?></div>
<?php endif; ?>

<form method="post" enctype="multipart/form-data" class="formulario formulario-reportar" id="form-reportar">
    <?= csrf_campo() ?>
    <div class="fila">
        <div class="columna">
            <label for="titulo">Título del incidente *</label>
            <input type="text" id="titulo" name="titulo" required minlength="3" maxlength="200"
                   value="<?= e($_POST['titulo'] ?? '') ?>" placeholder="Fuga de agua en edificio B">

            <label for="descripcion">Descripción *</label>
            <textarea id="descripcion" name="descripcion" required minlength="5" maxlength="5000" rows="5"
                      placeholder="Describe el problema con detalle…"><?= e($_POST['descripcion'] ?? '') ?></textarea>

            <label for="departamento_id">Departamento que debe atenderlo *</label>
            <select id="departamento_id" name="departamento_id" required>
                <option value="">Selecciona un departamento…</option>
                <?php foreach ($departamentos as $dep): ?>
                    <option value="<?= (int) $dep['id'] ?>" <?= (int) ($_POST['departamento_id'] ?? 0) === (int) $dep['id'] ? 'selected' : '' ?>>
                        <?= e($dep['nombre']) ?> — <?= e($dep['descripcion'] ?? '') ?>
                    </option>
                <?php endforeach; ?>
            </select>

            <label for="referencia_lugar">Referencia del lugar (opcional)</label>
            <input type="text" id="referencia_lugar" name="referencia_lugar" maxlength="150"
                   value="<?= e($_POST['referencia_lugar'] ?? '') ?>" placeholder="Edificio B, planta baja, baños">

            <label for="foto">Fotografía del incidente * (JPEG, PNG o WEBP, máx. 25 MB)</label>
            <input type="file" id="foto" name="foto" accept="image/jpeg,image/png,image/webp" required>
        </div>

        <div class="columna">
            <label>Ubicación en el campus *</label>
            <div id="mapa-reportar" class="mapa mapa-reportar"></div>
            <input type="hidden" name="latitud" id="latitud" required>
            <input type="hidden" name="longitud" id="longitud" required>
            <p class="nota" id="coordenadas">Sin punto seleccionado. Haz clic en el mapa.</p>
        </div>
    </div>

    <button type="submit" class="btn btn-primario btn-completo">Publicar reporte</button>
</form>

<script>
(function () {
    document.getElementById('form-reportar').addEventListener('submit', function (evento) {
        if (!document.getElementById('latitud').value || !document.getElementById('longitud').value) {
            evento.preventDefault();
            alert('Selecciona la ubicación del incidente en el mapa.');
        }
    });

    if (typeof L === 'undefined') {
        document.getElementById('coordenadas').textContent =
            'No se pudo cargar el mapa. Recarga la página para intentarlo de nuevo.';
        return;
    }

    var limites = <?= json_encode($limites, JSON_UNESCAPED_UNICODE) ?>;
    var edificios = <?= json_encode($edificios, JSON_UNESCAPED_UNICODE) ?>;
    var esquina1 = [limites.min_lat, limites.min_lng];
    var esquina2 = [limites.max_lat, limites.max_lng];

    var mapa = L.map('mapa-reportar', {
        maxBounds: L.latLngBounds(esquina1, esquina2),
        maxBoundsViscosity: 1.0,
        minZoom: 15,
        maxZoom: 19
    });
    mapa.fitBounds([esquina1, esquina2]);

    L.tileLayer('<?= TILE_URL ?>', {
        attribution: '&copy; Colaboradores de OpenStreetMap',
        maxZoom: 19
    }).addTo(mapa);

    L.rectangle([esquina1, esquina2], {
        color: '#2563eb', weight: 2, fill: false, dashArray: '6 6'
    }).addTo(mapa).bindTooltip('Límites del campus');

    var marcador = null;
    function marcarPunto(latlng) {
        var lat = latlng.lat;
        var lng = latlng.lng;
        if (lat < limites.min_lat || lat > limites.max_lat || lng < limites.min_lng || lng > limites.max_lng) {
            alert('El punto está fuera del campus universitario.');
            return;
        }
        if (marcador) {
            marcador.setLatLng(latlng);
        } else {
            marcador = L.marker(latlng).addTo(mapa);
        }
        document.getElementById('latitud').value = lat.toFixed(8);
        document.getElementById('longitud').value = lng.toFixed(8);
        document.getElementById('coordenadas').textContent =
            'Punto seleccionado: ' + lat.toFixed(6) + ', ' + lng.toFixed(6);
    }

    if (edificios && edificios.features) {
        L.geoJSON(edificios, {
            style: {
                color: '#1d4ed8',
                weight: 2,
                fillColor: '#3b82f6',
                fillOpacity: 0.35
            },
            onEachFeature: function (feature, layer) {
                if (feature.properties && feature.properties.nombre) {
                    layer.bindTooltip(feature.properties.nombre, {
                        permanent: true,
                        direction: 'center'
                    });
                }
                layer.on('click', function (evento) {
                    L.DomEvent.stopPropagation(evento);
                    marcarPunto(evento.latlng);
                    var inputRef = document.getElementById('referencia_lugar');
                    if (inputRef && !inputRef.value.trim() && feature.properties && feature.properties.nombre) {
                        inputRef.value = feature.properties.nombre;
                    }
                });
            }
        }).addTo(mapa);
    }

    mapa.on('click', function (evento) {
        marcarPunto(evento.latlng);
    });
})();
</script>

<?php require __DIR__ . '/partials/pie.php'; ?>