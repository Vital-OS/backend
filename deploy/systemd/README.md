# Fuel und Relax als eigene, lazy gestartete Dienste

- `fuel-api.socket` lauscht auf 127.0.0.1:9151 und startet `fuel-api.service` bei der ersten Anfrage.
- `fuel-api.service` beendet sich nach `FUEL_IDLE_SECONDS` (900) ohne Anfrage, sofern der Firestore-Ausgang leer ist.
  Limits: MemoryHigh 384M, MemoryMax 512M, CPUQuota 60 %, TasksMax 100.
- `coach-api.service.d/fuel-worker.conf` setzt `COACH_BACKENDS_FILE`; `coach-backends.json` trägt `fuel` als Worker ein,
  die coach-api lädt die Fuel-API dann nicht mehr in-process, sondern reicht /api/fuel, /fuel-api, /nutrition, /supplements weiter.

Installation: Dateien nach `~/.config/systemd/user/` (coach-backends.json nach `~/.config/coach/`), dann
`systemctl --user daemon-reload && systemctl --user enable --now fuel-api.socket`.

## Relax
`relax-api.socket` (127.0.0.1:9152) startet `relax-api.service` (`relax_worker.py` lädt die Relax-App aus `~/.local/relax-dev/server.py`,
Leerlauf-Ende nach `RELAX_IDLE_SECONDS`, Limits MemoryMax 256M / CPUQuota 40 %). In `coach-backends.json` als `relax` eingetragen.

## Stolperstein
In `~/.local/coach-dev` ist `modules/backend` ein **Symlink** auf `~/.local/backend`. Ein `git merge`/`pull` dort, der den Gitlink
ändert, ersetzt ihn durch ein leeres Verzeichnis (coach-api startet dann nicht: `No module named 'video_api'`).
Reparatur: `rmdir modules/backend && ln -s ../../backend modules/backend`. Das Bump-Skript arbeitet deshalb in einem Wegwerf-Worktree.
