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
# oder aus fitness-dev (Symlink backend → hier):
cd ~/dev/fitness-dev && python3 -m backend serve
```

## Nicht hier (Verwechslungen)

| Stück | SOT |
|---|---|
| Catalog = KB (Exercises + Muscles + Inbox) | Daten `~/dev/fitness`; Tools `coach-dev/fitness/catalog/` |
| Coach-HTTP `:9150` | `~/dev/coach-dev/server.py` |
| Fitness-PWA | `~/dev/fitness-dev` |

Coach-:9150 und dieses Python-`backend/` sind **verschiedene** Stacks.
Details Ownership: `~/dev/coach-dev/docs/OWNERSHIP-MAP.md`.
