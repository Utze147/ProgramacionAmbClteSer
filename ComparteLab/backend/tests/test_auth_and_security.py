from datetime import date, timedelta


def _login(client, identificador: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/login",
        json={"identificador": identificador, "password": password},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


def test_registro_y_login_estudiante(client):
    res_reg = client.post(
        "/api/v1/auth/register",
        json={
            "matricula": "20269999",
            "nombre": "Lucía Méndez",
            "correo": "lucia.mendez@compartelab.edu.mx",
            "password": "MiPasswordSeguro123",
        },
    )
    assert res_reg.status_code == 201
    data = res_reg.json()
    assert data["usuario"]["rol"] == "estudiante"
    assert data["access_token"]

    res_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert res_me.status_code == 200
    assert res_me.json()["matricula"] == "20269999"


def test_rbac_estudiante_no_puede_crear_equipo(client):
    token_est = _login(client, "20230101", "Estudiante2026!")
    res = client.post(
        "/api/v1/equipos",
        headers={"Authorization": f"Bearer {token_est}"},
        json={
            "laboratorio_id": 1,
            "tipo": "laptop",
            "marca": "HP",
            "modelo": "EliteBook",
            "numero_inventario": "ITCH-TEST-99",
        },
    )
    assert res.status_code == 403
    assert res.json()["error"]["codigo"] == "PERMISO_DENEGADO"


def test_autorizacion_por_objeto_en_prestamos(client):
    token_est1 = _login(client, "20230101", "Estudiante2026!")
    token_est2 = _login(client, "20230102", "Estudiante2026!")

    # Estudiante 1 solicita equipo 1
    res_sol = client.post(
        "/api/v1/prestamos",
        headers={"Authorization": f"Bearer {token_est1}"},
        json={
            "equipo_id": 1,
            "motivo": "Práctica de redes distribuidas",
            "fecha_esperada_devolucion": str(date.today() + timedelta(days=2)),
        },
    )
    assert res_sol.status_code == 201
    prestamo_id = res_sol.json()["id"]

    # Estudiante 2 intenta consultar o cancelar el préstamo de Estudiante 1 -> 403
    res_get = client.get(
        f"/api/v1/prestamos/{prestamo_id}",
        headers={"Authorization": f"Bearer {token_est2}"},
    )
    assert res_get.status_code == 403

    res_cancel = client.post(
        f"/api/v1/prestamos/{prestamo_id}/cancelar",
        headers={"Authorization": f"Bearer {token_est2}"},
    )
    assert res_cancel.status_code == 403


def test_correlation_id_y_health_observabilidad(client):
    cid = "trace-compartelab-12345"
    res = client.get("/health", headers={"X-Correlation-ID": cid})
    assert res.status_code == 200
    assert res.headers["X-Correlation-ID"] == cid
    assert res.json()["status"] == "ok"

    res_metrics = client.get("/metrics")
    assert res_metrics.status_code == 200
    assert res_metrics.json()["http_requests_total"] >= 1
