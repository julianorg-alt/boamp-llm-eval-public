"""v4_build : ordre déterministe, liens, sélection par strate (hors réseau)."""

import json

from boamp_eval import v4_build as b
from tests.test_v4_pairs import L1, L2, notice

A = notice([L1, L2])
B_DATE = notice([L1, L2], deadline="2027-01-05+01:00|10:00:00+01:00")
B_OBJ = notice([L1, L2], obj="Autre objet")


def test_order_is_deterministic_and_seed_dependent():
    ids = ["26-1", "26-2", "26-3"]
    assert sorted(ids, key=b.order_key) == sorted(ids, key=b.order_key)
    assert b.order_key("26-1") != b.order_key("26-2")


def test_single_link_pairs_only_initial_targets():
    rect = [
        {"idweb": "r1", "dateparution": "2026-11-02", "annonce_lie": ["i1"]},
        {"idweb": "r2", "dateparution": "2026-11-02", "annonce_lie": ["i1", "i2"]},
        {"idweb": "r3", "dateparution": "2026-11-02", "annonce_lie": None},
        {"idweb": "r4", "dateparution": "2026-11-02", "annonce_lie": ["x"]},
    ]
    meta = {"i1": {"idweb": "i1", "etat": "INITIAL", "dateparution": "2026-10-20"},
            "x": {"idweb": "x", "etat": "RECTIFICATIF", "dateparution": "2026-10-20"}}  # fmt: skip
    got = b.link_pairs(rect, meta)
    assert [(p["rect"], p["initial"]) for p in got] == [("r1", "i1")]


def _items(n):
    return [{"rect": f"r{i}", "initial": f"i{i}", "date_rect": "2026-11-02", "date_initial": "2026-10-20"}
            for i in range(n)]  # fmt: skip


def test_select_fills_strata_in_order_and_skips_ineligible():
    items = _items(6)
    xml = {"i0": A, "r0": B_DATE, "i1": A, "r1": B_OBJ, "i2": A, "r2": A,  # r2 sans changement
           "i3": A, "r3": B_DATE, "i4": A, "r4": None, "i5": A, "r5": B_OBJ}  # fmt: skip
    quotas = {"dev": {"date": 1, "autre": 1}, "test": {"date": 1, "autre": 1}}
    out, st = b.select(items, quotas, lambda i, d: xml.get(i), max_chars=10_000, max_lots=30)
    assert [(r["idweb"], r["strate"]) for r in out["dev"]] == [("r0", "date"), ("r1", "autre")]
    assert [(r["idweb"], r["strate"]) for r in out["test"]] == [("r3", "date"), ("r5", "autre")]
    assert st["telechargement_echoue"] == 1 and st["ineligible"] == 1
    r = out["dev"][0]
    assert r["idweb_initial"] == "i0" and r["verite"]["modifications"] == ["champ:date_limite"]
    assert "Texte" in r["texte_initial"] and "Texte" in r["texte_rectificatif"]
    json.dumps(r)


def test_select_stops_when_quotas_full():
    items = _items(6)
    xml = {f"{k}{i}": (A if k == "i" else B_DATE) for i in range(6) for k in "ir"}
    out, st = b.select(
        items,
        {"dev": {"date": 1, "autre": 0}, "test": {"date": 1, "autre": 0}},
        lambda i, d: xml[i],
        max_chars=10_000,
        max_lots=30,
    )
    assert len(out["dev"]) == 1 and len(out["test"]) == 1 and st["examines"] == 2
