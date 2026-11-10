- 2026-11-10: chore(deps) major stack align — React 19 / Vite 8.3.6 / plugin-react 6.2.1 / Firebase 13 (age-safe pins, pnpm-workspace overrides).

## 2026-11-09 — deps: minor/patch Upgrades

- ncu --target minor; Age-sichere Pins (vite/rolldown); packageManager pnpm@11.3.0.

## 2026-11-09 — Sessions-Python / anatomy-kb → Coach

- `fitness/backend` und `fitness/anatomy-kb` aus diesem Repo entfernt.
- `fitness/` nur noch Pointer-Docs; SOT: `~/dev/coach-dev/fitness-backend`, `~/dev/coach-dev/anatomy-kb`.
- Node/Functions unverändert. Kein Dienst-Restart.

## 2026-11-09 — Node Tooling (Biome/knip/engines/smoke)

- `engines.node: >=22.13`, Scripts `tooling:biome|knip|check`.
- Check.yml: Biome format auf `scripts/`; knip report (continue-on-error).
- SSOT-Vorlagen: `~/vitalos/tooling/`.

## 2026-11-09 — CATALOG: Yuhonas = Vendor JSON, kein YAML-Dump

- Bulk-Rohstoff-Zeile: `unreviewed_yuhonas.yml` → `vendor/free-exercise-db/dist/exercises.json`.

## 2026-11-09 — onPlanPublished → functions/fitness

- `planPublished.js` + Test + YAML-Texte; Export in `functions/fitness/index.js`.
- SOT/Deploy: Codebase `fitness`. Strava bleibt Fitness-PWA-only (nicht Plan/Coach).
- plan-dev `functions/` geleert → `MIGRATED.md`.

## 2026-11-09 — Docs: Coach-Mount klar

- README/AGENTS: Sessions-Python gehört zum Coach-Mount, Inbox bleibt coach-dev.

## 2026-11-09 — Coach mountet fitness/backend

- Sessions-Python unter `fitness/backend` wird von `coach-api` als `/fitness-api` geladen.

# 2026-11-09 — Plan-Abnahme: Org-zsh + Deploy-Nachweis

Deploy `functions:journal` vitalos-prod bereits ACTIVE (`analyzeSmartLog` 2026-11-08T21:17:48Z). Plan-Luecke geschlossen: zsh `vitalos-org.zsh` + orgsh-Hook; bare task = Org-DB. Annotation `5f09bbb1`.

## 2026-11-09 — fuel shared ohne Symlink

- `fuel/src/shared` ist echte SOT (nicht mehr Link auf fuel-dev).
- Frontend: `#shared` + Re-Export-Stubs; Deploy synct Shared aus Backend.

## 2026-11-09 — Frontend ohne Backend-Symlinks

- `*-dev` zeigen per Pfad auf `fitness/backend` bzw. `fuel/backend`, keine Symlinks mehr.

## 2026-11-09 — Python-Backends absorbiert

- `fitness-dev/backend` → `fitness/backend/` (SOT); Frontend hält Symlink.
- `fuel-dev/backend` → `fuel/backend/` (SOT neben Node); Frontend hält Symlink.
- Coach-:9150 unverändert in `coach-dev`.

## 2026-11-09 — Fuel-Node nach backend/fuel

- Ehem. `~/dev/fuel-backend` nach `fuel/` gezogen; Compat-Symlink `~/dev/fuel-backend` → `backend/fuel`.
- Codex-Worktree `fuel-backend-supplement-scope` entfernt; Checkout archiviert.
- `aos-fuel-dev.service` WD → `%h/dev/backend/fuel`.

## 2026-11-09 — Catalog-Pointer unter fitness/

- `fitness/README.md` + `fitness/CATALOG.md`: Catalog=KB, Inbox-Gate, Yuhonas als
  App-Default-Pflaster; SOT-Pfade zu `~/dev/fitness` / `coach-dev`. Keine YAML-
  Kopie in backend. README/AGENTS verlinken darauf.

## 2026-11-08 — Functions package-lock.json versioniert

`functions/fitness/package-lock.json` und `functions/journal/package-lock.json` in den Tree aufgenommen (waren untracked; Deploy/CI-Reproduzierbarkeit).

## 2026-11-08 — Journal-Functions Deploy vitalos-prod (Owner „deploy“)

`firebase deploy --only functions:journal --project vitalos-prod` aus `~/dev/backend` (HEAD `a10eab3`, Fix `5f2f694`). Alle 8 Journal-Functions Successful update; `analyzeSmartLog` ACTIVE `europe-west1` updateTime `2026-11-08T21:17:48Z`. Emulator-Gruennachweis offen (Mo 13:00). Org-Task `5f09bbb1` annotiert.

## 2026-11-08 — analyzeSmartLog fail closed abbilden, entschiedene Quota-Locks freigeben

