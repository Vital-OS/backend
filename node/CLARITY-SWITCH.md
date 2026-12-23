# Clarity Switch — Backendvertrag und Handoff

Stand: 2026-11-28. Implementiert in 5612446 auf dev, gezielt als
analyzeSmartLog nach vitalos-prod veröffentlicht. Dieser Stand ist kein Nachweis
eines echten angemeldeten Modell-/Browserlaufs.

## Zuständigkeit

Die serverseitige Analyse gehört nach functions/journal/smart-log.js.
Journal-Frontend: ~/dev/journal-dev. Produktzuordnung und Entry:
~/vitalos/prod. Es gibt keinen zweiten Prompt im Produkt-Shell-Frontend.

Owner-Entscheidung: Observe verwendet Clarity Switch; Operate bleibt der
strukturierte AlphaOS-Zweig. Die UI-Auswahl selbst vergibt keine KI-Rechte.

Ausführlicher Gesamtbericht:
~/vitalos/docs/ARBEITSSTAND-2026-11-28.md.

## Protokoll

analyzeSmartLog akzeptiert zusätzlich optional:

    framework: "clarity-switch-v1"

Anfragen ohne dieses Feld behalten das bestehende Antwortschema mit
daily_deposits. Andere Framework-Namen werden abgewiesen.

Eine Clarity-Antwort enthält stattdessen:

    clarity: {
      truth: "...",
      light: "...",
      way: "...",
      question: "..."
    }

Alle vier Felder sind Strings mit maximal 500 Zeichen. Nicht bekannte Inhalte
dürfen leer sein. Unbekannte Zusatzfelder und falsche Typen werden verworfen.
Originaltext, Request-ID und Quelltags werden weiterhin aus der validierten
Eingabe ergänzt. Die bestehenden Tracker-Felder bleiben separate Daten.

Der Fingerprint berücksichtigt das Framework. Deshalb kann ein Ergebnis aus
dem alten Modus nicht stillschweigend einen neuen Clarity-Request erfüllen.
Das Frontend verwendet zusätzlich einen getrennten Request-ID-Storage-Key.

## Promptabsicht

- Truth: ausdrücklich berichtete Geschichte/Situation spiegeln; Beobachtung
  von Interpretation unterscheiden, keine ungeprüfte Wahrheitsbewertung.
- Light: ausdrücklich genannte Gefühle/Bedürfnisse spiegeln; fehlende innere
  Zustände unbekannt lassen, keine Diagnosen.
- The Way: höchstens ein kleiner nächster Schritt, alternativ ein klar als
  Vorschlag gekennzeichneter Schritt oder leer.
- Question: höchstens eine konkrete hilfreiche Vertiefungsfrage, sonst leer.
- Gefühle sind kein Wahrheitsbeweis. Keine religiöse Deutung ohne Wunsch.
- Als Clarity-Frage markierte Textteile sind keine Nutzerabsichten.

Ein Vorschlag ist kein Beleg für erledigtes Training, eine erledigte Gewohnheit
oder einen bestätigten Termin. Der Prompt verbietet eine entsprechende
Übertragung in die Tracker-Arrays. Das Frontend übernimmt Tracker zusätzlich
nur nach ausdrücklich gesetztem Opt-in.

Wichtig: Die Schema-Prüfung beweist Typen und Grenzen, nicht die semantische
Richtigkeit einer Modellantwort. Inhaltsqualität muss im echten Lauf mit
geeigneten synthetischen Prüffällen abgenommen werden.

- 2026-11-29: question folgt den zwölf Switch-Fragen (Säule für Säule);
  vom Nutzer gewählte Zeilen „Leitfrage: …“ (Journal-Observe) werden nicht
  gespiegelt, nur die Antwort darunter.

