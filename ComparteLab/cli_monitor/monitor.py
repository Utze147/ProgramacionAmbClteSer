"""Segundo consumidor interoperable de ComparteLab v5 (CLI + Monitor WebSocket)."""

import argparse
import asyncio
import json
import sys
from uuid import uuid4
import httpx
import websockets


async def run_monitor(base_url: str, identificador: str, password: str) -> None:
    corr_id = f"cli-{uuid4()}"
    async with httpx.AsyncClient(base_url=base_url, timeout=10.0) as client:
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"identificador": identificador, "password": password},
            headers={"X-Correlation-ID": corr_id},
        )
        if login_res.status_code != 200:
            print(f"[ERROR] Autenticación fallida ({login_res.status_code}): {login_res.text}")
            sys.exit(1)

        auth_data = login_res.json()
        token = auth_data["access_token"]
        user = auth_data["usuario"]
        print(f"Conectado como {user['nombre']} ({user['rol']}) | Correlation-ID: {corr_id}")

        eq_res = await client.get(
            "/api/v1/equipos?limit=50",
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": str(uuid4())},
        )
        equipos = eq_res.json().get("items", [])
        print(f"Inventario actual: {len(equipos)} equipos registrados.")
        for eq in equipos:
            print(f"  - [{eq['numero_inventario']}] {eq['marca']} {eq['modelo']} -> {eq['estado']}")

    ws_base = base_url.replace("http://", "ws://").replace("https://", "wss://")
    ws_url = f"{ws_base}/ws/inventario?token={token}"
    print(f"\nEscuchando eventos en tiempo real en {ws_base}/ws/inventario (Ctrl+C para salir)...")

    async with websockets.connect(ws_url) as ws:
        while True:
            raw = await ws.recv()
            evento = json.loads(raw)
            print(f"[{evento.get('timestamp', 'ahora')}] {evento['tipo']}: {json.dumps(evento.get('datos', {}), ensure_ascii=False)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="ComparteLab CLI Monitor en Tiempo Real")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="URL base de la API")
    parser.add_argument("--usuario", required=True, help="Correo o matrícula")
    parser.add_argument("--password", required=True, help="Contraseña")
    args = parser.parse_args()

    try:
        asyncio.run(run_monitor(args.url.rstrip("/"), args.usuario, args.password))
    except KeyboardInterrupt:
        print("\nMonitor finalizado.")


if __name__ == "__main__":
    main()
