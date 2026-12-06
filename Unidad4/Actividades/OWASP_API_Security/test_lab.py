from fastapi.testclient import TestClient
import pytest

from laboratorio import crear_api

ANA = {"X-Token": "demo-ana"}
ADMIN = {"X-Token": "demo-admin"}


@pytest.mark.parametrize("corregida", [False, True])
def test_casos(corregida):
    c = TestClient(crear_api(corregida))
    casos = [
        ("API1", "/prestamos/102", ANA, 200, 403),
        ("API3", "/prestamos/101", ANA, 200, 200),
        ("API4", "/catalogo?limite=21", {}, 200, 422),
        ("API5", "/admin/prestamos", ANA, 200, 403),
        ("API8", "/estado", {}, 200, 200),
    ]
    for caso, ruta, headers, antes, despues in casos:
        r = c.get(ruta, headers=headers)
        print(corregida, caso, r.status_code, r.json())
        assert r.status_code == (despues if corregida else antes)
        if caso == "API3":
            assert ("nota_interna" in r.json()) == (not corregida)
        if caso == "API8":
            assert ("debug" in r.json()) == (not corregida)
            assert ("ruta_interna" in r.json()) == (not corregida)

    # Pruebas positivas y de identidad por modo
    assert c.get("/prestamos/101", headers=ANA).status_code == 200
    assert c.get("/admin/prestamos", headers=ADMIN).status_code == 200
    assert c.get("/catalogo?limite=2").status_code == 200
    assert c.get("/prestamos/101").status_code == 401


def test_frontera_limite_20_y_0():
    c_vuln = TestClient(crear_api(False))
    c_corr = TestClient(crear_api(True))

    # limite = 20: válido en modo corregido (200)
    r_20_corr = c_corr.get("/catalogo?limite=20")
    assert r_20_corr.status_code == 200
    assert r_20_corr.json() == ["Laptop", "Proyector"]

    r_20_vuln = c_vuln.get("/catalogo?limite=20")
    assert r_20_vuln.status_code == 200

    # limite = 0: fuera del rango permitido [1..20] -> 422 en corregida
    r_0_corr = c_corr.get("/catalogo?limite=0")
    assert r_0_corr.status_code == 422

    r_0_vuln = c_vuln.get("/catalogo?limite=0")
    assert r_0_vuln.status_code == 200
    assert r_0_vuln.json() == []