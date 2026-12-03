import httpx

base = "http://127.0.0.1:8002"
with httpx.Client(base_url=base, timeout=5) as c:
    assert c.get("/health").json() == {"status": "ok"}
    assert c.get("/info").json()["environment"] == "test"
    for n, status, expected in [
        (1, 200, True),
        (2, 200, False),
        (3, 200, True),
        (99, 404, None),
    ]:
        r = c.get(f"/prestamos/{n}/validar")
        assert r.status_code == status
        if status == 200:
            assert r.json()["disponible"] is expected

print("Integracion: 6 comprobaciones aprobadas")
