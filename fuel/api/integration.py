"""Fuel-owned API router and initialization hook for composed FastAPI servers."""

import logging
from pathlib import Path

from fastapi import APIRouter

from fuel.api.endpoints import docs, fasting, food, frames, journal, mirror, nutrition_query, supplements, v3_proxy
from fuel.core.v3_backfill import backfill_from_v3_if_needed
from fuel.db.database import SessionLocal
from fuel.migrate import migrate

logger = logging.getLogger("uvicorn.error")

router = APIRouter()
router.include_router(food.router, prefix="/nutrition", tags=["Food"])
router.include_router(supplements.router, prefix="/supplements", tags=["Supplements"])
router.include_router(journal.router, prefix="/journal", tags=["Journal"])
router.include_router(nutrition_query.router, prefix="/nutrition", tags=["Nutrition Query"])
router.include_router(frames.router, prefix="/nutrition", tags=["Frames"])
router.include_router(fasting.router, prefix="/nutrition", tags=["Fasting"])
router.include_router(docs.router, prefix="/docs", tags=["Docs"])
router.include_router(mirror.router, prefix="/mirror", tags=["Mirror"])
router.include_router(v3_proxy.router, prefix="/v3", tags=["v3 Proxy"])


@router.get("/health")
def health_check():
    return {"status": "ok"}


def initialize_fuel_backend() -> None:
    """Apply Fuel schema migrations and the existing safe v3 backfill."""
    migrate()
    try:
        from fuel.db.database import engine
        from fuel.db.models.fuel_doc import FuelDoc

        FuelDoc.__table__.create(engine, checkfirst=True)
    except Exception as exc:
        logger.warning("fuel_docs-Tabelle nicht angelegt: %s", exc)
    try:
        from fuel import firestore_bridge

        firestore_bridge.start()  # Firestore-Spiegel (Outbox, Friedhof, Pull) – nur mit FUEL_CLOUD_UID
    except Exception as exc:  # Fuel-API muss auch ohne Spiegel laufen
        logger.warning("fuel-mirror nicht gestartet: %s", exc)
    # Der v3-Backfill baut Tage aus alten Quellen (meals-Tabelle, JSON-Tageslogs, Journal-Dateien) neu auf und füllt
    # dabei auch leere Tage wieder auf. Bei jedem Start darf das nicht laufen: Gelöschtes käme zurück.
    # Er läuft deshalb höchstens einmal; danach gilt Firestore (firestore_bridge) als Quelle.
    from fuel.core.config import config as _cfg
    marker = Path(_cfg.DATABASE_URL.replace("sqlite:///", "", 1)).parent / ".v3-backfill-done"
    if marker.exists():
        result = {"dates_seen": 0, "rows_created": 0, "rows_updated": 0}
    else:
        with SessionLocal() as db:
            result = backfill_from_v3_if_needed(db)
        marker.write_text("einmalig erledigt; löschen = Backfill läuft beim nächsten Start erneut\n")
    if any(result.values()):
        logger.info(
            "Fuel v4 backfill dates=%s created=%s updated=%s",
            result["dates_seen"], result["rows_created"], result["rows_updated"],
        )
