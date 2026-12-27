import asyncio
from datetime import date
from fastapi import APIRouter, Request, Query, HTTPException

from fitness.api.config import (
    JOUR_DIR, SESS_ROOT,
    _uid_from_request, _read_json, logger
)
from db.schemas import JournalResponse
from fitness.runtime.journal_store import entries_path, freetext_body, upsert_entry, load_entries

router = APIRouter()


def _mirror_journal(day: str, payload: dict, uid: str) -> None:
    from fitness.firestore.mirror import mirror_journal
    mirror_journal(day, payload, uid)


def _today() -> str:
    return date.today().isoformat()

def _require_uid(request: Request) -> str:
    uid = _uid_from_request(request)
    if not uid or uid == "default":
        raise HTTPException(400, detail="uid Pflicht. Aktive UID fehlt; via ?uid=... oder X-User-UID Header senden.")
    return uid

def _journal_dir(uid: str):
    return SESS_ROOT / uid / "journal"

@router.get("/journal")
def journal_get(request: Request, date_: str = Query(None, alias="date")):
    uid = _uid_from_request(request)
    day = date_ or _today()
    # Pro-uid-Ordner zuerst (mehrere echte Klienten teilen sich sonst denselben
    # globalen JOUR_DIR und überschreiben sich gegenseitig für dasselbe Datum)
    # — JOUR_DIR bleibt als Legacy-Fallback für Einträge von vor diesem Fix.
    for base in (_journal_dir(uid), JOUR_DIR):
        md = base / f"{day}.md"
        jsonl = entries_path(md)
        # JSONL ist die SOT: die editierbare Textarea bekommt nur den
        # Freitext-Eintrag zurück, nicht die gerenderte .md (die enthält
        # zusätzlich die Habit-/Firestore-Blöcke mit <!-- entry:… -->-Markern).
        if jsonl.exists():
            return {"ok": True, "content": freetext_body(jsonl, f"freetext-{day}"),
                    "mtime": jsonl.stat().st_mtime}
        if md.exists():  # noch nicht migrierte .md → roh wie bisher
            return {"ok": True, "content": md.read_text(encoding="utf-8"), "mtime": md.stat().st_mtime}
    raise HTTPException(404)

@router.post("/journal")
async def journal_post(request: Request, date_: str = Query(None, alias="date")):
    uid     = _require_uid(request)
    day     = date_ or _today()
    body    = await request.json()
    content = body.get("content", "")
    dir_ = _journal_dir(uid)
    dir_.mkdir(parents=True, exist_ok=True)
    # Freitext-Tagesblock als EIN Eintrag upserten (stabile id `freetext-<date>`)
    # statt die Datei zu overwriten — ein Daemon-Event (Habit/Firestore-Journal)
    # kann den Freitext so nicht mehr wegräumen und umgekehrt.
    upsert_entry(dir_ / f"{day}.md",
                 {"id": f"freetext-{day}", "source": "freetext", "ts": "", "body": content})
    asyncio.get_event_loop().run_in_executor(None, _mirror_journal, day, {"text": content}, uid)
    logger.info(f"journal saved  {uid}/{day}  {len(content)}ch")
    return {"ok": True}

@router.get("/journal/list")
def journal_list(request: Request):
    uid = _uid_from_request(request)
    dirs = [d for d in (_journal_dir(uid), JOUR_DIR) if d.exists()]
    seen: dict[str, float] = {}
    for dir_ in dirs:
        for f in dir_.glob("*.md"):
            mtime = f.stat().st_mtime
            if f.stem not in seen or mtime > seen[f.stem]:
                seen[f.stem] = mtime
    entries = [
        {"date": day, "mtime": mtime}
        for day, mtime in sorted(seen.items(), key=lambda kv: kv[0], reverse=True)[:50]
    ]
    return {"ok": True, "entries": entries}



# ── Einträge (Pendant zu den Firestore-Dokumenten fitness/<uid>/journal) ──────
# Die App kennt Journal als Liste einzelner Einträge (id, date, text, tags, time). Lokal liegen sie als
# source="journal" in der Tages-JSONL, meta trägt text/tags/time. Doc-ID = Firestore-Doc-ID.

import re as _re

_DAY_RE = _re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ID_RE = _re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _entry_view(day: str, e: dict) -> dict:
    meta = e.get("meta") or {}
    body = str(e.get("body") or "")
    text = meta.get("text")
    if text is None:  # aus Firestore gezogen: Body ist "**HH:MM** Text"
        text = _re.sub(r"^\*\*[^*]*\*\*\s*", "", body)
    return {"id": e.get("id"), "date": day, "text": text, "tags": meta.get("tags") or [],
            "time": meta.get("time") or e.get("ts") or ""}


