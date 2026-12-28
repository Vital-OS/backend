from fitness.catalog.core.external_corrections import apply_correction, load_external_corrections

CORR = {
    "yuhonas:sumo_deadlift": {
        "primary_muscles": ["glutes", "hamstrings", "quadriceps", "lower back"],
        "add_secondary": ["adductors", "traps"],
    },
    "wger:184": {"primary_muscles": ["206_erector_spinae"], "secondary_muscles": ["201_latissimus_dorsi"]},
}


def test_yuhonas_primary_ersetzt_und_sekundaer_bereinigt():
    entry = {"yuhonas_id": "Sumo_Deadlift", "primary_muscles": ["hamstrings"],
             "secondary_muscles": ["adductors", "glutes", "lower back", "quadriceps"]}
    out = apply_correction(entry, CORR)
    assert out["primary_muscles"] == ["glutes", "hamstrings", "quadriceps", "lower back"]
    assert out["secondary_muscles"] == ["adductors", "traps"]
    assert entry["primary_muscles"] == ["hamstrings"]  # Original unverändert


def test_wger_explizite_sekundaermuskeln():
    out = apply_correction({"wger_id": 184, "primary_muscles": ["201_latissimus_dorsi"]}, CORR)
    assert out["primary_muscles"] == ["206_erector_spinae"]
    assert out["secondary_muscles"] == ["201_latissimus_dorsi"]


def test_ohne_treffer_oder_ohne_korrekturen_unveraendert():
    entry = {"yuhonas_id": "Romanian_Deadlift", "primary_muscles": ["hamstrings"]}
    assert apply_correction(entry, CORR) is entry
    assert apply_correction(entry, {}) is entry


def test_echte_registry_ist_gueltig():
    corrections = load_external_corrections()
    assert "wger:184" in corrections
    assert "yuhonas:sumo_deadlift" in corrections
    assert all(c["primary_muscles"] and c.get("reason") for c in corrections.values())
