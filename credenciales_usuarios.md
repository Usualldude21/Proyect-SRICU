# Credenciales de Usuarios — SRICU

Este documento contiene las **nuevas contraseñas sin encriptar** correspondientes a los usuarios registrados en la base de datos `campus_incidentes` (tabla `usuarios`).

En MySQL y en `scripts/seed_test_data.sql`, todas estas contraseñas están almacenadas encriptadas con **bcrypt** (`$2b$12$...`).

## Alumnos

| ID | Matrícula | Nombre completo | Correo | Contraseña |
|---:|---|---|---|---|
| 1 | `22040115` | Sofía Alejandra Mendoza Ruiz | `sofia.mendoza@universidad.edu.mx` | `Sricu_nJqKuh00` |
| 2 | `22040289` | Diego Armando Castillo Torres | `diego.castillo@universidad.edu.mx` | `Sricu_6mBDofMV` |
| 3 | `23040512` | Valeria Montserrat Navarro Vega | `valeria.navarro@universidad.edu.mx` | `Sricu_waAHNNDt` |

## Profesores

| ID | Nómina | Nombre completo | Correo | Contraseña |
|---:|---|---|---|---|
| 4 | `NOM-1042` | Dr. Carlos Alberto Ramírez Soto | `carlos.ramirez@universidad.edu.mx` | `Sricu_TfzL5hKj` |
| 5 | `NOM-1087` | Mtra. Laura Elena Domínguez Cruz | `laura.dominguez@universidad.edu.mx` | `Sricu_FzN4e3Nc` |
| 6 | `NOM-1124` | Ing. Fernando Javier Morales Ortiz | `fernando.morales@universidad.edu.mx` | `Sricu_uexwF2pZ` |

## Personal de Departamentos

| ID | Nómina | Nombre completo | Correo | Departamento (`departamento_id`) | Contraseña |
|---:|---|---|---|---|---|
| 7 | `DEP-001` | Lic. Mariana Isabel Herrera Díaz | `mantenimiento@universidad.edu.mx` | `1` — Mantenimiento General | `Sricu_BOcRtQTs` |
| 8 | `DEP-002` | Ing. Ana Patricia Reyes Luna | `soporte.ti@universidad.edu.mx` | `2` — Soporte Técnico y Redes | `Sricu_K0HretS0` |
| 9 | `DEP-003` | Sr. Roberto Carlos Mendoza Peña | `conserjeria@universidad.edu.mx` | `3` — Conserjería y Limpieza | `Sricu_TPTNg77A` |
| 10 | `DEP-004` | Cmdte. Héctor Eduardo Silva Ríos | `seguridad@universidad.edu.mx` | `4` — Seguridad Universitaria | `Sricu_rLRjHLqT` |
