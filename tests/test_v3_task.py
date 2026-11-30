"""v3 : schéma, requêtes et score par lot (hors réseau)."""

import json

from boamp_eval import v3_task as t

T = [{"id": "LOT-0001", "titre": "Lot 1 - Maçonnerie", "valeur": 1000.0,
      "criteres": [{"libelle": "Prix : 70%", "poids": 70.0}, {"libelle": "Technique : 30%", "poids": 30.0}]},
     {"id": "LOT-0002", "titre": "Lot 2 - Peinture", "valeur": None, "criteres": []}]  # fmt: skip


def _pred(lots):
    return {"lots": lots}


def test_perfect_is_one():
    assert t.score_avis(T, _pred([dict(x) for x in T])) == 1.0


def test_missing_lot_is_zero_for_that_lot():
    assert t.score_avis(T, _pred([T[0]])) == 0.5


def test_extra_and_duplicate_lots_penalise():
    extra = {"id": "LOT-0003", "titre": "x", "valeur": None, "criteres": []}
    assert t.score_avis(T, _pred([T[0], T[1], extra])) == 2 / 3
    assert t.score_avis(T, _pred([T[0], T[1], dict(T[1])])) == 1.0  # doublon ignoré (1er gardé)


def test_value_and_criteria_dimensions():
    bad_val = {**T[0], "valeur": 2000.0}
    assert t.score_lot(T[0], bad_val) == (1 + 0 + 1) / 3
    wrong_w = {**T[0], "criteres": [{"libelle": "Prix : 70%", "poids": 50.0}, T[0]["criteres"][1]]}
    assert 0 < t.score_lot(T[0], wrong_w) < 1
    invented = {**T[1], "valeur": 5.0}
    assert t.score_lot(T[1], invented) == 0.5  # titre ok, valeur inventée


def test_title_prefix_ignored_and_none_pred():
    assert t.score_lot(T[1], {**T[1], "titre": "Peinture"}) == 1.0
    assert t.score_lot(T[1], None) == 0.0
    assert t.score_avis(T, None) == 0.0
    assert t.score_avis(T, {"lots": "x"}) == 0.0


def test_evaluate_and_global():
    recs = [{"idweb": "a", "verite": {"lots": T}}, {"idweb": "b", "verite": {"lots": T}}]
    rows = [
        {"idweb": "a", "pred": _pred(T), "cost_usd": 1.0},
        {"idweb": "b", "pred": None, "error": "x"},
    ]
    ev = t.evaluate(recs, rows)
    assert [e["score"] for e in ev] == [1.0, 0.0] and t.v3_global(ev) == 0.5
    assert t.v3_global([]) is None


def test_params_and_schema_json_serialisable():
    p = t.build_params("claude-haiku-5-5", "texte")
    json.dumps(p)
    assert p["output_config"]["format"]["schema"] is t.SCHEMA_V3
    assert p["system"][0]["cache_control"] == {"type": "ephemeral"}
    req = t.batch_requests("claude-haiku-5-5", [{"idweb": "26-1", "texte": "x"}], max_tokens=10)
    assert req[0]["custom_id"] == "26-1" and req[0]["params"]["max_tokens"] == 10
