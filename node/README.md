# Gemeinsames VitalOS Node-Backend

> **Nicht Coach-:9150-SOT.** Die Coach-HTTP-API (Catalog/Inbox/`fitness.api`,
> embedded Relax, Coach-SPA) lebt ausschließlich in
> `~/dev/coach-dev/server.py` (`coach-api.service`, Port **9150**). Diesen Tree
> nicht als zweites Coach-API-Zuhause editieren oder dorthin „zurück“ spiegeln.
> Kein Pflicht-Umzug nach coach-dev — hier bleiben Node/Hono + Cloud Functions.
> Coach-Fokus: `~/dev/coach-dev/FOCUS.md`, `~/dev/coach-dev/docs/COACH-SERVER.md`.

Kanonischer Entwicklungsstand für **Node/Functions**: `~/dev/backend`, Branch `main`.

- `server.mjs`, `server/`, Runtime-Module: bisheriges Fitness-Hono-Backend.
- `functions/fitness`: Fitness Cloud Functions, Codebase `fitness`.
- `fuel/`: Fuel Fastify-Node (ehem. `~/dev/fuel-backend`) — Sync/Push/server.mjs.
  > **Hinweis:** Das Node-Backend unter `fuel/` (`server.mjs`, Fastify) wird
  > produktiv **nicht** verwendet. Die laufende Fuel-/Coach-API ist die
  > Python-Implementierung (`coach-dev/backend/fuel`, FastAPI, Port 9150).
  > Der Node-Tree hier ist Referenz/Legacy — produktive Änderungen gehören
  > in die Python coach-api.
- `functions/journal`: Journal Cloud Functions, Codebase `journal`.
- `scripts/tc-cors-proxy.mjs`: TaskChampion-CORS-Proxy, unveränderte Ports/Origins.
- `bin/vos-backend [start|tc-proxy]`: lokaler Einstieg.

Python: `fuel/backend/` (Fuel Poetry/FastAPI) bleibt hier. Sessions-Python
und anatomy-kb liegen unter **`~/dev/coach-dev`** (`fitness/backend`,
`anatomy-kb`); `fitness/` hier ist nur Pointer — siehe
[`fitness/README.md`](fitness/README.md). Inbox/Catalog/`fitness.api` = coach-dev.

**Catalog/KB:** nicht in diesem Repo. Pointer + Ist-Modell unter
[`fitness/CATALOG.md`](fitness/CATALOG.md) (Daten-SOT `~/dev/fitness`, Tools
`coach-dev/fitness/catalog/`, App-Default Yuhonas = Pflaster).

GitHub-Remote: `nimmsel23/backend` (2026-11-09 umbenannt von `fitness-backend`; GitHub redirected die alte URL). Kanonischer Checkout: `~/dev/backend`. Frontend-Dev-Starts zeigen hierher. Zukünftige Backend-Edits ausschließlich hier.

Firebase-Codebase-Namen und Funktionsnamen bleiben erhalten. `firebase.json` dieses Repos besitzt die Functions-Deployments; Frontend-Manifeste nur Hosting. Ein gemeinsamer HTTP-Server aus allen Functions ist noch kein Teil dieser Quellzusammenführung.

Auf ausdrücklichen Nutzerwunsch: keine Lockfile-Erzeugung, keine Backend-Tests und keine Backend-Inbetriebnahme in diesem Schritt. Kein Dienst wurde gestartet, gestoppt oder neu gestartet. Vor einem Backend-Release Abhängigkeiten gemeinsam installieren, Runtime prüfen und die bestehenden Service-Units geplant umstellen. Secrets und Nutzerdaten werden nicht verschoben.

## Dependency-Entkopplung

`nodemon` ist hier als Dev-Abhängigkeit deklariert. Fitness startet den API-Dev-Prozess über `npm --prefix ../backend run dev`. Die übernommenen Journal-Functions-Tests liegen unter `tests/journal` (`npm run test:journal`); sie wurden auf Nutzerwunsch nicht ausgeführt. `deploy/fitness-dev.service` enthält die vorbereitete Unit für die neuen Backend-Pfade, wurde aber nicht installiert. Die bisher installierte Unit verwendet noch das vorhandene nodemon unter Fitness; vor einer Neuinstallation/Bereinigung dieser alten Pakete muss die Unit in einem getrennten Runtime-Schritt umgestellt werden.

## Produkt-Journal: eigener Release-Weg (Owner-Korrektur 2026-11-26)

`~/vitalos/prod` ist das Store-Produkt, keine Produktionsstufe der privaten
Shell. Backend-Quellcode bleibt hier; `firebase.product.json` ist der getrennte
Release-Einstieg nach `vitalos-prod`. Der Predeploy-Guard prüft das Projekt,
deaktiviertes direktes Firebase AI Logic sowie eingeschränkte API-Keys.
Ein Gemini-Serverschlüssel muss über `VOS_GEMINI_SERVER_KEY_ID` ausdrücklich
identifiziert sein. Schlüsselwerte werden nicht abgefragt oder ausgegeben.
Nur nach eigenem Veröffentlichungsauftrag gezielte Callables deployen; kein
Whole-Codebase-Deploy, kein privates Credential-Fallback. Vorher Quellrevision
veröffentlichen und Produkt-Secrets/IAM prüfen. App-Gitlinks und Shell-Hosting
veröffentlichen diese Functions nicht. Live am 2026-11-26: Smart-Log-Callables
vorhanden, `voiceReflect` noch nicht. Keine Produktfreischaltung aus privaten
Entitlements ableiten. Weitere Übergabe: `~/vitalos/prod/docs/PRODUCT-CHECKOUT.md`.
