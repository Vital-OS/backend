"""Ausgang + Friedhof für Session-Spiegelung nach Firestore.

Bisher waren mirror_session()/mirror_session_delete() Feuer-und-vergessen: war Firestore beim
Speichern/Löschen nicht erreichbar (WLAN weg), ging die Änderung verloren — und beim nächsten
Listener-Start kam ein gelöschter Tag aus Firestore zurück (ADDED ohne lokale Datei).

Hier landet jede Änderung zuerst dauerhaft im Ausgang (Datei), wird dann versucht und erst nach
Erfolg entfernt. Ein Hintergrund-Thread versucht Offenes erneut. Solange ein Eintrag offen ist
(`pending`), überschreibt on_session() lokal nichts aus Firestore (offene Löschung = Friedhof,
offener Push = lokaler Stand gewinnt).
"""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

_STATE = Path.home() / ".aos" / "fitness" / "agent-state" / "session-outbox.json"
_lock = threading.Lock()
_started = False
FLUSH_EVERY = 60
PUSH_TIMEOUT = 15


def _key(uid: str, doc_id: str) -> str:
    return f"{uid}/{doc_id}"


def _load() -> dict:
    try:
        return json.loads(_STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(ops: dict) -> None:
    _STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = _STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(ops, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_STATE)


def enqueue(uid: str, doc_id: str, op: str, session: dict | None = None) -> str:
    """Merkt die Änderung vor; ersetzt einen älteren Eintrag derselben Doc-ID. Rückgabe: Marke."""
    stamp = datetime.now(timezone.utc).isoformat()
    with _lock:
        ops = _load()
        ops[_key(uid, doc_id)] = {"op": op, "t": stamp, "session": session if op == "set" else None}
        _save(ops)
    return stamp


def done(uid: str, doc_id: str, stamp: str) -> None:
    """Entfernt den Eintrag nur, wenn er noch derselbe ist (zwischenzeitlich neuere Änderung bleibt)."""
    with _lock:
        ops = _load()
        entry = ops.get(_key(uid, doc_id))
        if entry and entry.get("t") == stamp:
            del ops[_key(uid, doc_id)]
            _save(ops)


def pending(uid: str, doc_id: str) -> str | None:
    """'set' | 'delete' | None — offene Änderung für diese Doc-ID."""
    with _lock:
        entry = _load().get(_key(uid, doc_id))
    return entry["op"] if entry else None


def status() -> dict:
    with _lock:
        ops = _load()
    return {"open": len(ops), "items": [{"id": k, "op": v["op"], "t": v["t"]} for k, v in ops.items()][:20]}


def flush() -> int:
    """Versucht alle offenen Einträge; Rückgabe: Anzahl geschafft."""
    from ._db import get_db

    with _lock:
        ops = _load()
    if not ops:
        return 0
    ok = 0
    try:
        db = get_db()
    except Exception as exc:
        logger.warning(f"session-outbox: kein Firestore-Zugriff ({exc})")
        return 0
    for key, entry in ops.items():
        uid, doc_id = key.split("/", 1)
        ref = db.collection("fitness").document(uid).collection("sessions").document(doc_id)
        try:
            if entry["op"] == "delete":
                ref.delete(timeout=PUSH_TIMEOUT)
            else:
                ref.set(entry["session"], timeout=PUSH_TIMEOUT)
        except Exception as exc:
            logger.warning(f"session-outbox: {entry['op']} {key} weiter offen ({exc})")
            continue
        done(uid, doc_id, entry["t"])
        ok += 1
        logger.info(f"session-outbox: {entry['op']} {key} nach Firestore nachgetragen")
    return ok


def start() -> None:
    """Hintergrund-Thread, der Offenes regelmäßig erneut versucht (einmal pro Prozess)."""
    global _started
    if _started:
        return
    _started = True

    def loop() -> None:
        while True:
            time.sleep(FLUSH_EVERY)
            try:
                flush()
            except Exception as exc:  # nie den Thread beenden
                logger.warning(f"session-outbox: Fehler im Durchlauf ({exc})")

    threading.Thread(target=loop, name="fitness-session-outbox", daemon=True).start()
    logger.info("session-outbox: Wiederholung offener Spiegelungen aktiv (alle 60 s)")