def _day_entries(uid: str, day: str) -> list[dict]:
    seen: dict = {}
    for base in (JOUR_DIR, _journal_dir(uid)):  # pro-uid-Ordner gewinnt gegen Legacy
        for e in load_entries(base / f"{day}.md"):
            if e.get("source") == "journal":
                seen[e.get("id")] = _entry_view(day, e)
    return sorted(seen.values(), key=lambda v: v["time"], reverse=True)


def _valid_entry_day(value: str) -> str:
    if not value or not _DAY_RE.match(value):
        raise HTTPException(422, detail="ungültiges Datum")
    return value


@router.get("/journal/entries")
def journal_entries(request: Request, date_: str = Query(None, alias="date")):
    uid = _uid_from_request(request)
    return {"ok": True, "entries": _day_entries(uid, _valid_entry_day(date_ or _today()))}


@router.get("/journal/entries/history")
def journal_entries_history(request: Request, limit: int = 50):
    uid = _uid_from_request(request)
    days: set[str] = set()
    for d in (_journal_dir(uid), JOUR_DIR):
        if d.exists():
            days |= {f.name[:10] for f in d.glob("*.entries.jsonl") if _DAY_RE.match(f.name[:10])}
    out: list[dict] = []
    for day in sorted(days, reverse=True):
        out.extend(_day_entries(uid, day))
        if len(out) >= limit:
            break
    out.sort(key=lambda v: v["time"], reverse=True)
    return {"ok": True, "entries": out[: max(1, min(limit, 500))]}


def _save_entry(uid: str, day: str, entry_id: str, text: str, tags_in, time_in) -> dict:
    """Legt einen Journal-Eintrag lokal an bzw. ändert ihn und spiegelt ihn nach Firestore."""
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    existing = next((v for v in _day_entries(uid, day) if v["id"] == entry_id), None)
    # Bearbeiten schickt oft nur den Text — vorhandene Tags dann behalten.
    tags = [str(t) for t in (tags_in if tags_in is not None else (existing or {}).get("tags") or [])][:20]
    time_iso = (existing or {}).get("time") or str(time_in or now)
    meta = {"text": text, "tags": tags, "time": time_iso}
    dir_ = _journal_dir(uid)
    dir_.mkdir(parents=True, exist_ok=True)
    upsert_entry(dir_ / f"{day}.md", {"id": entry_id, "source": "journal", "ts": time_iso,
                                      "body": f"**{time_iso[:16]}** {text}", "meta": meta})
    # Keine created_at/updated_at: die App schreibt dort Firestore-Timestamps, ein ISO-String würde
    # den Typ mischen. Sortiert wird über `time`.
    data = {"date": day, "text": text, "tags": tags, "time": time_iso}
    from fitness.firestore.mirror import mirror_journal_entry
    asyncio.get_event_loop().run_in_executor(None, mirror_journal_entry, uid, entry_id, data)
    logger.info(f"journal entry {'updated' if existing else 'saved'}  {uid}/{day}/{entry_id}")
    return {"ok": True, "id": entry_id}


def _clean_text(body: dict) -> str:
    text = str(body.get("text") or "").strip()
    if not text:
        raise HTTPException(422, detail="text fehlt")
    return text


@router.post("/journal/entries")
async def journal_entry_post(request: Request):
    """Neuer Eintrag (id vom Client vergeben, damit Firestore dieselbe Doc-ID bekommt) oder Änderung."""
    uid = _require_uid(request)
    body = await request.json()
    day = _valid_entry_day(str(body.get("date") or _today()))
    entry_id = str(body.get("id") or "")
    if not _ID_RE.match(entry_id):
        raise HTTPException(422, detail="id fehlt oder ungültig")
    return _save_entry(uid, day, entry_id, _clean_text(body), body.get("tags") if "tags" in body else None, body.get("time"))


@router.patch("/journal/entries/{entry_id}")
async def journal_entry_patch(entry_id: str, request: Request):
    """Text eines vorhandenen Eintrags ändern (Tag wird über die ID gefunden)."""
    uid = _require_uid(request)
    if not _ID_RE.match(entry_id):
        raise HTTPException(422, detail="ungültige id")
    body = await request.json()
    text = _clean_text(body)
    days: set[str] = set()
    for d in (_journal_dir(uid), JOUR_DIR):
        if d.exists():
            days |= {f.name[:10] for f in d.glob("*.entries.jsonl") if _DAY_RE.match(f.name[:10])}
    for day in sorted(days, reverse=True):
        if any(v["id"] == entry_id for v in _day_entries(uid, day)):
            return _save_entry(uid, day, entry_id, text, body.get("tags") if "tags" in body else None, None)
    raise HTTPException(404, detail="Eintrag nicht gefunden")
