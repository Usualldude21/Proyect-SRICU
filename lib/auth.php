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
