- [ ] Fiber-Tendenz: Branch `vibe/fiber-tendency` (fuel/src/shared/config/dach.mjs um fiber_g, 30 g/Tag D-A-CH-Richtwert) wartet auf Parent-Push/PR gegen main — gehört zusammen mit fuel-dev `vibe/fiber-tendency` (App-Pfad) und coach-dev `vibe/fiber-backend` (Python-CLI-Gemini); alle drei im Handoff /tmp/fiber-tendency-handoff.md.
- [ ] Emulator-Gruennachweis: analyzeSmartLog Ende gruen (Deploy 5f2f694 live seit 2026-11-08T21:17Z; Git/Deploy-Lane = Betta, Owner 2026-11-09)
- [x] Deploy-Gate: nicht mehr CEO-Einzelticket — Betta uebernimmt Functions-Deploy/Push (Alpha baut nur)
- [ ] Übungserkennung im Emulator mit Freitext-Fällen abnehmen: nur genannte
  Übungen/Sätze übernehmen, Vorschau bearbeiten, gespeicherte Fitness-Session
  im Fitness-Modul wieder öffnen. Keine Tests, kein Build oder Deploy wurden
  für die Implementierung ausgeführt.
# NEXT.md

- [x] Fix `5f2f694` (Smart-Log fail-closed + Lock-Freigabe) deployen: Owner-Gate — deployed 2026-11-08 vitalos-prod
  beim CEO/Owner, Deploy von ALPHA nie. Erst nach Deploy ist der Emulator-Lauf
  (z. B. 13:00) ein Beleg-Kandidat.
- [ ] Alt-Lock des Emulator-Testkontos aufräumen: Request `locked` (failure
  `provider_result_unknown`) + `reserved=1` im Tages-Kontingent 2026-11-08
  (Wien) blockieren heute jede Analyse desselben Kontos (fail-closed mit
  `smart_log_daily_quota_reached`, belegt aber nicht den Fix). Firestore-Cleanup
  = Schreibzugriff auf Produktivdaten → CEO/Owner-Entscheidung; alternativ
  Tagesrollover abwarten. Neuer Code wirkt nur für künftige Requests.
- [ ] Testfile `tests/journal/smart-log-functions.test.mjs` hängt noch dem
  Wochen-Modell an (9 Vorbestand-Failures, Code bereits Tagesbudget) und prüft
  weder Lock-Freigabe noch Fehler-Mapping; Testumstellung bleibt offen
  (Backend-Tests laut AGENTS.md vom Owner ausgenommen).

- [ ] Smart-Log-Makro-Schätzungen im freigegebenen Emulator mit drei Fällen
  abnehmen: explizite Menge, eindeutiges Einzel-Lebensmittel ohne Menge,
  vages Mischgericht. Werte aus dem Nutzertext müssen unverändert bleiben;
  Modellschätzungen müssen markiert sein und ihre Portionsannahme in der
  editierbaren Notiz zeigen. Änderungen erst nach Bestätigung speichern.
- [ ] `getOpenHabitsToday` gegen eine freigegebene Functionstestumgebung prüfen:
  sichtbare aktive User-Habits dürfen Reminder auslösen; gelöschte, versteckte
  und `systemTracker`-Habits dürfen es nicht. Kein Produktiv-Deploy ohne
  Owner-Release-Gate.
- [ ] Verifiziere `providerUsage` (Prompt-, Candidate-, Total-, Cache-,
  Thinking- und Tool-Prompt-Tokens) gegen eine echte Gemini-Response in einer
  freigegebenen Umgebung. Im Firestore-Request-Datensatz bleiben Modell und
  Provider-Metadaten auch bei ungültiger/abgebrochener Antwort erhalten, wenn
  Gemini eine Usage-Response geliefert hat.
- [ ] Abrechnungsart des aktiven API-Projekts und reale Analysekosten gegen
  Google-Cloud-Abrechnung abgleichen. Die veröffentlichte Standard-Preisangabe
  allein belegt weder den aktivierten Tarif noch die tatsächliche Rechnung.
  Kein Produktiv-Deploy ohne Owner-Release-Gate.

## Clarity Switch — Folgearbeiten 2026-11-28

- [ ] Neun alte Wochen-Quota-Fixtures gegen die aktuelle Tages-Policy erneuern; Baseline und Details in CLARITY-SWITCH.md. Keine implizite Änderung von Limit/Preis oder Entitlements.
- [ ] Mehrstufige Clarity-Reflexion, Kontext und gemeinsames Tagesbudget fachlich abstimmen; danach echter Modell-/Produkt-Test mit geeignetem Testkonto.

## Shared-SOT `fuel/src/shared` — offen 2026-12-18

- [ ] Sicherungsordner `fuel/_stubs-from-fuel-dev-shared/` ist untracked und nicht committet. Owner entscheidet, ob er gelöscht oder committet wird; nicht eigenständig entfernen.
- [ ] `fuel/src/shared/` ist SOT, existiert aber jetzt als Kopie außerhalb dieses Repos ohne Sync-Mechanismus. Änderungen an der SOT müssen dorthin nachgezogen werden, sonst driften die Stände auseinander.

## Clarity-Agent Smart-Log — offen 2026-11-29

- [ ] Clarity-Prompt (`9dfb7ce`, Backend-`dev`) ist nicht deployt und wirkt nirgends. Live-Gang (nur `analyzeSmartLog` → vitalos-prod) braucht das OK des Owners; der Owner hat die Änderungen liegen lassen, aber keinen Deploy freigegeben. Vorher eine echte Modellantwort mit synthetischem Testtext prüfen.
- [ ] `daily_deposits` (Body/Business/Balance/Being je ein Satz, seit `361665d` 2026-11-07) ist laut Owner eine Fehlinterpretation: 4B gehört zu Operate, Habits erkennt `habits_done` schon. Rückbau oder Beibehalten ist noch nicht entschieden. Nicht ungefragt umbauen.

## Node-Ordner-Umbau — offen 2026-12-23

- [ ] Branch `chore/node-ordner` (Commit `af395b6`) ist nur lokal: Push, PR und Merge nach `main` stehen aus.
- [ ] Die geänderten systemd-User-Units `aos-fuel-dev.service` und `tc-cors-proxy.service` (neue Pfade unter `~/.local/backend/node/`) wurden nur per `daemon-reload` geladen, nicht neu gestartet oder gegen die laufenden Dienste geprüft. Weitere Verweise auf alte Pfade (`~/dev/backend`) in Units oder Skripten außerhalb des Repos sind nicht systematisch durchsucht.
- [ ] Firebase-Deploy mit dem neuen `source` (`node/functions/*`) und `pnpm install` gegen das angepasste Lockfile sind nicht ausprobiert (Deploy-Lane liegt bei Betta).
- [ ] Python-Domänen (`fuel`, `fitness`, …) aus `coach-dev/backend/` hierher zu ziehen ist nur als Ziel in der README festgehalten, nicht umgesetzt.
- [ ] `node/fuel/_stubs-from-fuel-dev-shared/` ist weiter untracked (bewusst nicht im Commit).