Der Emulator-Lauf 08.11. 01:14 CET endete auf 500 `smart_log_failed` mit leeren Details (Org-Task 5f09bbb1). Function-Log-Beleg: Gemini antwortete, `validateResult` warf `schema_meal` (Nicht-HttpsError) → Catch-all-500; danach blieb der Request `locked` mit gebundener Tagesquote (1/1 → 0/1, klemmender Lock). Fix lokal auf dev, Commit `5f2f694`: `index.js` mappt jetzt jeden Nicht-HttpsError per `smartLogFailure()` auf einen definierten HttpsError-Code mit sprechendem Fehlertext inkl. Provider-Status (429→resource-exhausted, 408/504→deadline-exceeded, 5xx→unavailable, Schema/JSON→internal `smart_log_invalid_result`, Netz→unavailable); `smart-log.js` gibt bei vom Provider vollständig gelieferter, abschließend abgelehnter Antwort (leer/ungültiges JSON/Schema, Flag `outcomeDecided`) die Quota-Reservation frei und markiert den Request `failed` samt Grund — Transport-Fehler mit unbekanntem Ausgang bleiben wie bisher `locked`. Belege: `node --check` beide Dateien grün; Test-Suite identisch zur Baseline 15/24 (9 Rot = Vorbestand, Testfile noch Wochen-Modell); Ad-hoc-Probe 5/5 PASS, Mapping-Probe 9/9 PASS. Kein Deploy, kein Push.

---

## 2026-11-07 — Smart-Log erkennt Kraftübungen und Sätze

Smart-Log kann ausdrücklich genannte Kraftübungen sowie genannte Wiederholungen und kg-Angaben strukturiert vorschlagen. Backend und Journal-Client begrenzen und validieren die Felder; die Vorschau erlaubt Korrekturen, Hinzufügen und Entfernen vor dem Speichern. Fitness-Sessions erhalten `exercises`/`exercise_count` im bestehenden Sessionformat. Syntax- und Diff-Prüfungen; keine Tests, kein Build, kein Deploy.

---

## 2026-11-07 — Makro-Schätzungen an Portionshinweise gebunden

Der Smart-Log-Prompt übernimmt vom Nutzer genannte Makros unverändert. Modellwerte werden nur für ausreichend bestimmte Lebensmittel geschätzt; bei fehlender Menge ist eine typische Portion nur für ein eindeutiges Einzel-Lebensmittel erlaubt und die Annahme kommt in die editierbare Mahlzeitnotiz. Vage Mischgerichte bleiben ohne erfundene Werte. Jede Modellschätzung bleibt über `estimated_fields` markiert. Syntax/Diff werden vor dem Commit geprüft; kein Test, Build oder Deploy.

---

## 2026-11-07 — Smart Journal: vier Tages-Deposits

- Smart-Log-Prompt und Response-Validierung um vier evidenzgebundene
  Freitext-Deposits ergänzt. Fehlende Bereiche bleiben leer; der Client darf
  sie vor dem Speichern ergänzen. Bestehende Responses ohne dieses Feld
  bleiben kompatibel.
- Keine zusätzlichen Modellaufrufe; die Deposits werden mit der vorhandenen
  Tagesanalyse erzeugt. Tests wurden nicht ausgeführt.
## 2026-11-07 — Smart-Log-Tokenverbrauch pro Provider-Request erfassen

`functions/journal/smart-log.js` speichert jetzt Gemini-Modell und `usageMetadata` getrennt vom Nutzerergebnis auf dem serverseitigen Request-Datensatz: Prompt-, Candidate-, Gesamt-, Cache-, Thinking- und Tool-Prompt-Tokens sowie den gemeldeten Service-Tier. Fehlt die Usage-Antwort, wird das als nicht verfügbar markiert; bei einem unbekannten/abgebrochenen Ergebnis wird vorhandene Usage ebenfalls im gesperrten Request erhalten. Kein zusätzlicher Modellaufruf, keine Änderung an Kontingent- oder Antwortformat und kein Deploy. Die echte Abrechnung bleibt offen, bis Tarif und Cloud-Billing gegengeprüft sind. Keine Tests ausgeführt.

---
## 2026-11-07 — System-Tracker aus Habit-Push-Erinnerungen ausgeschlossen

`functions/fitness/index.js:getOpenHabitsToday` berücksichtigt jetzt nur offene, aktive, sichtbare User-Habits. Versteckte bzw. mit `systemTracker` markierte Spiegel-Einträge aus Fitness, Fuel und Relax erzeugen keine Habit-Erinnerungen. Syntax geprüft, keine Tests ausgeführt; Function wurde nicht deployt. Emulator-/Functionstest und Owner-Release-Gate bleiben offen.

---

## 2026-11-09 — anatomy-kb nach shared Backend
- SOT: `fitness/anatomy-kb/` (nicht coach-dev).
- Symlinks: coach-dev + fitness-dev → hierher; systemd PYTHONPATH + `bin/anatomy-agent`.
