- [ ] Übungserkennung im Emulator mit Freitext-Fällen abnehmen: nur genannte
  Übungen/Sätze übernehmen, Vorschau bearbeiten, gespeicherte Fitness-Session
  im Fitness-Modul wieder öffnen. Keine Tests, kein Build oder Deploy wurden
  für die Implementierung ausgeführt.
# NEXT.md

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
