"""Siembra datos de prueba en la base configurada (SQLite local o MySQL).

Uso: python scripts/seed_local_test.py  (requiere DATABASE_URL apuntando a la base)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import hashear_password
from app.db.database import Base, SessionLocal, engine
from app.db.models import Comentario, Departamento, Incidente, Usuario, VotoIncidente

Base.metadata.create_all(bind=engine)

db = SessionLocal()

if db.query(Departamento).count() == 0:
    departamentos = [
        Departamento(nombre="Mantenimiento General", descripcion="Plomería, electricidad, mobiliario"),
        Departamento(nombre="Soporte Técnico y Redes", descripcion="Proyectores, computadoras, Wi-Fi"),
        Departamento(nombre="Conserjería y Limpieza", descripcion="Aseo de aulas y áreas verdes"),
        Departamento(nombre="Seguridad Universitaria", descripcion="Accesos e iluminación"),
    ]
    db.add_all(departamentos)
    db.commit()

if db.query(Usuario).count() == 0:
    hash_prueba = hashear_password("password123")
    usuarios = [
        Usuario(matricula_o_nomina="22040115", nombre_completo="Sofía Mendoza", correo="sofia@universidad.edu.mx", password_hash=hash_prueba, rol="alumno"),
        Usuario(matricula_o_nomina="NOM-1042", nombre_completo="Dr. Carlos Ramírez", correo="carlos@universidad.edu.mx", password_hash=hash_prueba, rol="profesor"),
        Usuario(matricula_o_nomina="DEP-001", nombre_completo="Lic. Mariana Herrera", correo="mantenimiento@universidad.edu.mx", password_hash=hash_prueba, rol="departamento", departamento_id=1),
    ]
    db.add_all(usuarios)
    db.commit()

if db.query(Incidente).count() == 0:
    incidentes = [
        Incidente(usuario_id=1, departamento_id=1, titulo="Fuga de agua en edificio B", descripcion="Goteo constante bajo el segundo lavabo, se forma charco.", latitud=25.76240, longitud=-103.01480, referencia_lugar="Edificio B, Baños"),
        Incidente(usuario_id=2, departamento_id=2, titulo="Proyector sin HDMI en Aula Magna", descripcion="El proyector enciende pero no detecta la entrada HDMI.", latitud=25.76310, longitud=-103.01320, referencia_lugar="Edificio Central, Aula Magna"),
        Incidente(usuario_id=1, departamento_id=3, titulo="Basura desbordada en explanada", descripcion="Contenedores llenos desde ayer.", estado="completado", latitud=25.76350, longitud=-103.01180, resuelto_por_usuario_id=3),
    ]
    db.add_all(incidentes)
    db.commit()
    db.add_all([VotoIncidente(usuario_id=1, incidente_id=2), VotoIncidente(usuario_id=2, incidente_id=1)])
    db.add(Comentario(incidente_id=1, usuario_id=3, contenido="Reporte recibido, revisión programada.", es_nota_oficial=True))
    db.commit()

print("Seed OK:", db.query(Incidente).count(), "incidentes,", db.query(Usuario).count(), "usuarios")
db.close()
