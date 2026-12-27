"""Firestore-Spiegel für die Fuel-API (coach-api als Offline-Fallback).

Firestore ist die erste Wahl, die API-Datenbank (daily_journals) der lokale Fallback. Dieses Modul hält beide
im Gleichlauf, ohne dass jeder Endpunkt davon wissen muss:

- Ausgang (Outbox): Jede committete Änderung an einem DailyJournal merkt den Tag vor. Ein Hintergrund-Thread
  schreibt vorgemerkte Tage nach Firestore, sobald Netz da ist; schlägt das fehl, bleibt der Tag vorgemerkt.
- Friedhof (graveyard): Gelöschte Mahlzeiten-/Einnahme-IDs werden festgehalten (Differenz zum zuletzt bekannten
  Stand), damit ein Pull sie nicht wieder auferstehen lässt und der Push sie in Firestore entfernt.
- Pull: holt periodisch die letzten Tage aus Firestore in die API-Datenbank (nur Tage ohne offene Änderungen).

Zustand: ~/.aos/fuel/nutrition/mirror-state.json. Aktiv nur mit FUEL_CLOUD_UID (Firestore-UID des Besitzers).
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.orm.attributes import flag_modified

logger = logging.getLogger("uvicorn.error")

UID = os.getenv("FUEL_CLOUD_UID", "").strip()
STATE_PATH = Path(os.getenv("AOS_FUEL_DATA_DIR", Path.home() / ".aos" / "fuel")).expanduser() / "nutrition" / "mirror-state.json"
PULL_DAYS = int(os.getenv("FUEL_MIRROR_PULL_DAYS", "7"))
LOOP_SECONDS = 60
PULL_EVERY = 600

_lock = threading.RLock()
_started = False
_events: list[dict] = []   # jüngste zuerst, max. 60


def _event(kind: str, msg: str) -> None:
    with _lock:
        _events.insert(0, {"t": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "kind": kind, "msg": msg})
        del _events[60:]


_status = {"last_flush_at": None, "last_flush_error": None, "last_pull_at": None, "last_pull_error": None, "last_pull_count": 0}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _data_overview() -> dict:
    import re
    from fuel.db.database import SessionLocal, engine
    from fuel.db.models.catalog import MealCatalogItem, SupplementCatalogItem
    from fuel.db.models.fuel_doc import FuelDoc
    from fuel.db.models.journal import DailyJournal

    pat = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    today = date.today().isoformat()
    out: dict = {}
    with SessionLocal() as db:
        days = [(r.date, len(r.food_logs or []), r.water_ml or 0) for r in db.query(DailyJournal).all()]
        valid = sorted(d for d in days if pat.match(d[0]))
        out["days"] = len(valid)
        out["junk_days"] = [d[0] for d in days if not pat.match(d[0])][:12]
        out["first_day"] = valid[0][0] if valid else None
        out["last_day"] = max((d[0] for d in valid if d[0] <= today), default=None)
        t = next((d for d in valid if d[0] == today), None)
        out["today_meals"] = t[1] if t else 0
        out["today_water_ml"] = t[2] if t else 0
        out["future_days"] = [d[0] for d in valid if d[0] > today][:8]
        out["meal_catalog"] = db.query(MealCatalogItem).count()
        out["supplement_catalog"] = db.query(SupplementCatalogItem).count()
        out["docs"] = {c: db.query(FuelDoc).filter(FuelDoc.collection == c).count() for c in DOC_COLLECTIONS}
    try:
        path = Path(engine.url.database)
        out["db_path"] = str(path)
        out["db_mb"] = round(path.stat().st_size / 1_048_576, 1)
    except Exception:
        pass
    return out


def status() -> dict:
    """Zustand des Spiegels für den Dev-Tab."""
    with _lock:
        s = _state()
        return {
            "enabled": bool(UID) and _started,
            "uid": (UID[:6] + "…") if UID else None,
            "outbox": list(s["outbox"]),
            "known_days": len(s["known"]),
            "catalog": {k: len(v.get("known", [])) for k, v in s["cat"].items()},
            "docs": {k: len(v.get("known", [])) for k, v in s["docs"].items()},
            "graveyard_days": sum(1 for v in s["graveyard"].values() if v.get("meals") or v.get("intakes")),
            "events": list(_events[:25]),
            **_status,
        }


def overview() -> dict:
    return {**status(), "data": _data_overview()}


def sync_now(days: int = PULL_DAYS) -> dict:
    """Sofort abgleichen: Ausgang leeren, dann aus Firestore holen."""
    if not UID or not _started:
        return {"ok": False, "error": "Spiegel nicht aktiv (FUEL_CLOUD_UID fehlt)"}
    open_days = flush()
    pulled = extra = 0
    error = None
    if open_days == 0:
        try:
            pulled = pull_days(days)
            extra = pull_catalog("meal") + pull_catalog("supp") + pull_docs()
            _status.update(last_pull_at=_now_iso(), last_pull_error=None, last_pull_count=pulled + extra)
            _event("pull", f"Abgleich ({days} Tage): {pulled} Tage, {extra} Katalog-/Dokumenteinträge")
        except Exception as exc:
            error = str(exc)
            _status.update(last_pull_error=error)
            _event("fehler", f"Abgleich fehlgeschlagen: {error}")
    return {"ok": error is None, "open": open_days, "pulled_days": pulled, "pulled_other": extra, "error": error}


# ── Zustand ────────────────────────────────────────────────────────────────────

def _load() -> dict:
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        pass
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"mirror-state beschädigt: {STATE_PATH}") from exc
    return {}


def _save(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(STATE_PATH)


def _state() -> dict:
    s = _load()
    s.setdefault("outbox", [])          # Tage mit offenen lokalen Änderungen
    s.setdefault("known", {})           # date -> {"meals": [ids], "intakes": [ids]} zuletzt abgeglichen
    s.setdefault("graveyard", {})       # date -> {"meals": [ids], "intakes": [ids]}
    s.setdefault("cat", {})             # "meal"|"supp" -> {"known": [ids], "dead": [ids]}
    s.setdefault("docs", {})            # collection -> {"known": [ids], "dead": [ids]}
    return s


def queue(dates) -> None:
    if not UID:
        return
    with _lock:
        s = _state()
        for d in dates:
            if d and d not in s["outbox"]:
                s["outbox"].append(d)
        _save(s)


# ── Abbildung DailyJournal <-> Firestore ───────────────────────────────────────

def _intakes_of(journal) -> list[dict]:
    out = []
    for h in journal.habits or []:
        if isinstance(h, dict) and h.get("type") == "supplement":
            out.append({k: v for k, v in h.items() if k != "type"})
    return out


def _ids(items) -> list[str]:
    return [x["id"] for x in items or [] if isinstance(x, dict) and x.get("id")]


def _merge_by_id(primary: list[dict], secondary: list[dict], dead: set[str]) -> list[dict]:
    """primary gewinnt bei gleicher ID; Einträge aus dem Friedhof fallen weg."""
    seen: dict[str, dict] = {}
    order: list[str] = []
    for item in [*secondary, *primary]:
        i = item.get("id")
        if not i or i in dead:
            continue
        if i not in seen:
            order.append(i)
        seen[i] = item
    return [seen[i] for i in order]


def _micros_sum(meals: list[dict]) -> dict:
    totals: dict[str, float] = {}
    for m in meals:
        for k, v in (m.get("micros") or {}).items():
            if isinstance(v, (int, float)):
                totals[k] = totals.get(k, 0) + v
    return totals


def _clean(obj):
    """Firestore-Typen (DatetimeWithNanoseconds u. ä.) in JSON-taugliche Werte wandeln."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, datetime):
        return obj.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return obj


