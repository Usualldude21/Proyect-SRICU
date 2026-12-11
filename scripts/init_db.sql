-- Crear la base de datos
CREATE DATABASE IF NOT EXISTS campus_incidentes
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE campus_incidentes;

-- 1. Tabla de Departamentos (Mantenimiento, TI, Conserjería, etc.)
CREATE TABLE IF NOT EXISTS departamentos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NULL,
    activo TINYINT(1) DEFAULT 1
) ENGINE=InnoDB;

-- 2. Tabla de Usuarios (Alumnos, Profesores y Personal de Departamento)
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    matricula_o_nomina VARCHAR(30) NOT NULL UNIQUE,
    nombre_completo VARCHAR(150) NOT NULL,
    correo VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('alumno', 'profesor', 'departamento') NOT NULL DEFAULT 'alumno',
    departamento_id INT NULL, -- Solo aplica si el rol es 'departamento'
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    activo TINYINT(1) DEFAULT 1,
    CONSTRAINT fk_usuario_departamento
        FOREIGN KEY (departamento_id) REFERENCES departamentos(id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

-- 3. Tabla Principal de Incidentes (Publicaciones tipo Reddit)
CREATE TABLE IF NOT EXISTS incidentes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    departamento_id INT NOT NULL, -- A qué área corresponde el problema
    titulo VARCHAR(200) NOT NULL,
    descripcion TEXT NOT NULL,
    estado ENUM('no_completado', 'completado') NOT NULL DEFAULT 'no_completado',
    
    -- Ubicación en el croquis local de OpenStreetMap
    latitud DECIMAL(10, 8) NOT NULL,
    longitud DECIMAL(11, 8) NOT NULL,
    referencia_lugar VARCHAR(150) NULL, -- Ej: "Laboratorio 3, Planta Baja"
    
    -- Fechas de control
    fecha_publicacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    fecha_resolucion DATETIME NULL,
    resuelto_por_usuario_id INT NULL, -- Qué técnico cerró el reporte
    
    CONSTRAINT fk_incidente_autor
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_incidente_departamento
        FOREIGN KEY (departamento_id) REFERENCES departamentos(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_incidente_resolutor
        FOREIGN KEY (resuelto_por_usuario_id) REFERENCES usuarios(id)
        ON DELETE SET NULL,
        
    -- Índices para acelerar el dashboard y los filtros
    INDEX idx_estado (estado),
    INDEX idx_fecha (fecha_publicacion DESC),
    INDEX idx_departamento_estado (departamento_id, estado)
) ENGINE=InnoDB;

-- 4. Tabla de Imágenes (Soporta múltiples fotos grandes por incidente y evidencia de cierre)
CREATE TABLE IF NOT EXISTS imagenes_incidente (
    id INT AUTO_INCREMENT PRIMARY KEY,
    incidente_id INT NOT NULL,
    ruta_relativa VARCHAR(255) NOT NULL, -- Ej: "2026/11/fuga_agua_01.webp"
    nombre_original VARCHAR(255) NOT NULL,
    formato VARCHAR(15) NOT NULL,        -- Ej: "jpg", "png", "webp", "heic"
    peso_bytes BIGINT NOT NULL,          -- Para control de archivos grandes
    tipo_evidencia ENUM('reporte', 'resolucion') NOT NULL DEFAULT 'reporte',
    fecha_subida DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_imagen_incidente
        FOREIGN KEY (incidente_id) REFERENCES incidentes(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. Tabla de Votos / Apoyo (Estilo Reddit: 1 voto por usuario por incidente)
CREATE TABLE IF NOT EXISTS votos_incidente (
    usuario_id INT NOT NULL,
    incidente_id INT NOT NULL,
    fecha_voto DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (usuario_id, incidente_id),
    CONSTRAINT fk_voto_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_voto_incidente
        FOREIGN KEY (incidente_id) REFERENCES incidentes(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 6. Tabla de Comentarios y Bitácora de Seguimiento
CREATE TABLE IF NOT EXISTS comentarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    incidente_id INT NOT NULL,
    usuario_id INT NOT NULL,
    contenido TEXT NOT NULL,
    es_nota_oficial TINYINT(1) DEFAULT 0, -- 1 si lo escribe el departamento técnico
    fecha_comentario DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_comentario_incidente
        FOREIGN KEY (incidente_id) REFERENCES incidentes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_comentario_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==========================================================
-- DATOS INICIALES DE PRUEBA (Para que puedas empezar rápido)
-- ==========================================================

INSERT IGNORE INTO departamentos (nombre, descripcion) VALUES
('Mantenimiento General', 'Plomería, electricidad, mobiliario y estructura'),
('Soporte Técnico y Redes', 'Proyectores, computadoras, Wi-Fi y laboratorios'),
('Conserjería y Limpieza', 'Aseo de aulas, baños y áreas verdes'),
('Seguridad Universitaria', 'Accesos, iluminación exterior y emergencias');
