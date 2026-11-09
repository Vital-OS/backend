# Catalog / KB — wo und wie (nicht in diesem Repo)

Stand: 2026-11-09. Abgeleitet aus dem Live-Tree unter
`coach-dev/fitness/catalog/` und `kb/AGENTS.md` — nicht spekulativ.

## Catalog = KB = eine Expert-DB

**Catalog und KB sind dasselbe Projekt:** Exercises + Muscles (+ Rules/Notes/Anatomy).
Es gibt nur **eine** coach-approved Übungs-DB: `kb/exercises` (plus `kb/muscles`).

| Schicht | Rolle |
|---|---|
| **Bulk-Rohstoff** | `unreviewed_wger.yml` + Vendor `free-exercise-db/dist/exercises.json` (yuhonas) — zu viel auf einmal fürs Gate; Session/Plan: Yuhonas zusätzlich Runtime-Mirror |
| **App-Default (jetzt)** | Original-**Yuhonas** wie auf Git (Pin/CDN) — Verbandspflaster für stabilen Übungsbetrieb, bis die KB feature-dicht ist |
| **Gate** | `kb/inbox/` — nur Coach; Bulk erst `approved`, wenn enhanced und app-feature-gerecht |
| **Expert-Brain** | Freigegebene YAMLs in `kb/exercises/` — Frontend-**Build** verbaut sie als JS |

Beispiel: Yuhonas kennt keine vorderen/hinteren Schultern → zu grob für feinere
App-Features; deshalb reicht der Default-Mirror nicht als Expert-Brain.

Catalog/KB ist Coach-Werkzeug, **nicht** Kern der Fitness- oder Coach-App-UI.
Apps sollen Firestore-nativ (+ Offline-Queue) laufen; Local-Node hier ist Dev/Mirror,
kein Pflicht-Lebensnerv.

## Pfade (SOT)

```
~/dev/fitness/                      YAML-Datenrepo (nimmsel23/fitness)
~/dev/coach-dev/fitness/catalog/    Python-CLI/Tools (`coach catalog`)
~/dev/coach-dev/fitness/catalog/kb  Git-Submodul → ~/dev/fitness
```

Live-Zählung (2026-11-09, Submodul-Checkout): ~95 Exercise-YAMLs, ~12 Inbox-Drafts,
~91 Muscle-YAMLs.

## Einstieg

- CLI: `coach catalog` (Alias `coach agent`) in `coach-dev`
- Ownership-Karte: `~/dev/coach-dev/docs/OWNERSHIP-MAP.md`
- Flow Inbox→Approve: `~/dev/coach-dev/docs/EXERCISE_CATALOG_FLOW.md` (falls vorhanden)

## Dieses Backend-Repo

Hier nur Node/Hono + `functions/fitness` (Ordner `fitness/` = Pointer).
Sessions-Python: `~/dev/coach-dev/fitness-backend/backend`. Keine zweite Catalog-Kopie.
Siehe [`README.md`](README.md).
