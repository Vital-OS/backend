"""OFF-Quelle (EAN/Text) und Umrechnung im Log-Pfad, ohne Netz."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fuel.sources import off  # noqa: E402

SPAR = {
    "code": "9100000104102",
    "product_name": "Tortelloni mit Rindfleischfüllung",
    "brands": "Feine Küche",
    "nutriments": {"energy-kcal_100g": 199, "fat_100g": 4.8, "carbohydrates_100g": 30, "proteins_100g": 8.1},
}
REWE = {
    "code": "4337256882736",
    "product_name": "Rindfleisch Tortelloni",
    "brands": ["xx:rewe-beste-wahl"],
    "nutriments": {"energy-kcal_100g": 219, "fat_100g": 5.8, "carbohydrates_100g": 30.7, "proteins_100g": 9.9},
}


def test_overlap_score_prefix_match():
    assert off.overlap_score("tortelloni rindfleisch", "Tortelloni mit Rindfleischfüllung Feine Küche") == 1
    assert off.overlap_score("tortelloni rindfleisch spar", "Tortelloni Käse Lidl") < 0.5


def test_lookup_barcode_uses_v2_product_api(monkeypatch):
    urls = []

    def fake(url, timeout):
        urls.append(url)
        return {"status": 1, "product": SPAR}

    monkeypatch.setattr(off, "_get_json", fake)
    hit = off.lookup_barcode("9100000104102")
    assert "api/v2/product/9100000104102" in urls[0]
    assert "cgi/search.pl" not in urls[0]
    assert (hit["energy_kcal"], hit["fat"], hit["carbs"], hit["protein"]) == (199.0, 4.8, 30.0, 8.1)
    assert hit["barcode"] == "9100000104102"


def test_search_ranks_by_overlap_and_cleans_brand(monkeypatch):
    monkeypatch.setattr(off, "_get_json", lambda url, timeout: {"hits": [REWE, SPAR]})
    res = off.search_products("tortelloni rindfleisch feine küche", limit=5)
    assert res[0]["barcode"] == "9100000104102"
    assert any(r["brand"] == "rewe-beste-wahl" for r in res)


def test_blocked_off_returns_nothing(monkeypatch):
    monkeypatch.setattr(off, "_get_json", lambda url, timeout: None)
    assert off.search_products("tortelloni") == []
    assert off.find_product("tortelloni") is None
    assert off.search_ingredient("tortelloni") is None


def test_find_product_rejects_weak_match(monkeypatch):
    monkeypatch.setattr(off, "_get_json", lambda url, timeout: {"hits": [REWE]})
    assert off.find_product("Tortelloni Rindfleisch", "Spar Feine Küche") is None


def test_find_product_prefers_barcode(monkeypatch):
    monkeypatch.setattr(off, "_get_json", lambda url, timeout: {"status": 1, "product": SPAR})
    hit = off.find_product("irgendwas", barcode="9100000104102")
    assert hit["barcode"] == "9100000104102"


def test_apply_off_product_scales_to_grams_and_keeps_ean(monkeypatch):
    from fuel.api.endpoints import food

    monkeypatch.setattr(off, "_get_json", lambda url, timeout: {"status": 1, "product": SPAR})
    meal = {"kcal": 400, "calories": 400, "protein": 10, "carbs": 50, "fat": 10}
    product = SimpleNamespace(query="Tortelloni", brand="Feine Küche", barcode="9100000104102", grams=250)
    micros = food._apply_off_product(meal, product, {"iron_mg": 4.0})
    assert meal["kcal"] == 497.5
    assert meal["protein"] == 20.2
    assert meal["barcode"] == "9100000104102"
    assert meal["source"] == "off"
    assert meal["grams"] == 250
    assert micros["iron_mg"] == 5.0


def test_apply_off_product_marks_estimate_without_hit(monkeypatch):
    from fuel.api.endpoints import food

    monkeypatch.setattr(off, "_get_json", lambda url, timeout: {"hits": []})
    meal = {"kcal": 400}
    product = SimpleNamespace(query="Unbekannt", brand="", barcode="", grams=100)
    food._apply_off_product(meal, product, {})
    assert meal["kcal"] == 400
    assert meal["source"] == "llm-estimate"
    assert "Geschätzt" in meal["notes"]


def test_apply_off_product_ignores_plain_meal():
    from fuel.api.endpoints import food

    meal = {"kcal": 520}
    assert food._apply_off_product(meal, None, {"iron_mg": 2.0}) == {"iron_mg": 2.0}
    assert meal == {"kcal": 520}  # weder Quelle noch Notiz ergänzt
