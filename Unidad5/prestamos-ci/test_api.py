import os
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
import pytest

os.environ.update(
    APP_ENV="test",
    REQUEST_TIMEOUT="1",
    INVENTORY_URL="http://inventory:8000",
)

import inventory
import loans

inv = TestClient(inventory.app)
api = TestClient(loans.app)


@pytest.mark.parametrize(
    "n, status, available",
    [(1, 200, True), (2, 200, False), (3, 200, True), (99, 404, None)],
)
def test_inventory(n, status, available):
    r = inv.get(f"/equipos/{n}")
    assert r.status_code == status
    if status == 200:
        assert r.json()["disponible"] is available


class Stub:
    def __init__(self, timeout):
        assert timeout == 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def get(self, url):
        assert url.startswith("http://inventory:8000/")
        n = int(url.split("/")[-1])
        r = inv.get(f"/equipos/{n}")
        return httpx.Response(r.status_code, json=r.json())


@pytest.mark.parametrize(
    "n, status, available",
    [(1, 200, True), (2, 200, False), (3, 200, True), (99, 404, None)],
)
def test_loans(n, status, available):
    with patch.object(loans.httpx, "AsyncClient", Stub):
        r = api.get(f"/prestamos/{n}/validar")
    assert r.status_code == status
    if status == 200:
        assert r.json()["disponible"] is available
