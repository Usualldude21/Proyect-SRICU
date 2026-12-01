USE campus_incidentes;

-- 1. Usuarios (3 alumnos, 3 profesores, 4 encargados de departamento: IDs 1 al 10)
INSERT INTO usuarios (
    matricula_o_nomina,
    nombre_completo,
    correo,
    password_hash,
    rol,
    departamento_id,
    activo
) VALUES
-- Alumnos (IDs 1-3)
('22040115', 'Sofía Alejandra Mendoza Ruiz', 'sofia.mendoza@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'alumno', NULL, 1),
('22040289', 'Diego Armando Castillo Torres', 'diego.castillo@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'alumno', NULL, 1),
('23040512', 'Valeria Montserrat Navarro Vega', 'valeria.navarro@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'alumno', NULL, 1),

-- Profesores (IDs 4-6)
('NOM-1042', 'Dr. Carlos Alberto Ramírez Soto', 'carlos.ramirez@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'profesor', NULL, 1),
('NOM-1087', 'Mtra. Laura Elena Domínguez Cruz', 'laura.dominguez@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'profesor', NULL, 1),
('NOM-1124', 'Ing. Fernando Javier Morales Ortiz', 'fernando.morales@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'profesor', NULL, 1),

-- Personal de Departamentos (IDs 7-10 -> deptos 1 a 4)
('DEP-001', 'Lic. Mariana Isabel Herrera Díaz', 'mantenimiento@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'departamento', 1, 1),
('DEP-002', 'Ing. Ana Patricia Reyes Luna', 'soporte.ti@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'departamento', 2, 1),
('DEP-003', 'Sr. Roberto Carlos Mendoza Peña', 'conserjeria@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'departamento', 3, 1),
('DEP-004', 'Cmdte. Héctor Eduardo Silva Ríos', 'seguridad@universidad.edu.mx', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'departamento', 4, 1);

-- 2. Incidentes de ejemplo (IDs 1-4)
INSERT INTO incidentes (
    usuario_id,
    departamento_id,
    titulo,
    descripcion,
    estado,
    latitud,
    longitud,
    referencia_lugar,
    fecha_resolucion,
    resuelto_por_usuario_id
) VALUES
(1, 1, 'Fuga de agua en lavabo del edificio B', 'Hay un goteo constante bajo el segundo lavabo y se está formando charco en el pasillo.', 'no_completado', 25.75821400, -102.98412000, 'Edificio B, Planta Baja, Baños Hombres', NULL, NULL),
(4, 2, 'Proyector sin señal HDMI en Aula Magna', 'El proyector enciende pero no detecta la entrada HDMI de la computadora docente.', 'no_completado', 25.75864000, -102.98385000, 'Edificio Central, Aula Magna', NULL, NULL),
(2, 3, 'Bote de basura desbordado en explanada norte', 'Los contenedores de residuos cerca de las bancas están llenos desde ayer por la tarde.', 'completado', 25.75901200, -102.98451000, 'Explanada Norte, junto a cafetería', '2026-11-30 14:20:00', 9),
(5, 4, 'Luminaria apagada en andador de estacionamiento', 'Dos postes de luz no encienden al caer la tarde en el acceso peatonal trasero.', 'no_completado', 25.75789000, -102.98492000, 'Estacionamiento Trasero, Andador Sur', NULL, NULL);

-- 3. Imágenes de reporte y evidencia de resolución
INSERT INTO imagenes_incidente (
    incidente_id,
    ruta_relativa,
    nombre_original,
    formato,
    peso_bytes,
    tipo_evidencia
) VALUES
(1, '2026/11/inc_1_fuga_01.webp', 'fuga_lavabo.jpg', 'webp', 482310, 'reporte'),
(1, '2026/11/inc_1_charco_02.webp', 'charco_pasillo.jpg', 'webp', 519040, 'reporte'),
(2, '2026/11/inc_2_proyector_01.webp', 'sin_senal.png', 'webp', 310200, 'reporte'),
(3, '2026/11/inc_3_basura_antes.webp', 'contenedor_lleno.jpg', 'webp', 620150, 'reporte'),
(3, '2026/11/inc_3_basura_despues.webp', 'area_limpia.jpg', 'webp', 540800, 'resolucion');

-- 4. Votos de apoyo (1 voto por usuario e incidente)
INSERT INTO votos_incidente (usuario_id, incidente_id) VALUES
(2, 1),
(3, 1),
(4, 1),
(1, 2),
(5, 2),
(6, 2),
(1, 3),
(6, 4);

-- 5. Comentarios y notas oficiales de departamento
INSERT INTO comentarios (incidente_id, usuario_id, contenido, es_nota_oficial) VALUES
(1, 7, 'Reporte recibido. Se programó revisión de empaque y válvula para mañana a las 09:00 hrs.', 1),
(1, 2, 'Confirmo que el agua ya llega hasta el marco de la puerta.', 0),
(3, 9, 'Se vaciaron los contenedores y se sanitizó el área. Incidente resuelto.', 1);
