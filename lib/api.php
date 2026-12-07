<?php
/**
 * Cliente cURL hacia la API FastAPI del backend SRICU.
 *
 * Toda petición sale del servidor PHP con el token Bearer guardado en sesión,
 * de modo que el navegador nunca necesita credenciales de la API.
 */

declare(strict_types=1);

require_once __DIR__ . '/../config.php';

final class ApiCliente
{
    /** Token Bearer del usuario autenticado (o null si es anónimo). */
    private ?string $token;

    public function __construct(?string $token = null)
    {
        $this->token = $token;
    }

    /**
     * Ejecuta una petición a la API.
     *
     * @param string $metodo      GET, POST, PATCH o DELETE.
     * @param string $ruta        Ruta relativa, p. ej. "/incidentes".
     * @param array|null $datos   JSON asociativo o campos multipart.
     * @param bool $multipart     true para enviar archivos (CURLFile).
     * @return array{ok: bool, estado: int, cuerpo: mixed}
     */
    public function pedir(string $metodo, string $ruta, ?array $datos = null, bool $multipart = false): array
    {
        $sesion = curl_init(API_BASE . $ruta);
        $encabezados = ['Accept: application/json'];

        if ($this->token !== null) {
            $encabezados[] = 'Authorization: Bearer ' . $this->token;
        }

        curl_setopt_array($sesion, [
            CURLOPT_CUSTOMREQUEST => $metodo,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => 20,
            CURLOPT_HTTPHEADER => $encabezados,
        ]);

        if ($datos !== null) {
            if ($multipart) {
                // En multipart no se envía Content-Type: cURL genera el boundary.
                $campos = [];
                foreach ($datos as $nombre => $valor) {
                    $campos[$nombre] = $valor instanceof CURLFile ? $valor : (string) $valor;
                }
                curl_setopt($sesion, CURLOPT_POSTFIELDS, $campos);
            } else {
                $encabezados[] = 'Content-Type: application/json';
                curl_setopt($sesion, CURLOPT_HTTPHEADER, $encabezados);
                curl_setopt($sesion, CURLOPT_POSTFIELDS, json_encode($datos, JSON_UNESCAPED_UNICODE));
            }
        }

        $respuesta = curl_exec($sesion);
        $estado = (int) curl_getinfo($sesion, CURLINFO_RESPONSE_CODE);
        $error = curl_error($sesion);
        curl_close($sesion);

        if ($respuesta === false) {
            return ['ok' => false, 'estado' => 0, 'cuerpo' => ['detail' => 'No se pudo conectar con la API: ' . $error]];
        }

        $decodificado = json_decode((string) $respuesta, true);
        return [
            'ok' => $estado >= 200 && $estado < 300,
            'estado' => $estado,
            'cuerpo' => $decodificado ?? ['raw' => $respuesta],
        ];
    }

    /** Atajo GET. */
    public function get(string $ruta): array
    {
        return $this->pedir('GET', $ruta);
    }

    /** Atajo POST con JSON. */
    public function post(string $ruta, array $datos): array
    {
        return $this->pedir('POST', $ruta, $datos);
    }

    /** Construye un CURLFile a partir de un archivo subido por formulario. */
    public static function archivo(array $subida): ?CURLFile
    {
        if (empty($subida['tmp_name']) || ($subida['error'] ?? UPLOAD_ERR_NO_FILE) !== UPLOAD_ERR_OK) {
            return null;
        }
        $tipo = $subida['type'] ?? 'application/octet-stream';
        return new CURLFile($subida['tmp_name'], $tipo, $subida['name']);
    }

    /** URL del proxy de imágenes del propio frontend (funciona en local y por internet). */
    public static function urlAbsoluta(string $rutaRelativa): string
    {
        // "/media/2026/12/x.png" -> "media.php?ruta=2026/12/x.png"
        $ruta = ltrim($rutaRelativa, '/');
        if (str_starts_with($ruta, 'media/')) {
            $ruta = substr($ruta, 6);
        }
        return 'media.php?ruta=' . urlencode($ruta);
    }
}
