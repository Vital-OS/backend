# fitness — Domäne im gemeinsamen Backend

Stand: 2026-11-09.

## Hier im Repo

| Stück | Ort |
|---|---|
| Hono-Dev-Server (`server.mjs`, Runtime) | Repo-Root |
| Cloud Functions Codebase `fitness` | `functions/fitness/` |
| **Python-Paket** (sync/notifier/pusher/api/cli) | `fitness/backend/` |
| Catalog-Hinweis | [`CATALOG.md`](CATALOG.md) |

Start Python (vom Parent dieses Ordners, Package-Name `backend`):

```bash
cd ~/dev/backend/fitness && python3 -m backend serve
```

## Nicht hier (Verwechslungen)

| Stück | SOT |
|---|---|
| Catalog = KB (Exercises + Muscles + Inbox) | Daten `~/dev/fitness`; Tools `coach-dev/fitness/catalog/` |
| Coach-HTTP `:9150` | `~/dev/coach-dev/server.py` |
| Fitness-PWA | `~/dev/fitness-dev` |

Zwei FastAPI-Welten auf demselben Coach-Prozess:
`fitness.api` (Inbox, coach-dev) ≠ dieses `backend`-Paket (`/fitness-api`).
Details: `~/dev/coach-dev/docs/OWNERSHIP-MAP.md`.

## Coach-Mount

`coach-api.service` (:9150) mountet dieses Paket unter **`/fitness-api`**
(`COACH_FITNESS_BACKEND_ROOT` Default = dieser Ordner). Inbox/Catalog bleiben
`coach-dev` (`fitness.api`) — nicht verwechseln.

