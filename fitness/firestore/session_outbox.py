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


def _key(uid: str, doc_id: str, coll: str = "sessions") -> str:
    # Sessions behalten das alte Schlüsselformat (uid/doc), andere Sammlungen: uid/<coll>/doc.
    return f"{uid}/{doc_id}" if coll == "sessions" else f"{uid}/{coll}/{doc_id}"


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


def enqueue(uid: str, doc_id: str, op: str, session: dict | None = None, coll: str = "sessions") -> str:
    """Merkt die Änderung vor; ersetzt einen älteren Eintrag derselben Doc-ID. Rückgabe: Marke.
    `session` ist der Dokumentinhalt (bei op=set), `coll` die Unterkollektion unter fitness/<uid>/."""
    stamp = datetime.now(timezone.utc).isoformat()
    with _lock:
        ops = _load()
        ops[_key(uid, doc_id, coll)] = {"op": op, "t": stamp, "uid": uid, "coll": coll, "doc": doc_id,
                                        "session": session if op in ("set", "merge") else None}
        _save(ops)
    return stamp


def done(uid: str, doc_id: str, stamp: str, coll: str = "sessions") -> None:
    """Entfernt den Eintrag nur, wenn er noch derselbe ist (zwischenzeitlich neuere Änderung bleibt)."""
    with _lock:
        ops = _load()
        entry = ops.get(_key(uid, doc_id, coll))
        if entry and entry.get("t") == stamp:
            del ops[_key(uid, doc_id, coll)]
            _save(ops)


def pending(uid: str, doc_id: str, coll: str = "sessions") -> str | None:
    """'set' | 'merge' | 'delete' | None — offene Änderung für diese Doc-ID."""
    with _lock:
        entry = _load().get(_key(uid, doc_id, coll))
    return entry["op"] if entry else None


def status() -> dict:
    with _lock:
        ops = _load()
    return {"open": len(ops), "items": [{"id": k, "op": v["op"], "t": v["t"]} for k, v in ops.items()][:20]}


_send_lock = threading.Lock()


def send(uid: str, doc_id: str, coll: str = "sessions", db=None) -> bool:
    """Sendet den NEUESTEN vorgemerkten Stand dieses Dokuments (serialisiert). Zwei gleichzeitige
    Spiegelungen desselben Dokuments konnten sich sonst überholen (älterer Stand zuletzt) —
    jetzt sendet jeder Aufruf, was zum Zeitpunkt des Sendens im Ausgang steht. Wirft bei Fehler;
    der Eintrag bleibt dann offen. True = es gab etwas zu senden."""
    with _send_lock:
        with _lock:
            entry = _load().get(_key(uid, doc_id, coll))
        if not entry:
            return False  # inzwischen von einem neueren Aufruf erledigt
        if db is None:
            from ._db import get_db
            db = get_db()
        ref = db.collection("fitness").document(uid).collection(coll).document(doc_id)
        if entry["op"] == "delete":
            ref.delete(timeout=PUSH_TIMEOUT)
        elif entry["op"] == "merge":
            ref.set(entry["session"], merge=True, timeout=PUSH_TIMEOUT)
        else:
            ref.set(entry["session"], timeout=PUSH_TIMEOUT)
        done(uid, doc_id, entry["t"], coll)
        return True


def flush() -> int:
    """Versucht alle offenen Einträge; Rückgabe: Anzahl geschafft."""
    from ._db import get_db

    with _lock:
        ops = _load()
    if not ops:
        return 0
    try:
        db = get_db()
    except Exception as exc:
        logger.warning(f"session-outbox: kein Firestore-Zugriff ({exc})")
        return 0
    ok = 0
    for key, entry in ops.items():
        if "uid" in entry:
            uid, doc_id, coll = entry["uid"], entry["doc"], entry.get("coll", "sessions")
        else:  # Altformat (nur Sessions)
            uid, doc_id = key.split("/", 1)
            coll = "sessions"
        try:
            if send(uid, doc_id, coll, db):
                ok += 1
                logger.info(f"session-outbox: {entry['op']} {key} nach Firestore nachgetragen")
        except Exception as exc:
            logger.warning(f"session-outbox: {entry['op']} {key} weiter offen ({exc})")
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
