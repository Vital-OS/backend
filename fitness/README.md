# fitness — Hinweisordner im Node-Backend

Dieser Pfad dokumentiert, **was Fitness-Backend hier ist und was nicht**.
Kein Python-Catalog, keine KB-YAML-Kopie.

Stand: 2026-11-09.

## Was in `~/dev/backend` zu Fitness gehört

| Stück | Ort in diesem Repo |
|---|---|
| Hono-Dev-Server (`server.mjs`, Runtime) | Repo-Root |
| Cloud Functions Codebase `fitness` | `functions/fitness/` |
| Deploy-/Unit-Hinweise | `deploy/`, `firebase.json` |

## Was **nicht** hier liegt (häufige Verwechslung)

| Stück | Tatsächliche SOT |
|---|---|
| Catalog = KB (Exercises + Muscles + Inbox-Gate) | Daten: `~/dev/fitness` → Coach-Submodul `fitness/catalog/kb` |
| Catalog-Python (`coach catalog`) | `~/dev/coach-dev/fitness/catalog/` |
| Coach-/Prod-HTTP `:9150` (Inbox, Sessions, Workouts) | `~/dev/coach-dev/server.py` (`coach-api.service`) |
| Fitness-PWA | `~/dev/fitness-dev` |

Ausführlich: `~/dev/coach-dev/docs/OWNERSHIP-MAP.md` und
[`CATALOG.md`](CATALOG.md) in diesem Ordner.
