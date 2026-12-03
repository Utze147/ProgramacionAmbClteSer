import argparse
import json
import sys
import time
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

p = argparse.ArgumentParser()
p.add_argument("--base", default="http://127.0.0.1:8002")
p.add_argument("--mode", choices=["normal", "degraded"], default="normal")
a = p.parse_args()

cases = [
    ("/health", 200, {"status": "ok"}),
    ("/info", 200, {"environment": "test", "timeout": 1}),
]
if a.mode == "normal":
    cases += [
        ("/prestamos/1/validar", 200, {"equipo_id": 1, "disponible": True}),
        ("/prestamos/2/validar", 200, {"equipo_id": 2, "disponible": False}),
        ("/prestamos/99/validar", 404, {"detail": "Equipo inexistente"}),
    ]
else:
    cases += [
        ("/prestamos/1/validar", 503, {"detail": "Inventario no disponible"}),
    ]

passed = 0
for path, expected, body in cases:
    start = time.monotonic()
    try:
        try:
            with urlopen(a.base.rstrip("/") + path, timeout=5) as r:
                status, data = r.status, json.load(r)
        except HTTPError as e:
            status, data = e.code, json.load(e)
        ok = status == expected and data == body
        result = f"HTTP {status} (esperado {expected})"
    except (URLError, TimeoutError, ValueError) as e:
        ok, result = False, type(e).__name__
    passed += int(ok)
    print(f'{"OK" if ok else "FAIL"} {path} {result} {time.monotonic()-start:.3f}s')

print(f"{a.mode}: {passed}/{len(cases)} aprobadas")
sys.exit(0 if passed == len(cases) else 1)
