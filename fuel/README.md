# fuel — Node + Python im gemeinsamen VitalOS-Backend

Stand: 2026-11-09.

Früher eigenes Repo `~/dev/fuel-backend` (Node, subtree aus fuel-dev).
Python lag nested in `fuel-dev/backend/` und war nie sauber extrahiert.

## Layout

| Stück | Ort |
|---|---|
| Fastify Node (`server.mjs`, Sync/Push) | `fuel/` (dieser Ordner) |
| **Python** (Poetry/Alembic/FastAPI nutrition) | `fuel/backend/` |
| Frontend | `~/dev/fuel-dev` (`src/shared` hierher gesymlinkt) |

```bash
# Node
node ~/dev/backend/fuel/server.mjs

# Python (Poetry-Projektroot = fuel/backend)
poetry -P ~/dev/backend/fuel/backend run uvicorn backend.api.main:app --host 127.0.0.1 --port 4000
# oder aus fuel-dev (Symlink backend → hier)
```

**Nicht** Coach-:9150 — Coach-API bleibt `coach-dev`.
