# Laboratorio 5.2 — Configuración externa y cambio de ambiente

## Construcción única
```powershell
docker compose --env-file config/dev.env build
```

## Ejecutar desarrollo (puerto 8000, timeout 3 s)
```powershell
docker compose --env-file config/dev.env up -d --no-build --pull never --wait
```

## Cambiar a prueba sin reconstruir (puerto 8002, timeout 1 s)
```powershell
docker compose --env-file config/test.env up -d --no-build --pull never --force-recreate --wait
```

## Cambiar a prueba alternativa (puerto 8003, timeout 2 s)
```powershell
docker compose --env-file config/alt.env up -d --no-build --pull never --force-recreate --wait
```

## Retorno a desarrollo y limpieza
```powershell
docker compose --env-file config/dev.env up -d --no-build --pull never --force-recreate --wait
docker compose --env-file config/dev.env down
```
