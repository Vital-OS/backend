## 2026-11-07 — Smart Journal: vier Tages-Deposits

- Smart-Log-Prompt und Response-Validierung um vier evidenzgebundene
  Freitext-Deposits ergänzt. Fehlende Bereiche bleiben leer; der Client darf
  sie vor dem Speichern ergänzen. Bestehende Responses ohne dieses Feld
  bleiben kompatibel.
- Keine zusätzlichen Modellaufrufe; die Deposits werden mit der vorhandenen
  Tagesanalyse erzeugt. Tests wurden nicht ausgeführt.
