"""v4 : schéma, requête et score (état final + modifications), hors réseau."""

import json

import pytest

from boamp_eval import v4_task as t

LOTS = [
    {"id": "LOT-0001", "titre": "Lot 1 - Maçonnerie", "valeur": 1000.0,
     "criteres": [{"libelle": "Prix : 70%", "poids": 70.0}]},
    {"id": "LOT-0002", "titre": "Lot 2 - Peinture", "valeur": None, "criteres": []},
]  # fmt: skip
TRUTH = {
    "date_limite": "2026-12-28T12:00", "objet": "Travaux école", "lots": LOTS,
    "modifications": ["champ:date_limite", "supp:LOT-0003"],
}  # fmt: skip


def _pred(**kw):
    base = {"date_limite": "2026-12-28T12:00", "objet": "Travaux école", "lots": LOTS,
            "modifications": {"champs": ["date_limite"], "lots_ajoutes": [],
                              "lots_supprimes": ["LOT-0003"], "lots_modifies": []}}  # fmt: skip
    return {**base, **kw}


def test_perfect_is_one():
    s = t.score_pair(TRUTH, _pred())
    assert s == {"etat_final": 1.0, "modifications": 1.0, "score": 1.0}


def test_date_object_and_lots_in_final_state():
    s = t.score_pair(TRUTH, _pred(date_limite="2026-12-30T12:00"))
    assert s["etat_final"] == pytest.approx((0 + 1 + 1) / 3) and s["modifications"] == 1.0
    s = t.score_pair(TRUTH, _pred(objet="Autre"))
    assert s["etat_final"] == pytest.approx(2 / 3)
    s = t.score_pair(TRUTH, _pred(lots=[LOTS[0]]))
    assert s["etat_final"] == pytest.approx((1 + 1 + 0.5) / 3)


def test_date_null_equals_null_and_time_must_match():
    tr = {**TRUTH, "date_limite": None}
    assert t.score_pair(tr, _pred(date_limite=None))["etat_final"] == 1.0
    assert t.score_pair(tr, _pred(date_limite="2026-12-28T12:00"))["etat_final"] < 1.0
    assert t.score_pair(TRUTH, _pred(date_limite="2026-12-28"))["etat_final"] < 1.0


def test_modifications_f1_and_empty():
    wrong = _pred(modifications={"champs": ["date_limite", "objet"], "lots_ajoutes": [],
                                 "lots_supprimes": [], "lots_modifies": []})  # fmt: skip
    assert t.score_pair(TRUTH, wrong)["modifications"] == pytest.approx(0.5)  # tp1, p2, t2
    none_t = {**TRUTH, "modifications": []}
    empty = _pred(modifications={"champs": [], "lots_ajoutes": [], "lots_supprimes": [],
                                 "lots_modifies": []})  # fmt: skip
    assert t.score_pair(none_t, empty)["modifications"] == 1.0
    assert t.score_pair(none_t, _pred())["modifications"] == 0.0


def test_ids_normalised_and_bad_pred():
    p = _pred(modifications={"champs": [], "lots_ajoutes": [], "lots_supprimes": ["lot-0003"],
                             "lots_modifies": []})  # fmt: skip
    assert t.atoms_pred(p["modifications"]) == {"supp:LOT-0003"}
    for bad in (None, "x", {}):
        assert t.score_pair(TRUTH, bad)["score"] == 0.0


def test_evaluate_global_and_parts():
    recs = [{"idweb": "a", "verite": TRUTH}, {"idweb": "b", "verite": TRUTH}]
    rows = [
        {"idweb": "a", "pred": _pred(), "cost_usd": 1.0},
        {"idweb": "b", "pred": None, "error": "x"},
    ]
    ev = t.evaluate(recs, rows)
    assert [e["score"] for e in ev] == [1.0, 0.0] and ev[1]["error"] == "x"
    assert (
        t.v4_global(ev) == 0.5 and t.part_mean(ev, "etat_final") == 0.5 and t.v4_global([]) is None
    )


def test_build_params_and_schema():
    p = t.build_params("claude-haiku-5-5", "INIT", "RECT", effort="low", max_tokens=100)
    assert p["output_config"]["effort"] == "low" and p["max_tokens"] == 100
    assert p["system"][0]["cache_control"] == {"type": "ephemeral"}
    u = p["messages"][0]["content"]
    assert "INIT" in u and "RECT" in u and u.index("INIT") < u.index("RECT")
    sch = p["output_config"]["format"]["schema"]
    json.dumps(sch)
    assert set(sch["required"]) == {"date_limite", "objet", "lots", "modifications"}
    enum = sch["properties"]["modifications"]["properties"]["champs"]["items"]["enum"]
    assert enum == list(t.CHAMPS)
    reqs = t.batch_requests(
        "claude-haiku-5-5", [{"idweb": "r1", "texte_initial": "a", "texte_rectificatif": "b"}]
    )
    assert reqs[0]["custom_id"] == "r1"
