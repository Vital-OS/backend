"""Relax-API als eigener, lazy gestarteter Dienst (vorher in-process in der coach-api).

Lädt dieselbe FastAPI-App wie relax_api.load_relax_app() und ergänzt das Leerlauf-Ende.
Start: python3 -m uvicorn relax_worker:app --fd 3   (siehe deploy/systemd/relax-api.*)
"""
import os

import idle_exit
from relax_api import load_relax_app

app = load_relax_app()
if app is None:
    raise RuntimeError("Relax-App nicht gefunden (COACH_RELAX_API_FILE / ~/.local/relax-dev/server.py)")
idle_exit.install(app, idle_seconds=int(os.environ.get("RELAX_IDLE_SECONDS", "900")))
