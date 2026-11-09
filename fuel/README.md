# fuel — Node + Python im gemeinsamen VitalOS-Backend

Stand: 2026-11-09.

## Layout

| Stück | Ort |
|---|---|
| Fastify Node (`server.mjs`, Sync/Push) | `fuel/` (dieser Ordner) |
| **Shared** (DACH/Omega3/utils) | `fuel/src/shared/` — SOT, echte Dateien |
| **Python** (Poetry/Alembic/FastAPI) | `fuel/backend/` |
| Frontend | `~/dev/fuel-dev` (Vite/`#shared` → hierher; Stubs unter `fuel-dev/src/shared`) |

```bash
# Node
node ~/dev/backend/fuel/server.mjs

# Python
poetry -P ~/dev/backend/fuel/backend run uvicorn backend.api.main:app --host 127.0.0.1 --port 4000
```

Kein Symlink auf `fuel-dev` — Node/pnpm materialisiert Symlinks zu Ordnern.

**Nicht** Coach-:9150 — Coach-API bleibt `coach-dev`.
