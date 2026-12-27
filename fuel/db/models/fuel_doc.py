from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, String
from sqlalchemy.types import JSON

from fuel.db.database import Base


class FuelDoc(Base):
    """Generischer Dokumentspeicher für Töpfe und Küche (users/{uid}/<collection>/<id> in Firestore)."""
    __tablename__ = "fuel_docs"

    collection = Column(String(60), primary_key=True)
    doc_id = Column(String(160), primary_key=True)
    data = Column(JSON, nullable=False, default=dict)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
