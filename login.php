<?php
/**
 * Página de inicio de sesión: pide credenciales y guarda el JWT en sesión.
 */
declare(strict_types=1);

require_once __DIR__ . '/lib/auth.php';

// Si ya hay sesión, directo al feed.
if (!empty($_SESSION['token'])) {
    header('Location: feed.php');
    exit;
}

$error = null;

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    validar_csrf();
    $correo = trim((string) ($_POST['correo'] ?? ''));
    $password = (string) ($_POST['password'] ?? '');

    if ($correo === '' || $password === '') {
        $error = 'Escribe tu correo y contraseña.';
    } else {
        $cliente = new ApiCliente();
        $respuesta = $cliente->post('/auth/login', ['correo' => $correo, 'password' => $password]);

        if ($respuesta['ok']) {
            // Evita fijación de sesión: nuevo ID tras autenticar.
            session_regenerate_id(true);
            $_SESSION['token'] = $respuesta['cuerpo']['access_token'];
            $_SESSION['usuario'] = $respuesta['cuerpo']['usuario'];
            $destino = ($respuesta['cuerpo']['usuario']['rol'] ?? '') === 'departamento'
                ? 'dashboard.php'
                : 'feed.php';
            header('Location: ' . $destino);
            exit;
        }
        $error = mensaje_error($respuesta);
    }
}
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Iniciar sesión · SRICU</title>
    <link rel="stylesheet" href="assets/estilos.css">
</head>
<body class="pagina-login">
<div class="tarjeta-login">
    <h1 class="logo logo-grande">SR<span class="logo-icu">ICU</span></h1>
    <p class="subtitulo">Reporte de incidentes universitarios</p>

    <?php if ($error): ?>
        <div class="alerta alerta-error"><?= e($error) ?></div>
    <?php endif; ?>

    <form method="post" class="formulario">
        <?= csrf_campo() ?>
        <label for="correo">Correo institucional</label>
        <input type="email" id="correo" name="correo" required
               placeholder="alumno@universidad.edu.mx" autofocus
               value="<?= e($_POST['correo'] ?? '') ?>">

        <label for="password">Contraseña</label>
        <input type="password" id="password" name="password" required>

        <button type="submit" class="btn btn-primario btn-completo">Entrar</button>
    </form>

</div>
</body>
</html>
