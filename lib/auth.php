<?php
/**
 * Helpers de sesión: cliente API autenticado y control de acceso por rol.
 */

declare(strict_types=1);

require_once __DIR__ . '/../config.php';
require_once __DIR__ . '/api.php';

/** Cierra la sesión y redirige al login. */
function cerrar_sesion(): never
{
    $_SESSION = [];
    session_destroy();
    // Descarta cualquier HTML ya generado para que el redirect sea limpio.
    if (ob_get_level() > 0) {
        ob_end_clean();
    }
    header('Location: login.php');
    exit;
}

/** Redirige al login si no hay sesión activa. */
function requiere_sesion(): void
{
    if (empty($_SESSION['token']) || empty($_SESSION['usuario'])) {
        header('Location: login.php');
        exit;
    }
}

/** Redirige al feed si el rol no es el esperado. */
function requiere_rol(string ...$roles): void
{
    requiere_sesion();
    if (!in_array($_SESSION['usuario']['rol'], $roles, true)) {
        header('Location: feed.php');
        exit;
    }
}

/** Cliente API con el token de la sesión actual. */
function api(): ApiCliente
{
    return new ApiCliente($_SESSION['token'] ?? null);
}

/** Escapa texto para HTML. */
function e(?string $texto): string
{
    return htmlspecialchars((string) $texto, ENT_QUOTES, 'UTF-8');
}

/** Token CSRF de la sesión actual. */
function csrf_token(): string
{
    if (empty($_SESSION['csrf_token'])) {
        $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
    }
    return $_SESSION['csrf_token'];
}

/** Campo oculto para formularios POST. */
function csrf_campo(): string
{
    return '<input type="hidden" name="csrf_token" value="' . e(csrf_token()) . '">';
}

/** Rechaza peticiones POST sin token CSRF válido. */
function validar_csrf(): void
{
    $enviado = (string) ($_POST['csrf_token'] ?? '');
    if ($enviado === '' || !hash_equals(csrf_token(), $enviado)) {
        http_response_code(403);
        exit('Solicitud no válida. Recarga la página e inténtalo de nuevo.');
    }
}

/** Formatea una fecha ISO de la API en español. */
function fecha_legible(?string $iso): string
{
    if (!$iso) {
        return '—';
    }
    $momento = strtotime($iso);
    return $momento === false ? '—' : date('d/m/Y H:i', $momento);
}

/** Extrae un mensaje legible del error que devuelve la API. */
function mensaje_error(array $respuesta): string
{
    $detalle = $respuesta['cuerpo']['detail'] ?? 'Error inesperado';
    if (is_array($detalle)) {
        $partes = [];
        foreach ($detalle as $error) {
            $partes[] = is_array($error) ? ($error['msg'] ?? 'Dato inválido') : (string) $error;
        }
        return implode(' | ', $partes);
    }
    return (string) $detalle;
}