# ── Push ───────────────────────────────────────────────────────────────────────

def push_day(d: str) -> None:
    from fuel.db.database import SessionLocal
    from fuel.db.models.journal import DailyJournal
    from fuel.firestore import get_fs

    fs = get_fs()
    with SessionLocal() as db:
        journal = db.query(DailyJournal).filter(DailyJournal.date == d).first()
        local_meals = list(journal.food_logs or []) if journal else []
        local_intakes = _intakes_of(journal) if journal else []
        water = int(journal.water_ml or 0) if journal else 0

    with _lock:
        s = _state()
        known = s["known"].get(d, {"meals": [], "intakes": []})
        grave = s["graveyard"].setdefault(d, {"meals": [], "intakes": []})
        # Was seit dem letzten Abgleich lokal verschwunden ist, ist gelöscht.
        grave["meals"] = sorted(set(grave["meals"]) | (set(known["meals"]) - set(_ids(local_meals))))
        grave["intakes"] = sorted(set(grave["intakes"]) | (set(known["intakes"]) - set(_ids(local_intakes))))
        dead_m, dead_i = set(grave["meals"]), set(grave["intakes"])
        _save(s)

    n_ref = fs.collection("nutrition").document(UID).collection("logs").document(d)
    remote = n_ref.get()
    remote_meals = [m for m in ((remote.to_dict() or {}).get("meals") or [])] if remote.exists else []
    meals = _merge_by_id(local_meals, _clean(remote_meals), dead_m)
    payload = {"date": d, "meals": meals, "updated_at": datetime.now(timezone.utc)}
    if journal is not None:
        payload["water_ml"] = water
    n_ref.set(payload, merge=True)

    s_ref = fs.collection("supplements").document(UID).collection("logs").document(d)
    s_remote = s_ref.get()
    r_intakes = ((s_remote.to_dict() or {}).get("intakes") or []) if s_remote.exists else []
    intakes = _merge_by_id(local_intakes, _clean(r_intakes), dead_i)
    if local_intakes or dead_i or r_intakes:
        s_ref.set({"date": d, "intakes": intakes, "updated_at": datetime.now(timezone.utc)}, merge=True)

    with _lock:
        s = _state()
        s["known"][d] = {"meals": _ids(meals), "intakes": _ids(intakes)}
        _save(s)


