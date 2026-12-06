from fastapi.testclient import TestClient
import pytest

import main as app_module
from main import PRESTAMOS_DB, app


@pytest.fixture(autouse=True)
def reset_state():
    PRESTAMOS_DB.clear()
    PRESTAMOS_DB.update(
        {
            101: {
                "id": 101,
                "equipo": "Multímetro Fluke",
                "owner": "ana",
                "estado": "activo",
                "aprobado_por": None,
            },
            102: {
                "id": 102,
                "equipo": "Osciloscopio Tektronix",
                "owner": "luis",
                "estado": "activo",
                "aprobado_por": None,
            },
            103: {
                "id": 103,
                "equipo": "Analizador Lógico",
                "owner": "ana",
                "estado": "pendiente",
                "aprobado_por": None,
            },
        }
    )
    app_module.NEXT_ID = 104
    yield


client = TestClient(app)


def auth_header(username: str, password: str) -> dict:
    r = client.post("/login", json={"username": username, "password": password})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# --- 9 PRUEBAS BASE ---

def test_01_login_valido_y_hash_argon2():
    assert app_module.USERS_DB["ana"]["password_hash"].startswith("$argon2")
    r = client.post("/login", json={"username": "ana", "password": "AnaPass123!"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_02_login_password_invalido():
    r = client.post("/login", json={"username": "ana", "password": "MalPassword"})
    assert r.status_code == 401


def test_03_sin_token_rechazado():
    r = client.get("/prestamos")
    assert r.status_code == 401


def test_04_token_invalido_rechazado():
    r = client.get("/prestamos", headers={"Authorization": "Bearer token.falso.123"})
    assert r.status_code == 401


def test_05_alumno_ve_solo_sus_prestamos():
    headers = auth_header("ana", "AnaPass123!")
    r = client.get("/prestamos", headers=headers)
    assert r.status_code == 200
    ids = [p["id"] for p in r.json()]
    assert 101 in ids and 103 in ids and 102 not in ids


def test_06_bola_alumno_no_puede_leer_prestamo_ajeno():
    headers = auth_header("ana", "AnaPass123!")
    r = client.get("/prestamos/102", headers=headers)
    assert r.status_code == 403


def test_07_rbac_alumno_no_puede_aprobar_prestamo():
    headers = auth_header("ana", "AnaPass123!")
    r = client.post("/prestamos/103/aprobar", headers=headers)
    assert r.status_code == 403


def test_08_rbac_supervisor_no_puede_eliminar_prestamo():
    headers = auth_header("sup1", "SupPass123!")
    r = client.delete("/prestamos/101", headers=headers)
    assert r.status_code == 403


def test_09_rbac_admin_puede_eliminar_prestamo():
    headers = auth_header("admin1", "AdminPass123!")
    r = client.delete("/prestamos/101", headers=headers)
    assert r.status_code == 200
    assert r.json()["estado"] == "eliminado"


# --- RETO: PRÉSTAMO 103 + ROL SUPERVISOR + 3 PRUEBAS ---

def test_reto_01_supervisor_consulta_prestamo_103():
    headers = auth_header("sup1", "SupPass123!")
    r = client.get("/prestamos/103", headers=headers)
    assert r.status_code == 200
    assert r.json()["id"] == 103
    assert r.json()["estado"] == "pendiente"


def test_reto_02_supervisor_aprueba_prestamo_103():
    headers = auth_header("sup1", "SupPass123!")
    r = client.post("/prestamos/103/aprobar", headers=headers)
    assert r.status_code == 200
    assert r.json()["estado"] == "aprobado"
    assert r.json()["aprobado_por"] == "sup1"


def test_reto_03_alumno_propietario_ve_prestamo_103_aprobado():
    sup_headers = auth_header("sup1", "SupPass123!")
    client.post("/prestamos/103/aprobar", headers=sup_headers)

    ana_headers = auth_header("ana", "AnaPass123!")
    r = client.get("/prestamos/103", headers=ana_headers)
    assert r.status_code == 200
    assert r.json()["estado"] == "aprobado"