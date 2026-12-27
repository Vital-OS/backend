# Fuel als eigener, lazy gestarteter Dienst

- `fuel-api.socket` lauscht auf 127.0.0.1:9151 und startet `fuel-api.service` bei der ersten Anfrage.
- `fuel-api.service` beendet sich nach `FUEL_IDLE_SECONDS` (900) ohne Anfrage, sofern der Firestore-Ausgang leer ist.
  Limits: MemoryHigh 384M, MemoryMax 512M, CPUQuota 60 %, TasksMax 100.
- `coach-api.service.d/fuel-worker.conf` setzt `COACH_BACKENDS_FILE`; `coach-backends.json` trägt `fuel` als Worker ein,
  die coach-api lädt die Fuel-API dann nicht mehr in-process, sondern reicht /api/fuel, /fuel-api, /nutrition, /supplements weiter.

Installation: Dateien nach `~/.config/systemd/user/` (coach-backends.json nach `~/.config/coach/`), dann
`systemctl --user daemon-reload && systemctl --user enable --now fuel-api.socket`.