def _push_entry(key: str) -> None:
    if key.startswith("catalog:"):
        push_catalog(key.split(":", 1)[1])
    elif key.startswith("doc:"):
        _, coll, doc_id = key.split(":", 2)
        push_doc(coll, doc_id)
    elif key.startswith("docdel:"):
        _, coll, doc_id = key.split(":", 2)
        delete_doc(coll, doc_id)
    else:
        push_day(key)


def flush() -> int:
    """Schreibt vorgemerkte Tage nach Firestore. Gibt die Zahl der noch offenen Tage zurück."""
    if not UID:
        return 0
    with _lock:
        pending = list(_state()["outbox"])
    for d in pending:
        try:
            _push_entry(d)
        except Exception as exc:  # kein Netz, Firestore nicht erreichbar, …
            logger.warning("fuel-mirror: Push %s fehlgeschlagen (bleibt vorgemerkt): %s", d, exc)
            _status.update(last_flush_error=f"{d}: {exc}")
            _event("fehler", f"Push {d} fehlgeschlagen: {exc}")
            break
        _status.update(last_flush_at=_now_iso(), last_flush_error=None)
        _event("push", f"{d} nach Firestore geschrieben")
        with _lock:
            s = _state()
            if d in s["outbox"]:
                s["outbox"].remove(d)
            _save(s)
    with _lock:
        return len(_state()["outbox"])


# ── Pull ───────────────────────────────────────────────────────────────────────

