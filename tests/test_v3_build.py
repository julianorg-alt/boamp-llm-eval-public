"""v3_build : ordre déterministe, sélection, rejets (hors réseau)."""

import json

from boamp_eval import v3_build as b
from tests.test_v3_avis import XML as XML2  # 2 lots : sous la borne min=3


def test_order_is_deterministic_and_seed_dependent():
    ids = ["26-1", "26-2", "26-3"]
    a = sorted(ids, key=b.order_key)
    assert a == sorted(ids, key=b.order_key)
    assert b.order_key("26-1") != b.order_key("26-2")


def test_select_stats_and_exclusion():
    items = [{"idweb": "a", "dateparution": "2026-11-26"}, {"idweb": "b", "dateparution": "2026-11-26"},
             {"idweb": "c", "dateparution": "2026-11-26"}, {"idweb": "d", "dateparution": "2026-11-26"}]  # fmt: skip
    data = {"a": None, "b": b"<x/>", "c": XML2}
    recs, st = b.select(items, 5, lambda it: data.get(it["idweb"]), {"d"}, min_lots=2, max_lots=5)
    assert len(recs) == 1 and recs[0]["idweb"] == "26-1"
    assert st["telechargement_echoue"] == 1 and st["non_eforms_ou_sans_html"] == 1
    assert st["deja_utilise"] == 1
    _, st2 = b.select(items[2:3], 5, lambda it: XML2, set(), min_lots=3, max_lots=5)
    assert st2["hors_bornes_lots"] == 1


def test_select_stops_at_n():
    items = [{"idweb": str(i), "dateparution": "2026-11-26"} for i in range(5)]
    recs, st = b.select(items, 2, lambda it: XML2, set(), min_lots=2, max_lots=5)
    assert len(recs) == 2 and st["examines"] == 2


def test_fetch_xml_caches_and_swallows_errors(tmp_path):
    calls = []

    def ok(url):
        calls.append(url)
        return b"<a/>"

    assert b.fetch_xml("26-1", "2026-11-26", tmp_path, ok) == b"<a/>"
    assert b.fetch_xml("26-1", "2026-11-26", tmp_path, lambda u: 1 / 0) == b"<a/>"  # cache
    assert len(calls) == 1 and calls[0].endswith("/2026/11/26/26-1.xml")

    def boom(url):
        raise OSError("404")

    assert b.fetch_xml("26-2", "2026-11-26", tmp_path, boom) is None


def test_used_ids_ignores_v3(tmp_path):
    (tmp_path / "dev.jsonl").write_text(json.dumps({"idweb": "x"}) + "\n")
    (tmp_path / "v3-dev.jsonl").write_text(json.dumps({"idweb": "y"}) + "\n")
    assert b.used_ids(tmp_path) == {"x"}
