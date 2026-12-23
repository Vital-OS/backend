# VitalOS Backend

Gemeinsames Backend-Repo (`nimmsel23/backend`, lokal `~/.local/backend`). Es ist die
Heimat der Backends der VitalOS-Domänen. Die Domänen-Apps liegen in den `*-dev`-Repos
(Adapter/Frontends), die Coach-Oberfläche und der Host `server.py` (:9150) in `coach-dev`.

## Layout

| Pfad | Inhalt |
| --- | --- |
| `node/` | Das bisherige Node-Backend: Hono-Server (`server.mjs`, `server/`), Cloud Functions (`node/functions/{fitness,journal}`), Fuel-Fastify (`node/fuel/`, Legacy), TaskChampion-CORS-Proxy (`node/scripts/`), `node/bin/vos-backend` |
| `fuel/`, `fitness/` (künftig) | Python-Domänenpakete **direkt im Root**, damit `coach-dev/backend` als Gitlink auf dieses Repo zeigen kann und `PYTHONPATH=…/backend` unverändert bleibt. **Noch nicht angelegt** — Umzug aus `coach-dev/backend/` steht aus. Der heutige Root-Ordner `fitness/` (nur Pointer-Doku) weicht dem Paket |
| `node_modules/` | Installation dieses Repos (pnpm-Workspace nur für `node/functions/*`). Pakete in `node/` lösen es über die Verzeichnis-Hierarchie auf |
| `firebase*.json`, `.firebaserc` | Bleiben im Root; `source` zeigt auf `node/functions/*` |
| `package.json`, `pnpm-*` | Workspace dieses Repos; Skripte rufen `node/...` auf |
| `fitness/` | Nur Pointer-Doku (Katalog/KB liegt nicht hier) |

## Was *nicht* hier ist

- Die laufende Coach-/Fuel-/Fitness-API (Python, `:9150`) wird weiter aus
  `coach-dev/server.py` bedient und bindet `coach-dev/backend/{fuel,fitness}` ein.
  Das Node-Fuel unter `node/fuel/` wird produktiv nicht verwendet.
- Katalog/KB-Daten: `~/.local/fitness`, `~/.local/fuel`.

## Befehle (Root)

```
pnpm start        # node node/server.mjs      (Dev-Server :9100)
pnpm test         # node --test node/server/tests node/scripts/tests
pnpm tc-proxy     # TaskChampion-CORS-Proxy
```

Firebase-Deploys laufen aus dem Repo-Root (`firebase.json`, Codebases `fitness` und `journal`).
Keine automatische Veröffentlichung, kein Dienst-Restart ohne Freigabe.

## Geplant

- Python-Domänen hierher ziehen (Ziel: Fuel-Issues und -Commits landen in diesem Repo statt in
  `coach-dev`); `coach-dev` bindet sie dann per uv-Path-Source ein.
- **Kein repo-übergreifender pnpm-Workspace.** Entscheidung 2026-12-23: Jedes Repo hat seine eigene
  Installation und sein eigenes Lockfile. Ein Workspace über getrennte Git-Repos kippte schon einmal
  den Lockfile je nach Installationsort (CI sieht die Nachbarordner nicht). `~/.local` bleibt der
  Ordner, in dem die Repos nebeneinander liegen. Zusammengehalten wird per uv-Path-Source (Python)
  und einer Repo-Übersicht im Meta-Repo `vitalos`.