def pull_days(days: int = PULL_DAYS) -> int:
    from fuel.db.database import SessionLocal
    from fuel.db.models.journal import DailyJournal
    from fuel.firestore import get_fs

    fs = get_fs()
    changed = 0
    today = date.today()
    for offset in range(days):
        d = (today - timedelta(days=offset)).isoformat()
        with _lock:
            s = _state()
            if d in s["outbox"]:
                continue  # lokale Änderungen zuerst nach Firestore
            known = s["known"].get(d)
            grave = s["graveyard"].get(d, {"meals": [], "intakes": []})

        n = fs.collection("nutrition").document(UID).collection("logs").document(d).get()
        sp = fs.collection("supplements").document(UID).collection("logs").document(d).get()
        if not n.exists and not sp.exists:
            continue
        r_meals = _clean((n.to_dict() or {}).get("meals") or []) if n.exists else []
        r_water = (n.to_dict() or {}).get("water_ml") if n.exists else None
        r_intakes = _clean((sp.to_dict() or {}).get("intakes") or []) if sp.exists else []

        with SessionLocal() as db:
            j = db.query(DailyJournal).filter(DailyJournal.date == d).first()
            if j is None:
                j = DailyJournal(date=d, food_logs=[], habits=[], notes=[], micros_sum={}, water_ml=0)
                db.add(j)
            local_meals = list(j.food_logs or [])
            if known is None:
                meals = _merge_by_id(r_meals, local_meals, set(grave["meals"]))   # erster Abgleich: nichts verlieren
            else:
                meals = _merge_by_id(r_meals, [], set(grave["meals"]))            # danach gilt Firestore
            other_habits = [h for h in (j.habits or []) if not (isinstance(h, dict) and h.get("type") == "supplement")]
            local_i = _intakes_of(j)
            intakes = _merge_by_id(r_intakes, local_i if known is None else [], set(grave["intakes"]))
            j.food_logs = meals
            j.habits = other_habits + [{**i, "type": "supplement"} for i in intakes]
            if r_water is not None:
                j.water_ml = int(r_water or 0)
            j.micros_sum = _micros_sum(meals)
            for col in ("food_logs", "habits", "micros_sum"):
                flag_modified(j, col)
            db.info["fuel_mirror_skip"] = True
            db.commit()
        with _lock:
            s = _state()
            s["known"][d] = {"meals": _ids(meals), "intakes": _ids(intakes)}
            _save(s)
        changed += 1
    return changed



# ── Katalog (Gerichte, Supplements) ────────────────────────────────────────────

_CATALOGS = {
    "meal": ("nutrition", "MealCatalogItem"),
    "supp": ("supplements", "SupplementCatalogItem"),
}
_SKIP_COLS = {"id", "created_at", "updated_at"}


def _catalog_model(kind: str):
    from fuel.db.models import catalog as m
    return getattr(m, _CATALOGS[kind][1])


def _row_dict(row) -> dict:
    out = {}
    for col in row.__table__.columns:
        if col.name in _SKIP_COLS:
            continue
        v = getattr(row, col.name)
        if v is not None:
            out[col.name] = v
    out["id"] = row.id
    return out


def _catalog_ref(fs, kind: str):
    return fs.collection(_CATALOGS[kind][0]).document(UID).collection("meta").document("catalog")


def push_catalog(kind: str) -> None:
    from fuel.db.database import SessionLocal
    from fuel.firestore import get_fs

    Model = _catalog_model(kind)
    fs = get_fs()
    with SessionLocal() as db:
        local = [_row_dict(r) for r in db.query(Model).all()]
    local_ids = set(_ids(local))
    with _lock:
        s = _state()
        c = s["cat"].setdefault(kind, {"known": [], "dead": []})
        c["dead"] = sorted(set(c["dead"]) | (set(c["known"]) - local_ids))
        dead = set(c["dead"])
        _save(s)
    ref = _catalog_ref(fs, kind)
    snap = ref.get()
    remote = _clean((snap.to_dict() or {}).get("items") or []) if snap.exists else []
    by_id = {i["id"]: i for i in remote if i.get("id") and i["id"] not in dead}
    for item in local:
        # Remote-Felder, die die lokale Tabelle nicht kennt (z. B. reminder, schedule), bleiben erhalten.
        by_id[item["id"]] = {**by_id.get(item["id"], {}), **item}
    items = list(by_id.values())
    ref.set({"items": items, "updated_at": datetime.now(timezone.utc)}, merge=True)
    with _lock:
        s = _state()
        s["cat"][kind]["known"] = _ids(items)
        _save(s)


