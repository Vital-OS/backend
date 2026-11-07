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
