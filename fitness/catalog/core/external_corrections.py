"""Korrekturen für fehlerhafte wger/yuhonas-Rohdaten (Muskeln), siehe kb/registry/external_corrections.yml.

Matching nur über IDs (wger_id / yuhonas_id, Groß-/Kleinschreibung egal), nie über Namen.
Die Datei überlebt Reimporte; sie wird überall angewendet, wo Rohdaten gelesen werden.
"""
from __future__ import annotations

from typing import Any

from fitness.catalog.core.loader import load_catalog_yaml


def _key(source: str, value: Any) -> str:
    return f"{source}:{str(value).strip().casefold()}"


def load_external_corrections() -> dict[str, dict[str, Any]]:
    """{'wger:184': {...}, 'yuhonas:barbell_deadlift': {...}} – leer, wenn die Datei fehlt."""
    try:
        doc = load_catalog_yaml("registry/external_corrections.yml") or {}
    except FileNotFoundError:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for entry in doc.get("entries") or []:
        if not isinstance(entry, dict) or entry.get("source") not in {"wger", "yuhonas"}:
            continue
        if entry.get("id") in (None, "") or not entry.get("primary_muscles"):
            continue
        out[_key(entry["source"], entry["id"])] = entry
    return out


def apply_correction(entry: dict[str, Any], corrections: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Gibt den Eintrag (ggf. mit korrigierten Muskeln) zurück; ändert das Original nicht."""
    corrections = corrections if corrections is not None else load_external_corrections()
    if not corrections or not isinstance(entry, dict):
        return entry
    correction = None
    if entry.get("wger_id") not in (None, ""):
        correction = corrections.get(_key("wger", entry["wger_id"]))
    if correction is None and entry.get("yuhonas_id") not in (None, ""):
        correction = corrections.get(_key("yuhonas", entry["yuhonas_id"]))
    if correction is None:
        return entry
    primary = [str(m) for m in correction["primary_muscles"]]
    if "secondary_muscles" in correction:
        secondary = [str(m) for m in correction.get("secondary_muscles") or []]
    else:
        secondary = [str(m) for m in entry.get("secondary_muscles") or [] if str(m) not in primary]
    for muscle in correction.get("add_secondary") or []:
        if str(muscle) not in primary and str(muscle) not in secondary:
            secondary.append(str(muscle))
    return {**entry, "primary_muscles": primary, "secondary_muscles": secondary}
