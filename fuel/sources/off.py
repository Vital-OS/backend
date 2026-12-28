"""Open Food Facts: Barcode- und Namenssuche, Werte pro 100 g.

Das frühere cgi/search.pl verlangt inzwischen einen Account (HTTP 503/HTML).
Volltext läuft jetzt über search-a-licious, Barcodes über die v2-Produkt-API.
"""

from __future__ import annotations

import json
import re
import unicodedata
import urllib.parse
import urllib.request

from loguru import logger

from .. import log as _log

_log.setup()

OFF_SEARCH_URL = "https://search.openfoodfacts.org/search"
OFF_PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product"
_FIELDS = "code,product_name,brands,quantity,countries_tags,nutriments"
_USER_AGENT = "VitalOS-Fuel/2.0 (https://github.com/Vital-OS)"
_STOPWORDS = {
    "mit", "und", "von", "der", "die", "das", "dem", "den", "ein", "eine",
    "in", "im", "an", "auf", "aus", "zum", "zur", "the", "and", "with", "of",
}
_EAN = re.compile(r"^\d{8,14}$")


def is_barcode(value: str) -> bool:
    return bool(_EAN.match(str(value or "").strip()))


def _normalize(text: str) -> str:
    text = str(text or "").lower().replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text)).strip()


def query_tokens(text: str) -> list[str]:
    return [t for t in _normalize(text).split() if len(t) >= 3 and t not in _STOPWORDS]


def overlap_score(query: str, hit_text: str) -> float:
    """Anteil der Suchwörter, die in Name+Marke vorkommen (Präfix-Match: 'rindfleisch' passt zu 'rindfleischfuellung')."""
    q = list(dict.fromkeys(query_tokens(query)))
    if not q:
        return 0.0
    words = _normalize(hit_text).split()
    matched = [t for t in q if any(w.startswith(t) or (len(w) >= 4 and t.startswith(w)) for w in words)]
    return len(matched) / len(q)


def _get_json(url: str, timeout: float) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            # Bei Sperren antwortet OFF mit HTML statt JSON: das ist kein Treffer.
            if "json" not in (resp.headers.get_content_type() or ""):
                logger.warning(f"OFF: kein JSON von {url.split('?')[0]}")
                return None
            return json.loads(resp.read())
    except Exception as e:  # Netz, Timeout, 4xx/5xx
        logger.warning(f"OFF-Abfrage fehlgeschlagen ({url.split('?')[0]}): {e}")
        return None


def _clean_brand(brands) -> str:
    items = brands if isinstance(brands, list) else str(brands or "").split(",")
    return ", ".join(re.sub(r"^[a-z]{2}:", "", str(b).strip()) for b in items if str(b).strip())


def _map_product(prod: dict) -> dict | None:
    name = (prod.get("product_name") or "").strip()
    n = prod.get("nutriments") or {}
    kcal = n.get("energy-kcal_100g")
    if kcal is None and n.get("energy_100g") is not None:
        kcal = float(n["energy_100g"]) / 4.184  # energy_100g ist kJ
    if not name or kcal is None:
        return None

    def r1(v) -> float:
        return round(float(v or 0) * 10) / 10

    return {
        "name": name,
        "brand": _clean_brand(prod.get("brands")),
        "quantity": prod.get("quantity") or "",
        "energy_kcal": r1(kcal),
        "protein": r1(n.get("proteins_100g")),
        "carbs": r1(n.get("carbohydrates_100g")),
        "fat": r1(n.get("fat_100g")),
        "sodium_mg": round(float(n.get("sodium_100g") or 0) * 1000 * 10) / 10,
        "barcode": str(prod.get("code") or ""),
        "countries": prod.get("countries_tags") or [],
    }


def lookup_barcode(ean: str, timeout: float = 6) -> dict | None:
    """Produkt per EAN (zuverlässigster Weg, auch wenn die Textsuche es nicht findet)."""
    ean = str(ean or "").strip()
    if not is_barcode(ean):
        return None
    url = f"{OFF_PRODUCT_URL}/{urllib.parse.quote(ean)}?fields={_FIELDS}"
    data = _get_json(url, timeout)
    if not data or data.get("status") != 1 or not data.get("product"):
        return None
    hit = _map_product(data["product"])
    if hit:
        hit["score"] = 1.0
    return hit


def search_products(query: str, limit: int = 10, timeout: float = 6) -> list[dict]:
    """Textsuche. OFF verlangt alle Wörter als ganze Wörter ('tortelloni rind' findet nichts,
    'tortelloni rindfleisch' schon): erst die volle Anfrage, dann die längsten Einzelwörter,
    anschließend alle Treffer nach Wortüberlappung mit der Anfrage ordnen."""
    query = str(query or "").strip()
    if not query:
        return []
    tokens = sorted(dict.fromkeys(query_tokens(query)), key=len, reverse=True)
    variants = list(dict.fromkeys([query, *tokens[:3]]))

    seen: dict[str, dict] = {}
    for i, variant in enumerate(variants):
        url = f"{OFF_SEARCH_URL}?q={urllib.parse.quote(variant)}&page_size=50&fields={_FIELDS}"
        data = _get_json(url, timeout) or {}
        for hit in data.get("hits") or []:
            code = hit.get("code")
            if code and code not in seen:
                seen[code] = hit
        if i == 0 and len(seen) >= limit:
            break

    results = []
    for prod in seen.values():
        item = _map_product(prod)
        if not item:
            continue
        score = overlap_score(query, f"{item['name']} {item['brand']}")
        if score <= 0:
            continue
        bonus = 0.05 if "en:austria" in item["countries"] else 0.0
        item["score"] = round(score + bonus, 2)
        results.append(item)
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]


def find_product(query: str = "", brand: str = "", barcode: str = "", min_score: float = 0.7) -> dict | None:
    """EAN zuerst, dann Name+Marke. Nur Treffer mit genug Wortüberlappung, sonst None
    (lieber keine Werte als die eines falschen Produkts)."""
    if is_barcode(barcode):
        hit = lookup_barcode(barcode)
        if hit:
            return hit
    text = f"{query} {brand}".strip()
    if not text:
        return None
    for hit in search_products(text, limit=10):
        if overlap_score(text, f"{hit['name']} {hit['brand']}") >= min_score:
            return hit
    return None


def search_ingredient(name: str, limit: int = 1, timeout: int = 5) -> dict | None:
    """Top-Treffer für eine Zutat mit Makros pro 100 g (von gemini.py und der TUI genutzt)."""
    if is_barcode(name):
        return lookup_barcode(name, timeout=timeout)
    hits = search_products(name, limit=max(limit, 5), timeout=timeout)
    if not hits:
        logger.debug(f"OFF: kein Treffer für {name!r}")
    return hits[0] if hits else None
