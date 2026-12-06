import json
from datetime import date, timedelta

from app.db.database import SessionLocal
from app.db.models import EventoOutbox
from app.realtime.outbox import procesar_evento_individual, registrar_evento_outbox


def _login(client, identificador: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/login",
        json={"identificador": identificador, "password": password},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


def test_flujo_completo_prestamo_y_devolucion_idempotente(client):
    token_est = _login(client, "20230101", "Estudiante2026!")
    token_lab = _login(client, "LAB001", "LabStaff2026!")

    # 1. Solicitar préstamo de equipo disponible (id=2)
    res_sol = client.post(
        "/api/v1/prestamos",
        headers={"Authorization": f"Bearer {token_est}"},
        json={
            "equipo_id": 2,
            "motivo": "Exposición de proyecto cliente-servidor",
            "fecha_esperada_devolucion": str(date.today() + timedelta(days=1)),
        },
    )
    assert res_sol.status_code == 201
    prestamo_id = res_sol.json()["id"]
    assert res_sol.json()["estado"] == "pendiente"

    # 2. Otro usuario intenta solicitar el mismo equipo -> 409
    res_conf = client.post(
        "/api/v1/prestamos",
        headers={"Authorization": f"Bearer {token_est}"},
        json={
            "equipo_id": 2,
            "motivo": "Intento duplicado",
            "fecha_esperada_devolucion": str(date.today() + timedelta(days=1)),
        },
    )
    assert res_conf.status_code == 409

    # 3. Laboratorista aprueba préstamo
    res_apr = client.post(
        f"/api/v1/prestamos/{prestamo_id}/aprobar",
        headers={"Authorization": f"Bearer {token_lab}"},
        json={"comentario": "Entregado con control remoto", "estado_fisico": "optimo"},
    )
    assert res_apr.status_code == 200
    assert res_apr.json()["estado"] == "aprobado"
    assert res_apr.json()["equipo"]["estado"] == "prestado"

    # 4. Laboratorista registra devolución
    res_dev = client.post(
        f"/api/v1/prestamos/{prestamo_id}/devolver",
        headers={"Authorization": f"Bearer {token_lab}"},
        json={"estado_fisico": "optimo", "comentario": "Devuelto completo y funcional"},
    )
    assert res_dev.status_code == 200
    assert res_dev.json()["estado"] == "devuelto"
    assert res_dev.json()["equipo"]["estado"] == "disponible"

    # 5. Segunda devolución debe rechazarse con 409
    res_dev_dup = client.post(
        f"/api/v1/prestamos/{prestamo_id}/devolver",
        headers={"Authorization": f"Bearer {token_lab}"},
        json={"estado_fisico": "optimo", "comentario": "Duplicado"},
    )
    assert res_dev_dup.status_code == 409
    assert res_dev_dup.json()["error"]["codigo"] == "PRESTAMO_YA_DEVUELTO"


def test_outbox_idempotencia_y_reintentos():
    db = SessionLocal()
    try:
        ev1 = registrar_evento_outbox(
            db, "prestamo.solicitado", {"prestamo_id": 99}, event_id="evt-uniq-1"
        )
        db.commit()
        # Registrar el mismo event_id no debe duplicar fila
        ev2 = registrar_evento_outbox(
            db, "prestamo.solicitado", {"prestamo_id": 99}, event_id="evt-uniq-1"
        )
        assert ev1.id == ev2.id

        # Simular falla controlada -> queda pendiente con 1 intento
        ev_fail = procesar_evento_individual(db, ev1, max_retries=2, simular_falla=True)
        assert ev_fail.estado == "pendiente"
        assert ev_fail.intentos == 1

        # Reintento exitoso -> procesado
        ev_ok = procesar_evento_individual(db, ev_fail, max_retries=2, simular_falla=False)
        assert ev_ok.estado == "procesado"
        assert ev_ok.intentos == 2

        # Reprocesar evento ya procesado -> idempotente (no incrementa intentos)
        ev_idem = procesar_evento_individual(db, ev_ok, max_retries=2, simular_falla=False)
        assert ev_idem.intentos == 2
        assert db.query(EventoOutbox).filter_by(event_id="evt-uniq-1").count() == 1
    finally:
        db.close()


def test_websocket_dos_clientes_tiempo_real(client):
    token_est = _login(client, "20230101", "Estudiante2026!")
    token_lab = _login(client, "LAB001", "LabStaff2026!")

    with client.websocket_connect(f"/ws/inventario?token={token_lab}") as ws_lab:
        hello = json.loads(ws_lab.receive_text())
        assert hello["tipo"] == "conexion.establecida"

        # Estudiante solicita equipo 3 por REST; Laboratorista recibe el evento en vivo por WS
        res = client.post(
            "/api/v1/prestamos",
            headers={"Authorization": f"Bearer {token_est}"},
            json={
                "equipo_id": 3,
                "motivo": "Medición de señales en laboratorio",
                "fecha_esperada_devolucion": str(date.today() + timedelta(days=2)),
            },
        )
        assert res.status_code == 201

        evento = json.loads(ws_lab.receive_text())
        assert evento["tipo"] == "prestamo.solicitado"
        assert evento["datos"]["equipo_id"] == 3
