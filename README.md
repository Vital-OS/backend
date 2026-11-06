# Gemeinsames VitalOS Node-Backend

Kanonischer Entwicklungsstand: `~/dev/backend`, Branch `dev`.

- `server.mjs`, `server/`, Runtime-Module: bisheriges Fitness-Hono-Backend.
- `functions/fitness`: Fitness Cloud Functions, Codebase `fitness`.
- `functions/journal`: Journal Cloud Functions, Codebase `journal`.
- `scripts/tc-cors-proxy.mjs`: TaskChampion-CORS-Proxy, unveränderte Ports/Origins.
- `bin/vos-backend [start|tc-proxy]`: lokaler Einstieg.

Python-Backends und weitere VitalOS-Domänen bleiben bei ihren bisherigen Ownern. Hier wird nur der zugehörige Node-Backend-Code gesammelt. Build-/Frontend-Skripte bleiben in den Frontend-Repos.

Das Repo übernimmt die Historie von `fitness-backend`; dessen Remote bleibt vorerst erhalten. Es wurde nichts gepusht oder deployed. Der alte Checkout `~/dev/fitness-backend` bleibt unverändert als Startpfad für bereits konfigurierte Dienste erhalten; die Frontend-Dev-Starts verwenden künftig dieses Repo. Bestehende Functions-Quellen in den Frontends bleiben vorerst eingefrorene Kompatibilitätsstände. Zukünftige Backend-Edits ausschließlich hier.

Firebase-Codebase-Namen und Funktionsnamen bleiben erhalten. `firebase.json` dieses Repos besitzt die Functions-Deployments; Frontend-Manifeste nur Hosting. Ein gemeinsamer HTTP-Server aus allen Functions ist noch kein Teil dieser Quellzusammenführung.

Auf ausdrücklichen Nutzerwunsch: keine Lockfile-Erzeugung, keine Backend-Tests und keine Backend-Inbetriebnahme in diesem Schritt. Kein Dienst wurde gestartet, gestoppt oder neu gestartet. Vor einem Backend-Release Abhängigkeiten gemeinsam installieren, Runtime prüfen und die bestehenden Service-Units geplant umstellen. Secrets und Nutzerdaten werden nicht verschoben.
