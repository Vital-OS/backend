"""Generischer Dokumentspeicher: Töpfe und Küche (Offline-Fallback der Cloud-App)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from fuel.db.database import get_db
from fuel.db.models.fuel_doc import FuelDoc

router = APIRouter()

# users/{uid}/<name>; "meta_kitchen" = users/{uid}/meta/kitchen
ALLOWED = {"fuel_pots", "fuel_pantry", "fuel_receipts", "fuel_shopping", "fuel_deals", "meta_kitchen"}


def _check(collection: str) -> None:
    if collection not in ALLOWED:
        raise HTTPException(status_code=404, detail="Unbekannte Sammlung")


@router.get("/{collection}")
def list_docs(collection: str, db: Session = Depends(get_db)):
    _check(collection)
    rows = db.query(FuelDoc).filter(FuelDoc.collection == collection).all()
    return {"ok": True, "items": [{"id": r.doc_id, **(r.data or {})} for r in rows]}


@router.put("/{collection}/{doc_id}")
def put_doc(collection: str, doc_id: str, body: dict, db: Session = Depends(get_db)):
    _check(collection)
    data = {k: v for k, v in body.items() if k != "id"}
    row = db.query(FuelDoc).filter(FuelDoc.collection == collection, FuelDoc.doc_id == doc_id).first()
    if row is None:
        row = FuelDoc(collection=collection, doc_id=doc_id, data=data)
        db.add(row)
    else:
        row.data = data
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True, "item": {"id": doc_id, **data}}


@router.delete("/{collection}/{doc_id}")
def delete_doc(collection: str, doc_id: str, db: Session = Depends(get_db)):
    _check(collection)
    row = db.query(FuelDoc).filter(FuelDoc.collection == collection, FuelDoc.doc_id == doc_id).first()
    if row is not None:
        db.delete(row)
        db.commit()
    return {"ok": True}
