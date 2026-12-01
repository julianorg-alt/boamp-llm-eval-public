"""v4_run / report_v4 : estimation, garde-fou budget, comparaisons (hors réseau)."""

import json

import pytest

from boamp_eval import batch, report_v4, v4_run, v4_task
from boamp_eval.costs import BudgetExceededError, CostLedger


class FakeClient:
    def __init__(self):
        self.created = None

    def count_tokens(self, params):
        return 1000

    def create_batch(self, reqs):
        self.created = reqs
        return {"id": "b1", "created_at": "2026-11-30T00:00:00Z"}


RECS = [
    {"idweb": "a", "texte_initial": "x", "texte_rectificatif": "x2"},
    {"idweb": "b", "texte_initial": "y", "texte_rectificatif": "y2"},
]


def test_estimate_worst_case_batch_rate():
    e = v4_run.estimate(FakeClient(), "claude-opus-5-5", RECS, max_tokens=1000, effort="low")
    assert e.n == 2 and e.input_tokens == 2 * (1000 + batch.SCHEMA_MARGIN_TOKENS)
    assert e.output_tokens == 2000
    assert e.usd == pytest.approx((e.input_tokens * 4 + e.output_tokens * 20) / 1e6 * 0.5)


def test_submit_refuses_over_cap(tmp_path):
    led = CostLedger(tmp_path / "l.json", cap_usd=0.001)
    c = FakeClient()
    with pytest.raises(BudgetExceededError):
        v4_run.submit(c, "claude-opus-5-5", RECS, led, max_tokens=1000, effort="low")
    assert c.created is None
    led2 = CostLedger(tmp_path / "l2.json", cap_usd=5)
    v4_run.submit(c, "claude-haiku-5-5", RECS, led2, max_tokens=1000, effort="low")
    assert [r["custom_id"] for r in c.created] == ["a", "b"]


def test_v4_test_is_freeze_guarded(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        v4_run.load("v4-test")
    (tmp_path / "data").mkdir()
    (tmp_path / "data/v4-dev.jsonl").write_text(json.dumps({"idweb": "a"}) + "\n")
    assert v4_run.load("v4-dev") == [{"idweb": "a"}]


def _ev(scores):
    return [
        {
            "idweb": str(i),
            "score": s,
            "etat_final": s,
            "modifications": s,
            "error": None,
            "cost_usd": 0.0,
        }
        for i, s in enumerate(scores)
    ]


def test_compare_bonferroni_and_tie():
    ev = {"h": _ev([0.2] * 30), "s": _ev([0.5] * 30), "o": _ev([0.5] * 30)}
    res = {(r["a"], r["b"]): r for r in report_v4.compare(ev, n_boot=200)}
    assert len(res) == 3 and res[("h", "o")]["significatif"] and not res[("o", "s")]["significatif"]
    assert res[("h", "o")]["niveau"] == pytest.approx(1 - 0.05 / 3)
    assert report_v4.summary(ev, n_boot=50)["h"]["score"]["moy"] == pytest.approx(0.2)


def test_freeze_for_includes_v4():
    assert "v4-test" in batch.FREEZE_FOR and v4_task.v4_global([]) is None


def test_inventions_counts():
    truth = {"date_limite": None, "objet": "x", "lots": [{"id": "LOT-0001"}],
             "modifications": ["champ:date_limite", "supp:LOT-0002"]}  # fmt: skip
    pred = {"date_limite": "2026-12-01T10:00", "lots": [{"id": "LOT-0001"}, {"id": "LOT-0009"}],
            "modifications": {"champs": ["date_limite", "cpv"], "lots_ajoutes": [],
                              "lots_supprimes": [], "lots_modifies": []}}  # fmt: skip
    assert report_v4.inventions(truth, pred) == {"lots_inventes": 1, "date_inventee": 1,
                                                 "atomes_faux": 1, "atomes_omis": 1}  # fmt: skip
    assert report_v4.inventions(truth, None) == {"lots_inventes": 0, "date_inventee": 0,
                                                 "atomes_faux": 0, "atomes_omis": 2}  # fmt: skip
