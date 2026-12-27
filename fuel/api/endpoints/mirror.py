"""Status und Sofort-Abgleich des Firestore-Spiegels (Dev-Tab der Fuel-App)."""
from fastapi import APIRouter

from fuel import firestore_bridge

router = APIRouter()


@router.get("/status")
def mirror_status():
    return {"ok": True, **firestore_bridge.overview()}


@router.post("/sync")
def mirror_sync(days: int = 7):
    return firestore_bridge.sync_now(max(1, min(int(days), 90)))
