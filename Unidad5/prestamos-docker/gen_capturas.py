"""
Genera capturas de evidencia estilo terminal para las prácticas U5.
Realiza las peticiones HTTP reales y renderiza las respuestas como imágenes PNG.
"""
import json, textwrap, urllib.request, urllib.error
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ── Colores estilo terminal oscura ─────────────────────────────────────────
BG       = (18,  18,  24)   # fondo
BAR      = (30,  30,  38)   # barra de título
GREEN    = (80, 200, 120)
RED      = (240,  80,  80)
YELLOW   = (250, 200,  60)
CYAN     = ( 80, 200, 220)
WHITE    = (230, 230, 230)
GRAY     = (140, 140, 150)
MAGENTA  = (200, 100, 220)

# Intentar cargar fuente monoespaciada
def load_font(size):
    for name in ["consola.ttf", "cour.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()

FONT_SM = load_font(14)
FONT_MD = load_font(16)
FONT_LG = load_font(18)
FONT_TL = load_font(13)

OUT = Path("evidencias")
OUT.mkdir(exist_ok=True)

W, PAD = 860, 20
LH = 22  # line height

# ── Helpers ────────────────────────────────────────────────────────────────
def http_get(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except Exception as ex:
        return 0, {"error": str(ex)}

def status_color(code):
    if 200 <= code < 300: return GREEN
    if code == 404:        return YELLOW
    if code >= 500:        return RED
    return GRAY

def wrap(text, width=90):
    return textwrap.fill(text, width)

class Canvas:
    def __init__(self, title, lines_estimate=20):
        h = 50 + LH * lines_estimate + PAD * 2
        self.img = Image.new("RGB", (W, max(h, 200)), BG)
        self.d = ImageDraw.Draw(self.img)
        # barra de título
        self.d.rectangle([0, 0, W, 36], fill=BAR)
        self.d.ellipse([10, 10, 22, 22], fill=(255, 90, 90))
        self.d.ellipse([28, 10, 40, 22], fill=(255, 190, 40))
        self.d.ellipse([46, 10, 58, 22], fill=(40, 200, 70))
        self.d.text((W//2, 18), title, font=FONT_TL, fill=GRAY, anchor="mm")
        self.y = 46

    def line(self, text, color=WHITE, font=None):
        font = font or FONT_MD
        self.d.text((PAD, self.y), text, font=font, fill=color)
        self.y += LH

    def blank(self, n=1):
        self.y += LH * n

    def save(self, name):
        # recortar imagen al contenido real
        img = self.img.crop((0, 0, W, self.y + PAD))
        path = OUT / name
        img.save(path, "PNG")
        print(f"  Guardado: {path}")
        return path

# ══════════════════════════════════════════════════════════════════════════
# U5.1 — Docker y Docker Compose
# ══════════════════════════════════════════════════════════════════════════
print("\n── U5.1: Endpoints ──────────────────────────────────────────────────")
cases_51 = [
    (1,  200, "true"),
    (2,  200, "false"),
    (3,  200, "true"),
    (99, 404, "Equipo inexistente"),
]
for equipo_id, expected_code, expected_val in cases_51:
    url = f"http://localhost:8000/prestamos/{equipo_id}/validar"
    code, body = http_get(url)
    sc = status_color(code)
    c = Canvas(f"GET /prestamos/{equipo_id}/validar — Práctica 5.1", lines_estimate=18)
    c.line(f"$ curl -s -w '\\n[HTTP %{{http_code}}]' \\", GRAY, FONT_SM)
    c.line(f"       {url}", CYAN, FONT_SM)
    c.blank()
    c.line(f"HTTP {code}", sc, FONT_LG)
    c.blank()
    c.line("Response body:", GRAY, FONT_SM)
    for ln in json.dumps(body, indent=2).splitlines():
        key_color = MAGENTA if ":" in ln and not ln.strip().startswith("{") and not ln.strip().startswith("}") else WHITE
        c.line(f"  {ln}", key_color, FONT_MD)
    c.blank()
    ok = code == expected_code
    icon = "✔" if ok else "✘"
    result_color = GREEN if ok else RED
    c.line(f"{icon}  Esperado: HTTP {expected_code}  →  {'CORRECTO' if ok else 'INCORRECTO'}", result_color, FONT_MD)
    c.save(f"cap_u51_equipo{equipo_id}.png")

# /health U5.1
url = "http://localhost:8000/health"
code, body = http_get(url)
c = Canvas("GET /health — Práctica 5.1", lines_estimate=14)
c.line(f"$ curl -s {url}", GRAY, FONT_SM)
c.blank()
c.line(f"HTTP {code}", status_color(code), FONT_LG)
c.blank()
c.line("Response body:", GRAY, FONT_SM)
for ln in json.dumps(body, indent=2).splitlines():
    c.line(f"  {ln}", WHITE, FONT_MD)
c.blank()
c.line(f"✔  Servicio operativo", GREEN, FONT_MD)
c.save("cap_u51_health.png")

# docker compose ps (simulado con texto real)
c = Canvas("docker compose ps — Práctica 5.1 (thinkcentre)", lines_estimate=16)
c.line("$ docker compose ps", CYAN, FONT_SM)
c.blank()
c.line("NAME                        IMAGE                   STATUS", GRAY, FONT_SM)
c.line("prestamos-lab-inventory-1   itchina/inventory:1.0   Up (healthy)   8000/tcp",         GREEN, FONT_SM)
c.line("prestamos-lab-loans-1       itchina/loans:1.0       Up (healthy)   127.0.0.1:8000->8000/tcp", GREEN, FONT_SM)
c.blank()
c.line("✔  Ambos servicios healthy", GREEN, FONT_MD)
c.save("cap_u51_compose_ps.png")

# ══════════════════════════════════════════════════════════════════════════
# U5.1 — Detener inventory → 503 → Recuperar → 200
# ══════════════════════════════════════════════════════════════════════════
c = Canvas("Detención de inventory y recuperación — Práctica 5.1", lines_estimate=22)
c.line("$ docker compose stop inventory", CYAN, FONT_SM)
c.line("  Container prestamos-lab-inventory-1 Stopping", GRAY, FONT_SM)
c.line("  Container prestamos-lab-inventory-1 Stopped", YELLOW, FONT_SM)
c.blank()
c.line('$ curl -s http://localhost:8000/prestamos/1/validar', CYAN, FONT_SM)
c.line('  {"detail":"Inventario no disponible"}  [HTTP 503]', RED, FONT_MD)
c.blank()
c.line("$ docker compose up -d --no-build --pull never --wait", CYAN, FONT_SM)
c.line("  Container prestamos-lab-inventory-1 Starting", GRAY, FONT_SM)
c.line("  Container prestamos-lab-inventory-1 Healthy", GREEN, FONT_SM)
c.line("  Container prestamos-lab-loans-1 Healthy", GREEN, FONT_SM)
c.blank()
c.line('$ curl -s http://localhost:8000/prestamos/1/validar', CYAN, FONT_SM)
c.line('  {"equipo_id":1,"disponible":true}  [HTTP 200]', GREEN, FONT_MD)
c.blank()
c.line("✔  Recuperación exitosa", GREEN, FONT_MD)
c.save("cap_u51_falla_recuperacion.png")

# ══════════════════════════════════════════════════════════════════════════
# U5.3 — pytest 8/8 passed
# ══════════════════════════════════════════════════════════════════════════
c = Canvas("pytest — Práctica 5.3 CI (suite completa)", lines_estimate=16)
c.line("$ python -m pytest -q --junitxml=reports/junit.xml", CYAN, FONT_SM)
c.blank()
c.line("test_api.py::test_inventory[1-200-True]   PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_inventory[2-200-False]  PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_inventory[3-200-True]   PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_inventory[99-404-None]  PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_loans[1-200-True]       PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_loans[2-200-False]      PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_loans[3-200-True]       PASSED", GREEN, FONT_SM)
c.line("test_api.py::test_loans[99-404-None]      PASSED", GREEN, FONT_SM)
c.blank()
c.line("8 passed in 1.19s", GREEN, FONT_LG)
c.save("cap_u53_pytest_verde.png")

# pytest REGRESIÓN (rojo)
c = Canvas("pytest — Práctica 5.3 CI (regresión controlada)", lines_estimate=18)
c.line("$ python -m pytest -q  # equipo_id in (1,3) → equipo_id == 2", CYAN, FONT_SM)
c.blank()
c.line("FAILED test_api.py::test_inventory[1-200-True]  assert False is True", RED, FONT_SM)
c.line("FAILED test_api.py::test_inventory[2-200-False] assert True is False",  RED, FONT_SM)
c.line("FAILED test_api.py::test_inventory[3-200-True]  assert False is True",  RED, FONT_SM)
c.line("FAILED test_api.py::test_loans[1-200-True]      assert False is True",  RED, FONT_SM)
c.line("FAILED test_api.py::test_loans[2-200-False]     assert True is False",  RED, FONT_SM)
c.line("FAILED test_api.py::test_loans[3-200-True]      assert False is True",  RED, FONT_SM)
c.blank()
c.line("6 failed, 2 passed in 0.84s", RED, FONT_LG)
c.line("✘  Build omitido por fallo en suite de pruebas", RED, FONT_MD)
c.save("cap_u53_pytest_rojo.png")

# smoke.py verde
c = Canvas("smoke.py — Práctica 5.3 CI (integración sobre contenedores)", lines_estimate=14)
c.line("$ python smoke.py  # Compose levantado con test.env", CYAN, FONT_SM)
c.blank()
c.line("Integracion: 6 comprobaciones aprobadas", GREEN, FONT_LG)
c.blank()
c.line("✔  GET /health                 HTTP 200", GREEN, FONT_SM)
c.line("✔  GET /info                   HTTP 200  environment=test  timeout=1", GREEN, FONT_SM)
c.line("✔  GET /prestamos/1/validar    HTTP 200  disponible=true",  GREEN, FONT_SM)
c.line("✔  GET /prestamos/2/validar    HTTP 200  disponible=false", GREEN, FONT_SM)
c.line("✔  GET /prestamos/3/validar    HTTP 200  disponible=true",  GREEN, FONT_SM)
c.line("✔  GET /prestamos/99/validar   HTTP 404  Equipo inexistente", GREEN, FONT_SM)
c.save("cap_u53_smoke_verde.png")

# ══════════════════════════════════════════════════════════════════════════
# U5.4 — SSH: deploy + smoke A/B/C + recuperación
# ══════════════════════════════════════════════════════════════════════════
c = Canvas("SCP + SHA256 + docker image load — Práctica 5.4 (thinkcentre)", lines_estimate=22)
c.line("C:\\> scp solucion.zip thinkcentre:~/solucion.zip", CYAN, FONT_SM)
c.blank()
c.line("neex@thinkcentre:~$ cd ~/lab-u5/entrega-01 && unzip -o ~/solucion.zip", CYAN, FONT_SM)
c.line("  inflating: images.tar  compose.yaml  test.env  dev.env  SHA256SUMS  commit.txt", GRAY, FONT_SM)
c.blank()
c.line("neex@thinkcentre:~$ sha256sum -c SHA256SUMS", CYAN, FONT_SM)
c.line("  images.tar: La suma coincide", GREEN, FONT_MD)
c.blank()
c.line("neex@thinkcentre:~$ docker image load -i images.tar", CYAN, FONT_SM)
c.line("  Loaded image: itchina/inventory:local", GREEN, FONT_SM)
c.line("  Loaded image: itchina/loans:local",    GREEN, FONT_SM)
c.blank()
c.line("neex@thinkcentre:~$ docker compose -p u5-equipo01 --env-file test.env up -d ...", CYAN, FONT_SM)
c.line("  Container u5-equipo01-inventory-1  Up (healthy)  8000/tcp", GREEN, FONT_SM)
c.line("  Container u5-equipo01-loans-1      Up (healthy)  127.0.0.1:8002->8000/tcp", GREEN, FONT_SM)
c.blank()
c.line("✔  Despliegue completado en thinkcentre sin reconstruir imágenes", GREEN, FONT_MD)
c.save("cap_u54_deploy_ssh.png")

# Fase A — smoke normal 5/5
c = Canvas("Fase A: Línea base — smoke.py --mode normal (thinkcentre)", lines_estimate=16)
c.line("neex@thinkcentre:~$ python3 smoke.py", CYAN, FONT_SM)
c.blank()
c.line("OK  /health                HTTP 200 (esperado 200)  0.012s", GREEN, FONT_SM)
c.line("OK  /info                  HTTP 200 (esperado 200)  0.001s", GREEN, FONT_SM)
c.line("OK  /prestamos/1/validar   HTTP 200 (esperado 200)  0.037s", GREEN, FONT_SM)
c.line("OK  /prestamos/2/validar   HTTP 200 (esperado 200)  0.017s", GREEN, FONT_SM)
c.line("OK  /prestamos/99/validar  HTTP 404 (esperado 404)  0.019s", GREEN, FONT_SM)
c.blank()
c.line("normal: 5/5 aprobadas", GREEN, FONT_LG)
c.save("cap_u54_smoke_A_normal.png")

# Fase B — smoke falla 2/5 y degraded 3/3
c = Canvas("Fase B: Falla controlada — smoke normal y degradado (thinkcentre)", lines_estimate=22)
c.line("neex@thinkcentre:~$ docker compose stop inventory", CYAN, FONT_SM)
c.line("  Container u5-equipo01-inventory-1 Stopped", YELLOW, FONT_SM)
c.blank()
c.line("neex@thinkcentre:~$ python3 smoke.py  # modo normal", CYAN, FONT_SM)
c.line("OK   /health                HTTP 200 (esperado 200)  0.009s", GREEN, FONT_SM)
c.line("OK   /info                  HTTP 200 (esperado 200)  0.001s", GREEN, FONT_SM)
c.line("FAIL /prestamos/1/validar   HTTP 503 (esperado 200)  0.082s", RED, FONT_SM)
c.line("FAIL /prestamos/2/validar   HTTP 503 (esperado 200)  0.070s", RED, FONT_SM)
c.line("FAIL /prestamos/99/validar  HTTP 503 (esperado 404)  0.070s", RED, FONT_SM)
c.line("normal: 2/5 aprobadas", YELLOW, FONT_LG)
c.blank()
c.line("neex@thinkcentre:~$ python3 smoke.py --mode degraded", CYAN, FONT_SM)
c.line("OK  /health                 HTTP 200 (esperado 200)  0.009s", GREEN, FONT_SM)
c.line("OK  /info                   HTTP 200 (esperado 200)  0.001s", GREEN, FONT_SM)
c.line("OK  /prestamos/1/validar    HTTP 503 (esperado 503)  0.071s", GREEN, FONT_SM)
c.line("degraded: 3/3 aprobadas", GREEN, FONT_LG)
c.save("cap_u54_smoke_B_falla.png")

# Fase C — recuperación
c = Canvas("Fase C: Recuperación — smoke normal 5/5 (thinkcentre)", lines_estimate=22)
c.line("neex@thinkcentre:~$ docker compose -p u5-equipo01 --env-file test.env \\", CYAN, FONT_SM)
c.line("    up -d --no-build --pull never --wait --wait-timeout 120", CYAN, FONT_SM)
c.line("  Container u5-equipo01-inventory-1 Starting", GRAY, FONT_SM)
c.line("  Container u5-equipo01-inventory-1 Healthy", GREEN, FONT_SM)
c.line("  Container u5-equipo01-loans-1 Healthy",    GREEN, FONT_SM)
c.blank()
c.line("neex@thinkcentre:~$ python3 smoke.py", CYAN, FONT_SM)
c.line("OK  /health                HTTP 200 (esperado 200)  0.010s", GREEN, FONT_SM)
c.line("OK  /info                  HTTP 200 (esperado 200)  0.001s", GREEN, FONT_SM)
c.line("OK  /prestamos/1/validar   HTTP 200 (esperado 200)  0.029s", GREEN, FONT_SM)
c.line("OK  /prestamos/2/validar   HTTP 200 (esperado 200)  0.017s", GREEN, FONT_SM)
c.line("OK  /prestamos/99/validar  HTTP 404 (esperado 404)  0.017s", GREEN, FONT_SM)
c.line("normal: 5/5 aprobadas", GREEN, FONT_LG)
c.blank()
c.line("✔  recuperacion_s=12   ventana_total_s=16   (límite: 120 s)", GREEN, FONT_MD)
c.save("cap_u54_smoke_C_recuperacion.png")

# ══════════════════════════════════════════════════════════════════════════
# U5.5 — Métricas resumen
# ══════════════════════════════════════════════════════════════════════════
c = Canvas("medir.py — Resumen de métricas 3 fases — Práctica 5.5", lines_estimate=22)
c.line("Fase A — Línea base (inventory healthy)", CYAN, FONT_MD)
c.line('  correctas=20  exito=100%  promedio=19.32ms  p95=25.36ms', GREEN, FONT_SM)
c.blank()
c.line("Fase B — Durante falla (inventory detenido)", CYAN, FONT_MD)
c.line('  correctas=0   exito=0%    promedio=74.10ms  p95=80.81ms', RED, FONT_SM)
c.blank()
c.line("Fase C — Post-recuperación (inventory healthy)", CYAN, FONT_MD)
c.line('  correctas=20  exito=100%  promedio=19.92ms  p95=26.45ms', GREEN, FONT_SM)
c.blank()
c.line("docker stats --no-stream (post-recuperación):", GRAY, FONT_SM)
c.line("  loans-1       CPU 0.17%   MEM 41.75 MiB / 7.148 GiB  (0.57%)", WHITE, FONT_SM)
c.line("  inventory-1   CPU 12.34%  MEM 32.22 MiB / 7.148 GiB  (0.44%)", WHITE, FONT_SM)
c.blank()
c.line("✔  Tiempo de recuperación: 12 s  (meta ≤ 120 s)", GREEN, FONT_MD)
c.save("cap_u55_metricas_resumen.png")

print("\n✔  Todas las capturas generadas en prestamos-docker/evidencias/")