- 2026-11-29 (Owner: Observe = Clarity, Body/Business/Balance/Being = Operate):
  Der Agent arbeitet wie der Clarity Coach GPT („Mirror, don't muddle“). Die
  eine Frage kommt im englischen Buchoriginal aus dem Stack, der zum Auslöser
  passt (Transformational Brainstorm Checklist: Clear the Rage, Clear/Shift/
  Lift the Story, Reveal the Light, Clearly Happy), sonst aus den zwölf
  Switch-Fragen. The Way möglichst als Verpflichtung für 48 Stunden. Kein
  Dialog über mehrere Runden (Tagesbudget unverändert).

## Quelle und Adaption

Elliott Hulse, The Clarity Switch, Kapitel 5 (Truth, Light, The Way), und
Clarity Coach GPT. Lokale PDFs: ~/Dokumente/Clarity_Switch/.
Die App verwendet eigene knappe Reflexionsprompts; die Bücher wurden nicht
als neue Produktdateien kopiert. Der spirituelle Inhalt wird nicht als
automatische Bewertung eines Nutzerzustands implementiert.

## Kontingente und Kontogrenzen

Authentifizierung, expected_uid, Nutzergrenzen, Reservation und Replay bleiben
Teil des vorhandenen Analysewegs. Es wurde kein zusätzlicher kostenloser
Dialogkanal geschaffen und kein Entitlement vergeben.

Aktuelle Policy: tägliches Budget. Observe verwendet observeDailyLimit
(Standard 1); ein aktives Operate-Entitlement braucht ein gültiges dailyLimit.
Eine erneute Analyse nach einer Vertiefungsfrage zählt gegen dieses Budget.
Die Frage, wie viele Dialogrunden das Produkt anbieten soll, ist noch offen.

## Prüfungen

Neue Suite:

    node --test tests/journal/clarity-switch.test.mjs

Zwei Tests bestehen: gültiger neuer Vertrag/Promptgrenzen und Legacy-/Fehlerfälle.
Zusätzlich wurde die alte smart-log-functions.test.mjs auf Baseline f6f715c und
mit der Änderung ausgeführt: dieselben neun Fehler in veralteten Wochen-Quota-
Erwartungen. Keine neue Quota-Regression wurde daraus abgeleitet; die roten
Alt-Fixtures sind weiterhin echte offene Wartungsarbeit.

Lokale Belege dieser Session:

- /tmp/clarity-backend-baseline.log
- /tmp/clarity-backend-tests.log
- /tmp/clarity-functions-deploy.log

/tmp ist kein dauerhaftes Releasearchiv.

## Veröffentlichung und Konfiguration

Verwendet wurde ausschließlich firebase.product.json, Projekt vitalos-prod
und der Selektor functions:journal:analyzeSmartLog. Kein pauschaler Functions-
Deploy und kein Deploy in das private Firebase-Projekt.

Der vorhandene Guard scripts/check-product-functions.mjs bestand.
Der Deploy meldete die erfolgreiche Aktualisierung von analyzeSmartLog in
europe-west1. Als nichtinteraktiv benötigter Parameter fehlte zunächst
GOOGLE_OAUTH_CLIENT_ID. Derselbe Wert wurde aus der bereits laufenden
Produktfunktion übernommen und im ignorierten Environment-Pfad
functions/journal/.env.vitalos-prod bereitgestellt. Kein neuer OAuth-Client
oder neues Secret wurde angelegt. Konfigurationswerte hier niemals abdrucken.

## Nächste Arbeiten

1. Mit geeignetem Testkonto tatsächliche Modellantwort und Speicherweg prüfen;
   keine echten privaten Nutzerjournale als beliebige Testdaten verwenden.
2. Tages-Quota-Fixtures aktualisieren: Zeitzone, Reservation, Entitlements,
   Wiederholung, unbekanntes Providerergebnis und Kanalattribution.
3. Mehrstufigen Clarity-Dialog mit Produktbudget und Kontextstrategie abstimmen.
4. Backend-Revision, Frontend-Protokoll und Produktrelease künftig gemeinsam
   in einem Release-Nachweis ablegen.

Ein neuer Code-/Dokumentationsstand ist keine pauschale Freigabe für den nächsten
Functions-Deploy. Aktuelle Repo- und Owner-Aufträge bleiben maßgeblich.
