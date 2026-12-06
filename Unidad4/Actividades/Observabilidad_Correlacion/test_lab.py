import uuid

from fastapi.testclient import TestClient
import pytest

from loans import PRESTAMOS_REGISTRADOS, app, set_storage_available
from telemetry import reset_metrics

client = TestClient(app)


@pytest.fixture(autouse=True)
def limpiar_entorno(monkeypatch):
    monkeypatch.delenv("SIMULAR_FALLA", raising=False)
    monkeypatch.delenv("SIMULAR_STORAGE_DOWN", raising=False)
    set_storage_available(True)
    PRESTAMOS_REGISTRADOS.clear()
    reset_metrics()
    yield


def test_correlacion_uuid_en_peticion_exitosa(capsys):
    corr_id = str(uuid.uuid4())
    r = client.post(
        "/prestamos",
        json={"equipo_id": "EQ-1", "solicitante": "ana"},
        headers={"X-Correlation-ID": corr_id},
    )
    assert r.status_code == 201
    assert r.headers.get("X-Correlation-ID") == corr_id
    assert r.json()["correlation_id"] == corr_id

    salida = capsys.readouterr().out
    assert corr_id in salida

    m = client.get("/metrics").json()
    assert m["requests_total"] >= 1
    assert m["errors_total"] == 0


def test_simular_falla_1_rastrea_uuid_y_incrementa_inventory_connection_error(
    monkeypatch, capsys
):
    monkeypatch.setenv("SIMULAR_FALLA", "1")
    corr_id = str(uuid.uuid4())

    # Métricas antes
    antes = client.get("/metrics").json()
    assert antes["errors_by_type"]["inventory_connection_error"] == 0

    r = client.post(
        "/prestamos",
        json={"equipo_id": "EQ-1", "solicitante": "ana"},
        headers={"X-Correlation-ID": corr_id},
    )
    assert r.status_code == 503
    assert r.headers.get("X-Correlation-ID") == corr_id
    assert r.json()["detail"]["error"] == "inventory_connection_error"
    assert r.json()["detail"]["correlation_id"] == corr_id

    salida = capsys.readouterr().out
    assert corr_id in salida
    assert "inventory_connection_error" in salida

    # Métricas después
    despues = client.get("/metrics").json()
    assert despues["errors_by_type"]["inventory_connection_error"] == 1
    assert despues["errors_by_type"]["storage_unavailable"] == 0


def test_distincion_inventory_connection_error_vs_storage_unavailable(monkeypatch):
    # Caso A: falla en inventario
    monkeypatch.setenv("SIMULAR_FALLA", "1")
    id_inv = str(uuid.uuid4())
    r1 = client.post(
        "/prestamos",
        json={"equipo_id": "EQ-1", "solicitante": "ana"},
        headers={"X-Correlation-ID": id_inv},
    )
    assert r1.json()["detail"]["error"] == "inventory_connection_error"

    # Caso B: inventario ok, falla almacenamiento
    monkeypatch.setenv("SIMULAR_FALLA", "0")
    set_storage_available(False)
    id_store = str(uuid.uuid4())
    r2 = client.post(
        "/prestamos",
        json={"equipo_id": "EQ-2", "solicitante": "luis"},
        headers={"X-Correlation-ID": id_store},
    )
    assert r2.json()["detail"]["error"] == "storage_unavailable"

    m = client.get("/metrics").json()
    assert m["errors_by_type"]["inventory_connection_error"] == 1
    assert m["errors_by_type"]["storage_unavailable"] == 1