def pull_catalog(kind: str) -> int:
    from fuel.db.database import SessionLocal
    from fuel.firestore import get_fs

    with _lock:
        s = _state()
        if f"catalog:{kind}" in s["outbox"]:
            return 0
        c = s["cat"].get(kind)
    Model = _catalog_model(kind)
    snap = _catalog_ref(get_fs(), kind).get()
    if not snap.exists:
        return 0
    remote = _clean((snap.to_dict() or {}).get("items") or [])
    dead = set((c or {}).get("dead", []))
    cols = {col.name for col in Model.__table__.columns} - _SKIP_COLS
    remote_ids = set()
    with SessionLocal() as db:
        existing = {r.id: r for r in db.query(Model).all()}
        for item in remote:
            i = item.get("id")
            if not i or i in dead:
                continue
            remote_ids.add(i)
            row = existing.get(i) or Model(id=i)
            if i not in existing:
                db.add(row)
            for k in cols:
                if k in item:
                    setattr(row, k, item[k])
            if hasattr(row, "name") and not row.name:
                row.name = i
            row.updated_at = datetime.now(timezone.utc)
        if c is not None:  # danach gilt Firestore: dort Gelöschtes lokal entfernen
            for i, row in existing.items():
                if i not in remote_ids and i in set(c.get("known", [])):
                    db.delete(row)
        db.info["fuel_mirror_skip"] = True
        db.commit()
    with _lock:
        s = _state()
        s["cat"].setdefault(kind, {"known": [], "dead": []})["known"] = sorted(remote_ids)
        _save(s)
    return len(remote_ids)


# ── Dokumente (Töpfe, Küche) ───────────────────────────────────────────────────

DOC_COLLECTIONS = ("fuel_pots", "fuel_pantry", "fuel_receipts", "fuel_shopping", "fuel_deals", "meta_kitchen")


def _doc_ref(fs, coll: str, doc_id: str):
    u = fs.collection("users").document(UID)
    if coll == "meta_kitchen":
        return u.collection("meta").document("kitchen")
    return u.collection(coll).document(doc_id)


def push_doc(coll: str, doc_id: str) -> None:
    from fuel.db.database import SessionLocal
    from fuel.db.models.fuel_doc import FuelDoc
    from fuel.firestore import get_fs

    with SessionLocal() as db:
        row = db.query(FuelDoc).filter(FuelDoc.collection == coll, FuelDoc.doc_id == doc_id).first()
        data = dict(row.data or {}) if row else None
    if data is None:
        return
    _doc_ref(get_fs(), coll, doc_id).set(data)
    with _lock:
        s = _state()
        d = s["docs"].setdefault(coll, {"known": [], "dead": []})
        if doc_id not in d["known"]:
            d["known"].append(doc_id)
        _save(s)


def delete_doc(coll: str, doc_id: str) -> None:
    from fuel.firestore import get_fs

    _doc_ref(get_fs(), coll, doc_id).delete()
    with _lock:
        s = _state()
        d = s["docs"].setdefault(coll, {"known": [], "dead": []})
        d["known"] = [i for i in d["known"] if i != doc_id]
        d["dead"] = [i for i in d["dead"] if i != doc_id]
        _save(s)


def pull_docs() -> int:
    from fuel.db.database import SessionLocal
    from fuel.db.models.fuel_doc import FuelDoc
    from fuel.firestore import get_fs

    fs = get_fs()
    changed = 0
    for coll in DOC_COLLECTIONS:
        with _lock:
            s = _state()
            pending = {k.split(":", 2)[2] for k in s["outbox"] if k.startswith(("doc:", "docdel:")) and k.split(":", 2)[1] == coll}
            d = s["docs"].get(coll)
        dead = set((d or {}).get("dead", []))
        if coll == "meta_kitchen":
            snap = _doc_ref(fs, coll, "kitchen").get()
            remote = {"kitchen": _clean(snap.to_dict() or {})} if snap.exists else {}
        else:
            remote = {x.id: _clean(x.to_dict() or {}) for x in fs.collection("users").document(UID).collection(coll).limit(500).stream()}
        with SessionLocal() as db:
            existing = {r.doc_id: r for r in db.query(FuelDoc).filter(FuelDoc.collection == coll).all()}
            for i, data in remote.items():
                if i in pending or i in dead:
                    continue
                row = existing.get(i)
                if row is None:
                    db.add(FuelDoc(collection=coll, doc_id=i, data=data))
                elif row.data != data:
                    row.data = data
                    row.updated_at = datetime.now(timezone.utc)
                else:
                    continue
                changed += 1
            if d is not None:  # dort gelöscht -> lokal entfernen (nur Bekanntes, nichts Ausstehendes)
                for i, row in existing.items():
                    if i not in remote and i in set(d.get("known", [])) and i not in pending:
                        db.delete(row)
                        changed += 1
            db.info["fuel_mirror_skip"] = True
            db.commit()
        with _lock:
            s = _state()
            dd = s["docs"].setdefault(coll, {"known": [], "dead": []})
            dd["known"] = sorted(set(remote) | (pending & set(existing)))
            _save(s)
    return changed

