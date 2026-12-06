import argparse
import csv
import json
import math
import time
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

p = argparse.ArgumentParser()
p.add_argument("--fase", required=True)
p.add_argument("--base", default="http://127.0.0.1:8002")
p.add_argument("--n", type=int, default=20, choices=range(1, 101))
a = p.parse_args()

rows = []
start = time.monotonic()
for i in range(a.n):
    stamp = datetime.now(timezone.utc).isoformat()
    t = time.monotonic()
    status, data = 0, None
    try:
        with urlopen(a.base.rstrip("/") + "/prestamos/1/validar", timeout=3) as r:
            status, data = r.status, json.load(r)
    except HTTPError as e:
        status = e.code
        e.close()
    except (URLError, TimeoutError, ValueError):
        pass
    ms = round((time.monotonic() - t) * 1000, 2)
    ok = status == 200 and data == {"equipo_id": 1, "disponible": True}
    rows.append([stamp, i + 1, status, ms, int(ok)])
    if i < a.n - 1:
        time.sleep(0.2)

elapsed = time.monotonic() - start
with open(a.fase + ".csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["utc", "n", "http", "ms", "ok"])
    w.writerows(rows)

lat = sorted(r[3] for r in rows)
success = sum(r[4] for r in rows)
summary = dict(
    fase=a.fase,
    n=a.n,
    correctas=success,
    exito_pct=round(100 * success / a.n, 2),
    fallo_pct=round(100 * (a.n - success) / a.n, 2),
    promedio_ms=round(sum(lat) / a.n, 2),
    p95_ms=lat[math.ceil(0.95 * a.n) - 1],
    solicitudes_s=round(a.n / elapsed, 2),
)
print(json.dumps(summary, ensure_ascii=False, indent=2))
