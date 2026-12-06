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


def token_de(username: str, password: str) -> str:
    resp = client.post("/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_c01_login_valido_y_hash_argon2():
    assert app_module.USERS_DB["ana"]["password_hash"].startswith("$argon2")
    assert token_de("ana", "AnaPass123!")


def test_c02_login_password_invalido_401():
    r = client.post("/login", json={"username": "ana", "password": "Incorrecta"})
    assert r.status_code == 401


def test_c03_sin_token_rechazado_401():
    r = client.get("/prestamos")
    assert r.status_code == 401


def test_c04_token_invalido_rechazado_401():
    r = client.get("/prestamos", headers={"Authorization": "Bearer invalido.token.xyz"})
    assert r.status_code == 401


def test_c05_bola_alumno_no_lee_prestamo_ajeno_403():
    t = token_de("ana", "AnaPass123!")
    r = client.get("/prestamos/102", headers={"Authorization": f"Bearer {t}"})
    assert r.status_code == 403


def test_c06_rbac_alumno_no_aprueba_403():
    t = token_de("ana", "AnaPass123!")
    r = client.post("/prestamos/103/aprobar", headers={"Authorization": f"Bearer {t}"})
    assert r.status_code == 403


def test_c07_rbac_supervisor_no_elimina_403():
    t = token_de("sup1", "SupPass123!")
    r = client.delete("/prestamos/101", headers={"Authorization": f"Bearer {t}"})
    assert r.status_code == 403


def test_c08_supervisor_aprueba_prestamo_103_200():
    t = token_de("sup1", "SupPass123!")
    r = client.post("/prestamos/103/aprobar", headers={"Authorization": f"Bearer {t}"})
    assert r.status_code == 200
    assert r.json()["estado"] == "aprobado"


def test_c09_admin_elimina_prestamo_200():
    t = token_de("admin1", "AdminPass123!")
    r = client.delete("/prestamos/101", headers={"Authorization": f"Bearer {t}"})
    assert r.status_code == 200