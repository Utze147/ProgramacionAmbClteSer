#!/usr/bin/env bash
cd ~/lab-u5/entrega-01 || exit 1
export IMAGE_TAG="$(cat commit.txt)"
dc() { docker compose -p u5-equipo01 --env-file test.env "$@"; }
mkdir -p evidencia

echo "=== FASE A: LINEA BASE ==="
date -u +%FT%TZ | tee evidencia/inicio.txt
dc ps -a | tee evidencia/ps-antes.txt
dc stats --no-stream > evidencia/recursos-antes.txt
python3 smoke.py | tee evidencia/humo-antes.txt
echo "Humo antes exit: $?"
python3 medir.py --fase evidencia/antes | tee evidencia/antes.json

echo "=== FASE B: FALLA CONTROLADA ==="
T_FALLA=$(date +%s)
date -u +%FT%TZ | tee evidencia/falla.txt
dc stop inventory
dc ps -a | tee evidencia/ps-falla.txt
python3 smoke.py | tee evidencia/humo-falla.txt
echo "Humo falla exit: $?"
python3 smoke.py --mode degraded | tee evidencia/degradado.txt
echo "Humo degraded exit: $?"
python3 medir.py --fase evidencia/durante | tee evidencia/durante.json
dc logs --timestamps --tail=30 loans inventory > evidencia/logs-falla.txt

echo "=== FASE C: RECUPERACION ==="
T_REC=$(date +%s)
dc up -d --no-build --pull never --wait --wait-timeout 120
python3 smoke.py | tee evidencia/humo-recuperado.txt
RESULTADO=$?
T_FIN=$(date +%s)
echo "humo/compose=$RESULTADO; recuperacion_s=$((T_FIN-T_REC)); ventana_total_s=$((T_FIN-T_FALLA))" | tee evidencia/recuperacion.txt
python3 medir.py --fase evidencia/despues | tee evidencia/despues.json
dc stats --no-stream > evidencia/recursos-despues.txt

echo "=== LIMPIEZA ==="
dc down
