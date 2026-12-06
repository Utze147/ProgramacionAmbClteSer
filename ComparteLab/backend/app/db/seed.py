from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.security import hash_password
from .models import Equipo, Laboratorio, ObservacionResguardo, Prestamo, Usuario


def seed_initial_data(db: Session) -> None:
    """Siembra laboratorios, usuarios iniciales y catálogo base de forma idempotente."""
    existing_labs = db.scalar(select(Laboratorio.id).limit(1))
    if existing_labs is not None:
        return

    labs = [
        Laboratorio(
            codigo="LAB-REDES",
            nombre="Laboratorio de Redes y Sistemas Distribuidos",
            ubicacion="Edificio B, Planta Baja",
            responsable="Ing. Sofía Ramírez",
        ),
        Laboratorio(
            codigo="LAB-ELECT",
            nombre="Laboratorio de Electrónica y Microcontroladores",
            ubicacion="Edificio C, Segundo Piso",
            responsable="M.C. Héctor Morales",
        ),
        Laboratorio(
            codigo="LAB-MOVIL",
            nombre="Laboratorio de Cómputo Móvil y Multimedia",
            ubicacion="Edificio A, Primer Piso",
            responsable="Ing. Valeria Gómez",
        ),
    ]
    db.add_all(labs)
    db.flush()

    usuarios = [
        Usuario(
            matricula="ADMIN001",
            nombre="Coordinación General de Laboratorios",
            correo="admin@compartelab.edu.mx",
            password_hash=hash_password("AdminLab2026!"),
            rol="admin",
            activo=True,
        ),
        Usuario(
            matricula="LAB001",
            nombre="Sofía Ramírez (Laboratorista)",
            correo="laboratorista@compartelab.edu.mx",
            password_hash=hash_password("LabStaff2026!"),
            rol="laboratorista",
            activo=True,
        ),
        Usuario(
            matricula="20230101",
            nombre="Carlos Mendoza",
            correo="carlos.mendoza@compartelab.edu.mx",
            password_hash=hash_password("Estudiante2026!"),
            rol="estudiante",
            activo=True,
        ),
        Usuario(
            matricula="20230102",
            nombre="Ana Sofía Torres",
            correo="ana.torres@compartelab.edu.mx",
            password_hash=hash_password("Estudiante2026!"),
            rol="estudiante",
            activo=True,
        ),
    ]
    db.add_all(usuarios)
    db.flush()

    equipos = [
        Equipo(
            laboratorio_id=labs[0].id,
            tipo="laptop",
            marca="Dell",
            modelo="Latitude 5540",
            numero_inventario="ITCH-LAP-001",
            estado="disponible",
            descripcion="Intel Core i7, 16 GB RAM, 512 GB SSD, Ubuntu/Windows dual",
        ),
        Equipo(
            laboratorio_id=labs[0].id,
            tipo="proyector",
            marca="Epson",
            modelo="PowerLite E20",
            numero_inventario="ITCH-PRY-002",
            estado="disponible",
            descripcion="3400 lúmenes, HDMI/VGA con control remoto y cableado",
        ),
        Equipo(
            laboratorio_id=labs[1].id,
            tipo="osciloscopio",
            marca="Rigol",
            modelo="DS1054Z",
            numero_inventario="ITCH-OSC-003",
            estado="disponible",
            descripcion="4 canales, 50 MHz, 1 GSa/s con 4 puntas de prueba",
        ),
        Equipo(
            laboratorio_id=labs[1].id,
            tipo="kit_iot",
            marca="Espressif",
            modelo="ESP32-S3 DevKit Pro",
            numero_inventario="ITCH-IOT-004",
            estado="disponible",
            descripcion="Kit con sensores DHT22, ultrasónico, protoboard y jumpers",
        ),
        Equipo(
            laboratorio_id=labs[2].id,
            tipo="laptop",
            marca="Lenovo",
            modelo="ThinkPad T14 Gen 4",
            numero_inventario="ITCH-LAP-005",
            estado="prestado",
            descripcion="Ryzen 7 Pro, 32 GB RAM, 1 TB NVMe",
        ),
        Equipo(
            laboratorio_id=labs[2].id,
            tipo="camara",
            marca="Logitech",
            modelo="Brio 4K Stream",
            numero_inventario="ITCH-CAM-006",
            estado="mantenimiento",
            descripcion="En calibración de firmware y tripié",
        ),
    ]
    db.add_all(equipos)
    db.flush()

    prestamo_inicial = Prestamo(
        usuario_id=usuarios[2].id,
        equipo_id=equipos[4].id,
        aprobado_por_id=usuarios[1].id,
        motivo="Práctica de despliegue de contenedores y pruebas de latencia",
        estado="aprobado",
        fecha_esperada_devolucion=date.today() + timedelta(days=3),
    )
    db.add(prestamo_inicial)
    db.flush()

    observacion_inicial = ObservacionResguardo(
        prestamo_id=prestamo_inicial.id,
        autor_id=usuarios[1].id,
        tipo="entrega",
        estado_fisico="optimo",
        comentario="Equipo entregado con cargador original de 65W y funda protectora.",
    )
    db.add(observacion_inicial)
    db.commit()