# ── Einhängen ──────────────────────────────────────────────────────────────────

def _install_hooks() -> None:
    from fuel.db.database import SessionLocal
    from fuel.db.models.catalog import MealCatalogItem, SupplementCatalogItem
    from fuel.db.models.fuel_doc import FuelDoc
    from fuel.db.models.journal import DailyJournal

    def before_flush(session, _ctx, _instances):
        if session.info.get("fuel_mirror_skip"):
            return
        keys = session.info.setdefault("fuel_mirror_keys", set())
        for o in [*session.new, *session.dirty]:
            if isinstance(o, DailyJournal):
                keys.add(o.date)
            elif isinstance(o, MealCatalogItem):
                keys.add("catalog:meal")
            elif isinstance(o, SupplementCatalogItem):
                keys.add("catalog:supp")
            elif isinstance(o, FuelDoc):
                keys.add(f"doc:{o.collection}:{o.doc_id}")
        for o in session.deleted:
            if isinstance(o, MealCatalogItem):
                keys.add("catalog:meal")
            elif isinstance(o, SupplementCatalogItem):
                keys.add("catalog:supp")
            elif isinstance(o, FuelDoc):
                keys.add(f"docdel:{o.collection}:{o.doc_id}")
                with _lock:  # Friedhof: Pull darf das Dokument bis zum Löschen in Firestore nicht zurückholen
                    st = _state()
                    d = st["docs"].setdefault(o.collection, {"known": [], "dead": []})
                    if o.doc_id not in d["dead"]:
                        d["dead"].append(o.doc_id)
                    _save(st)

    def after_commit(session):
        keys = session.info.pop("fuel_mirror_keys", None)
        if keys:
            queue(sorted(keys))

    def after_rollback(session):
        session.info.pop("fuel_mirror_keys", None)

    event.listen(SessionLocal, "before_flush", before_flush)
    event.listen(SessionLocal, "after_commit", after_commit)
    event.listen(SessionLocal, "after_soft_rollback", lambda s, _t: after_rollback(s))


def _loop() -> None:
    last_pull = 0.0
    while True:
        try:
            open_days = flush()
            if open_days == 0 and time.time() - last_pull >= PULL_EVERY:
                pulled = pull_days()
                extra = pull_catalog("meal") + pull_catalog("supp") + pull_docs()
                last_pull = time.time()
                _status.update(last_pull_at=_now_iso(), last_pull_error=None, last_pull_count=pulled + extra)
                if pulled or extra:
                    _event("pull", f"{pulled} Tage, {extra} Katalog-/Dokumenteinträge aus Firestore")
                    logger.info("fuel-mirror: %s Tage, %s Katalog-/Dokumenteinträge aus Firestore übernommen", pulled, extra)
        except Exception as exc:
            logger.warning("fuel-mirror: Durchlauf fehlgeschlagen: %s", exc)
            _status.update(last_pull_error=str(exc))
        time.sleep(LOOP_SECONDS)


def start() -> None:
    global _started
    if _started:
        return
    if not UID:
        logger.warning("fuel-mirror: FUEL_CLOUD_UID fehlt – Firestore-Spiegel aus")
        return
    _started = True
    _install_hooks()
    threading.Thread(target=_loop, name="fuel-mirror", daemon=True).start()
    logger.info("fuel-mirror: aktiv (uid=%s…)", UID[:6])
