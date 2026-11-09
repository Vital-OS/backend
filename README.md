# Gemeinsames VitalOS Node-Backend

> **Nicht Coach-:9150-SOT.** Die Coach-HTTP-API (Catalog/Inbox/`fitness.api`,
> embedded Relax, Coach-SPA) lebt ausschließlich in
> `~/dev/coach-dev/server.py` (`coach-api.service`, Port **9150**). Diesen Tree
> nicht als zweites Coach-API-Zuhause editieren oder dorthin „zurück“ spiegeln.
> Kein Pflicht-Umzug nach coach-dev — hier bleiben Node/Hono + Cloud Functions.
> Coach-Fokus: `~/dev/coach-dev/FOCUS.md`, `~/dev/coach-dev/docs/COACH-SERVER.md`.

Kanonischer Entwicklungsstand für **Node/Functions**: `~/dev/backend`, Branch `dev`.

- `server.mjs`, `server/`, Runtime-Module: bisheriges Fitness-Hono-Backend.
- `functions/fitness`: Fitness Cloud Functions, Codebase `fitness`.
- `fuel/`: Fuel Fastify-Node (ehem. `~/dev/fuel-backend`) — Sync/Push/server.mjs.
- `functions/journal`: Journal Cloud Functions, Codebase `journal`.
- `scripts/tc-cors-proxy.mjs`: TaskChampion-CORS-Proxy, unveränderte Ports/Origins.
- `bin/vos-backend [start|tc-proxy]`: lokaler Einstieg.

Python-Pakete liegen **mit** im Repo: `fitness/backend/` (Sessions/sync/notifier)
und `fuel/backend/` (Fuel Poetry/FastAPI). Coach mountet `fitness/backend` unter
`/fitness-api` (`COACH_FITNESS_BACKEND_ROOT`). Inbox/Catalog/`fitness.api` bleiben
in `coach-dev` — nicht hier editieren. Frontend-Repos zeigen per Pfad hierher
(kein Ordner-Symlink).

**Catalog/KB:** nicht in diesem Repo. Pointer + Ist-Modell unter
[`fitness/CATALOG.md`](fitness/CATALOG.md) (Daten-SOT `~/dev/fitness`, Tools
`coach-dev/fitness/catalog/`, App-Default Yuhonas = Pflaster).

Das Repo übernimmt die Historie von `fitness-backend`; dessen Remote bleibt vorerst erhalten. Es wurde nichts gepusht oder deployed. Der alte Checkout `~/dev/fitness-backend` bleibt unverändert als Startpfad für bereits konfigurierte Dienste erhalten; die Frontend-Dev-Starts verwenden künftig dieses Repo. Die identischen Functions-Quellen und Paket-Manifeste wurden aus den Frontend-Checkouts entfernt. Dort bleiben lediglich unbearbeitete Lockfiles, lokale Deploy-Konfiguration und Installationsreste bis zur späteren Bereinigung erhalten. Zukünftige Backend-Edits ausschließlich hier.

Firebase-Codebase-Namen und Funktionsnamen bleiben erhalten. `firebase.json` dieses Repos besitzt die Functions-Deployments; Frontend-Manifeste nur Hosting. Ein gemeinsamer HTTP-Server aus allen Functions ist noch kein Teil dieser Quellzusammenführung.

Auf ausdrücklichen Nutzerwunsch: keine Lockfile-Erzeugung, keine Backend-Tests und keine Backend-Inbetriebnahme in diesem Schritt. Kein Dienst wurde gestartet, gestoppt oder neu gestartet. Vor einem Backend-Release Abhängigkeiten gemeinsam installieren, Runtime prüfen und die bestehenden Service-Units geplant umstellen. Secrets und Nutzerdaten werden nicht verschoben.

## Dependency-Entkopplung

`nodemon` ist hier als Dev-Abhängigkeit deklariert. Fitness startet den API-Dev-Prozess über `npm --prefix ../backend run dev`. Die übernommenen Journal-Functions-Tests liegen unter `tests/journal` (`npm run test:journal`); sie wurden auf Nutzerwunsch nicht ausgeführt. `deploy/fitness-dev.service` enthält die vorbereitete Unit für die neuen Backend-Pfade, wurde aber nicht installiert. Die bisher installierte Unit verwendet noch das vorhandene nodemon unter Fitness; vor einer Neuinstallation/Bereinigung dieser alten Pakete muss die Unit in einem getrennten Runtime-Schritt umgestellt werden.
