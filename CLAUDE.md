# Gemeinsamer Node-Backend-Owner

Kanonisch ist jetzt `~/dev/backend/`; siehe README.md und AGENTS.md. Der ursprüngliche Name `fitness-backend` beschreibt nur den übernommenen Hono-Bestand.

# CLAUDE.md — fitness-backend

Backend (Node), aus `~/dev/fitness-dev/CLAUDE.md` ausgelagert (Stand 2026-11-04). Das Modul-Repo `~/dev/fitness-dev` liefert Daten/Frontend; dieser Code läuft nur hier. Layout und Pfad-Auflösung: siehe `package.json`/`server.mjs`.

## Backend — Server-Rollen auf einen Blick

| Datei | Port | Typ | Rolle |
|-------|------|-----|-------|
| `server.mjs` | 9100 | Node/Hono | **DEV-Server** — Vite-Proxy-Target, Frontend-Dev |
| `fitness/api/main.py` | 9150 | Python/FastAPI | **Prod-Backend** — Tailscale-Funnel, Direktimports, Service `fitness-api.service` |

**server.mjs** (Hono, `@hono/node-server`):
- API-Routen: `/session`, `/journal`, `/exercises/search`, `/coverage`, `/fitness/plan`, `/fitness/weekly`, `/fitness/export`, `/fitness/body`
- Static-Serving (dist/ oder public/) + SPA-Fallback
- Proxies: wger (lokal, derzeit gestoppt), HabitSync (:6842)
- **Session-Storage (seit 2026-08-23, siehe Sub-Doc-Sektion "Session-Storage:
  Schichten & Konfliktmodell" in `docs/ARCHITECTURE.md`):** `POST /session`
  schreibt nur noch die JSON-Datei (SOT) und benachrichtigt danach — awaited,
  nicht mehr fire-and-forget — `fitness-api.service`, das per SQLAlchemy-
  Upsert die einzige `training_history.sqlite`-Instanz schreibt. Node hat
  keinen eigenen SQLite-Writer mehr (früher paralleler, unkoordinierter
  better-sqlite3-Writer, Ursache für ~57/116 Zero-Value-Zeilen). Response
  trägt `sqliteSync: false`, wenn der Python-Sync fehlschlägt — der JSON-Save
  selbst bleibt davon unberührt.
- **wger Status (2026-08-30)**: Der Docker-Stack unter `~/.local/docker-apps/wger` ist aktuell bewusst gestoppt, weil wger faktisch nicht als aktives Fitness-Backend genutzt wird. Relevante SOTs fuer Plaene, Sessions und lokale Runtime bleiben `server.mjs`/`fitness-api.service` plus `~/.aos/fitness/`. Falls wger spaeter wieder aktiviert wird, Host-Zugang ueber `http://localhost` bzw. `WGER_BASE=http://127.0.0.1/api/v2`, nicht `:8000`.
- **wger Gewichtssync**: `POST /fitness/body` mit `weight_kg` → schreibt Body-JSON + pusht `POST /api/v2/weightentry/` zu wger (fire-and-forget). Token: `WGER_API_TOKEN` env. Base-URL: `WGER_BASE` env (frueher oft `:8000` dokumentiert, tatsaechlicher Host-Zugang ueber `:80`, siehe `../fitness/catalog/CLAUDE.md`).
- **UID-Fallback (Fix 2026-08-15)**: alle Routen ohne expliziten `uid`-Query-Param
  fallen jetzt einheitlich auf `FITNESS_UID` (aufgelöst aus `.active-uid`-Datei
  bzw. Env, Modul-Konstante oben in der Datei) zurück. Vorher fielen 12 Routen
  stattdessen auf den literalen String `"default"` zurück, während andere
  bereits korrekt `FITNESS_UID` nutzten — dadurch landeten Requests ohne
  `?uid=`/`X-User-UID`-Header in einem separaten `~/.aos/fitness/users/default/`-
  Ordner, byte-identisch dupliziert zur echten UID (verifiziert + Ordner
  gelöscht). Das Python-Prod-Backend (`fitness/api/config.py::_uid_from_request`)
  hatte diesen Bug nie — dort war die Fallback-Kette schon korrekt bis auf
  `_active_uid_fallback()`.

**API-Autodoc (2026-08-31, `@hono/swagger-ui` + `@hono/zod-openapi`):**
`GET /docs` (Swagger UI) und `GET /openapi.json` (das Spec selbst) laufen
mit. Zwei Ebenen, bewusst nicht identisch tief dokumentiert:
- **Basis-Ebene (alle ~60 Routen):** `buildOpenApiSpec()` in `server.mjs`
  introspektiert zur Laufzeit Honos eigene Routing-Tabelle (`app.routes`,
  offiziell öffentliches API laut `hono-base.d.ts`) und listet jede Route
  mit Pfad/Methode/Path-Params — kein Handschrift-Eintrag, kann also nie
  hinter dem Code zurückfallen, liefert aber keine Body-/Response-Schemas.
- **Zod-Ebene (nur `GET /exercises/search`, `GET /fitness/plan`,
  `POST /session`):** `app` ist `OpenAPIHono` statt `Hono` (Drop-in-Ersatz,
  alle anderen `app.get/post/...`-Aufrufe unverändert lauffähig). Diese drei
  Routen sind stattdessen über `app.openapi(createRoute({...}), handler)`
  mit echten Zod-Schemas registriert — inkl. echter Request-Validierung
  (kaputte Query-Werte/Bodies geben jetzt `400` mit ZodError statt vorher
  stillem Fallback auf leere Defaults). `POST /session`s Body-Schema ist
  bewusst `.loose()` + fast komplett optional, um reale Session-Payloads mit
  gewachsenen Zusatzfeldern (`slots[]`, `rev`, ...) nicht zurückzuweisen —
  Ziel ist Malformed-Input-Schutz, keine strenge Shape-Gate-Validierung.
  `GET /openapi.json` merged beide Ebenen: Basis-Spec als Fallback, die
  Zod-Routen überschreiben ihren jeweiligen Pfad/Methode-Eintrag mit dem
  über `app.getOpenAPIDocument()` gewonnenen, schema-reichen Eintrag.
- Muster für weitere Routen: siehe die drei bestehenden `createRoute(...)`-
  Blöcke in `server.mjs` als Vorlage.

**fitness-runtime.mjs** (Shared Runtime): `searchExercises()`, `buildPlan()`,
`getWeeklySummary()` (via Python weekly.py), `exportSessionMarkdown()`.

**Daten**: `~/.aos/fitness/`
- `sessions/YYYY-MM-DD.json` — Session-Logs (SOT für Node-Server)
- `sessions/training_history.sqlite` — SQLite Mirror (SOT für catalog Python-Tools)
- `journal/YYYY-MM-DD.md` — Text-Notizen
- `body/YYYY-MM-DD.json` — Körpermessungen (Fitbit-Pipeline)
- `plan.json` — Aktiver Trainingsplan
- `agent-state/` — catalog Runtime-State (Symlink: catalog/state)

## Org-Taskwarrior (global) — gilt fuer alle Agenten der VitalOS-Org

Verbindlich fuer alle Agenten (Vibe, Claude, Codex, Gemini) in Org-Kontexten
(Owner-Weisung 2026-11-07):

1. EINE globale Org-Task-DB — KEINE eigenen Rollen- oder Repo-DBs mehr:
   `TASKRC=~/.local/state/vitalos-org/taskrc` (DB liegt daneben in `task/`).
   Alte Repo-DBs sind archiviert unter `~/.local/state/vitalos-org/archive-repodb/`.
2. Daniels private Taskwarrior-DB (`~/.task`, u. a. Hotlist `+hot`) bleibt
   TABU fuer Schreibzugriffe — nur lesend (CEO-Runde: Task `status:pending +hot`).
3. Rolle = Tag: Jeder Agent taggt seine eigenen Aufgaben mit seiner Rolle:
   `+ceo`, `+cto`, `+al`, `+pm`, `+alpha`, `+betta` …
4. Abteilung/Repo = project: `project:fitness-dev`, `project:journal-dev`,
   `project:vitalos-prod`, `project:dotfiles`, `project:aos` …
5. Prio-Encoder (in der Org-taskrc verankert):
   - `+hit` und `+br` sind EIN Tier (Hits = Big Rocks, Koeffizient 8.0) —
     hoechste Dringlichkeit, `+hit` = `+br`.
   - `+lr` 2.0 (Little Rocks).
   - `+hot` 1.0 — NUR Potential/Sichtbarkeit, wird NIE automatisch ausgefuehrt;
     ob ein Potential jetzt anfaellt, entscheidet der Door War (Sonntagsrunde).
   - `+s` -1.0 (Sand, Zeitverschwendungsroutine).
   - `+go` ist KEINE Prioritaet und bewirkt nichts — Freigaben laufen ueber
     die Rollen (CTO-Freigabeprozess), nicht ueber Urgency.
6. Aufgaben IMMER per UUID anfassen (`task <uuid> modify|done|info`), NIE per
   ID — IDs renummerieren sich nach jedem `done` (Fehltreffer-Gefahr).
7. Guard: orgsh und die Runner verweigern den Lauf, wenn die Org-taskrc fehlt —
   kein stiller Rueckfall auf die Privat-DB.
8. Uebersicht/Rang: `TASKRC=~/.local/state/vitalos-org/taskrc \
   ~/.org/venv/bin/python ~/aos/bin/aos door plan quadrants --json`
   (Eisenhower-Sicht Q1–Q4).
