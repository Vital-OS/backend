# Smart-Log — was es tatsächlich tut (Analyse 2026-11-29)

Quelle: `functions/journal/smart-log.js` (334 Zeilen), Exporte in
`functions/journal/index.js`, Aufrufer `~/dev/journal-dev/src/lib/smartJournalLogger.js`,
Übernahme `~/dev/journal-dev/src/lib/smartJournalApplyCore.js`. Einziger Client ist
Journal v2 (Smart Logger im Raster-Journal); keine andere App ruft die Function auf.

Owner 2026-11-29: Journal v2 (und damit der Smart-Log) hat mit dem übrigen
App-Komplex nichts zu tun; in vitalos fließt nur Journal v1 ein.

## Die eigentlichen Funktionen

| # | Funktion | Wo | Gehört zu |
|---|---|---|---|
| 1 | **Tracker-Extraktion** aus Freitext: Mahlzeiten mit Makros (Schätzungen markiert), Wasser, erledigte Habits (nur exakte Namen), Fitness-Sessions mit Übungen/Sätzen, Relax-Sessions, Zukunfts-Termine (planner_tasks) | `promptFor` + `validateResult` | Kern, editionsunabhängig |
| 2 | **Journal-Zusammenfassung** (`journal_entry`), Originaltext bleibt separat erhalten | `promptFor` | Kern |
| 3 | **Clarity-Spiegelung** Truth/Light/The Way + eine Frage (`framework: "clarity-switch-v1"`) | `promptFor`, Schema in `validateResult` | **Observe** |
| 4 | **Tages-Deposits** Body/Business/Balance/Being (`daily_deposits`) — Standard, sobald kein Framework gesendet wird | `promptFor`, `validateResult` | **Operate** (AlphaOS) |
| 5 | **Tageskontingent**: Observe `observeDailyLimit` (Standard 1), Operate über `smartLoggingEntitlements.dailyLimit`; Zählung je Kalendertag Wien, Kanal-Attribution `byChannel.smartLog` | `quotaPolicy`, `analyze`, `getQuotaStatus` | Infrastruktur |
| 6 | **Idempotenz/Abrechnungsschutz**: Request-ID + Fingerprint, Cache erfolgreicher Ergebnisse, Sperre bei unbekanntem Provider-Ausgang (keine Doppelabrechnung) | `analyze` | Infrastruktur |
| 7 | **Kontoschutz**: `expected_uid` muss der angemeldete Nutzer sein | `assertExpectedUid` | Infrastruktur |
| 8 | **Kostenmessung**: Gemini-Token-Usage je Request | `providerUsageFrom` | Infrastruktur |

Die Übernahme ins System (Firestore/Kalender) macht nicht die Function, sondern das
Frontend nach Bestätigung: Fuel-Tageslog, Fitness-, Relax-Sessions, Habit-Records,
Google Kalender; Clarity und Deposits landen am Journaleintrag (`smartLog.applied`).

## Herkunft der vier Domains

Der Smart-Log war ein reiner Tracker-Extraktor (Funktionen 1, 2, 5–8). Die Deposits
kamen am 2026-11-07 hinzu (`361665d`, Frontend `b33f924`), einen Tag nach der
Scope-Entscheidung „4B ist das v1-Strukturmodell" für Observe
(`~/vitalos/prod/docs/SCOPE-OBSERVE-V1.md`, 2026-11-06). Owner 2026-11-29: Body/
Business/Balance/Being gehören zu Operate, nicht zu Observe; vor Operate hatten sie
mit dem App-Komplex nichts zu tun. Seit 2026-11-28 bekommt Observe Clarity statt
Deposits.

## Fehlkonstruktionen

1. **Domains sind der Standard, nicht die Ausnahme.** Ohne `framework` gibt es immer
   Deposits — für die private Shell (`core`), die Standalone-App vos-journal und
   Operate gleichermaßen. Richtig wäre: Deposits nur, wenn Operate es anfordert;
   ohne Framework nur Tracker-Extraktion.
2. **Der Client wählt das Framework, der Server das Tier.** Ob Clarity oder Deposits
   läuft, entscheidet ein UI-Flag (`claritySwitch` ← Produkt-Edition `observe`); das
   Tier (observe/operate) prüft der Server nur fürs Kontingent. Beides kann
   auseinanderlaufen (Observe-Tier bekommt Deposits, Operate-Konto in der
   Observe-Edition bekommt Clarity).
3. **Clarity ist an einen Tracker-Extraktor angeflanscht.** Der Prompt beginnt mit
   „Du extrahierst strukturierte Tracker-Daten" und fordert auch im Clarity-Modus
   alle Tracker-Felder an; das Frontend verwirft sie danach ohne Opt-in
   (`clarityJournalOnly`). Kosten und Modellfokus gehen in die Extraktion statt in
   die Spiegelung.
4. **Ein Modellaufruf für zwei Aufgaben.** Strukturierte Extraktion (Temperatur 0.1,
   exakte Zahlen) und Reflexion im Coach-Stil teilen sich Prompt und Antwort.
5. **`journal_entry` ist immer eine deutsche Zusammenfassung**, auch wenn die
   Reflexion englische Buchfragen nutzt.

## Was solide ist

Funktionen 1, 2 und 5–8: Schema-Validierung, Kontingent, Idempotenz, Sperre bei
unbekanntem Ausgang, Kontowechsel-Schutz und Usage-Messung sind sauber und getestet.
Eine Neufassung betrifft nur die Frage, *welche Reflexion* (keine / Clarity /
Deposits) für *wen* läuft.

## Nicht entschieden (Owner)

- Deposits ganz aus dem Standard nehmen und nur für Operate anbieten?
- Reflexion vom Tier (Server) statt vom UI-Flag abhängig machen?
- Clarity vom Tracker-Teil trennen (eigener Prompt bzw. Aufruf)?
