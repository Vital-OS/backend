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
