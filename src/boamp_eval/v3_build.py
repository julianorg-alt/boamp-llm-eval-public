"""Jeu v3 : avis JOUE (eForms) multi-lots, texte publié brut DILA, vérité par lot.

Sélection pré-enregistrée : pool = avis JOUE `appeloffre/standard` INITIAL parus dans la fenêtre,
triés par SHA-256(graine + ":" + idweb) ; on parcourt cet ordre, on télécharge le XML (dump DILA)
et on garde les avis éligibles (MIN_LOTS..MAX_LOTS lots, identifiants distincts, titres présents)
jusqu'à N_DEV puis N_TEST. Aucun choix manuel, aucun regard sur les scores.

Usage : uv run python -m boamp_eval.v3_build --n-dev 5 --n-test 80 [--dev-only]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from boamp_eval import build, v3_avis
from boamp_eval.client import BASE_URL, BoampClient, _http_get


def _retry_get(url: str, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            return _http_get(url)
        except (
            OSError
        ):  # URLError en est une sous-classe ; 404 (HTTPError) aussi : peu de tentatives
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))
    raise AssertionError


SEED = "boamp-v3-20261130"
START = "2026-11-25"
MIN_LOTS, MAX_LOTS = 3, 30
FAMILLE = "JOUE"


def order_key(idweb: str, seed: str = SEED) -> str:
    return hashlib.sha256(f"{seed}:{idweb}".encode()).hexdigest()


def pool(client: BoampClient, start: str, end: str | None = None) -> list[dict]:
    where = f"{build.BASE_WHERE} AND famille='{FAMILLE}' AND dateparution>='{start}'"
    if end:
        where += f" AND dateparution<='{end}'"
    out: dict[str, dict] = {}
    offset = 0
    while True:
        page = client.records(where=where, select="idweb,dateparution", limit=100,
                              offset=offset, order_by="idweb")  # fmt: skip
        out.update({r["idweb"]: r for r in page["results"]})
        offset += 100
        if offset >= page["total_count"] or offset >= 10000:
            break
    return sorted(out.values(), key=lambda r: order_key(r["idweb"]))


def fetch_xml(idweb: str, date: str, cache: Path,
              transport: Callable[[str], bytes] = _retry_get) -> bytes | None:  # fmt: skip
    path = cache / f"{idweb}.xml"
    if path.exists():
        return path.read_bytes()
    try:
        body = transport(v3_avis.xml_url(idweb, date))
    except Exception:  # noqa: BLE001 - 404 ou réseau : l'avis est écarté, noté dans le manifeste
        return None
    cache.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return body


def select(items: list[dict], n: int, fetch: Callable[[dict], bytes | None],
           exclude: set[str] = frozenset(), *, min_lots: int = MIN_LOTS,
           max_lots: int = MAX_LOTS) -> tuple[list[dict], dict]:  # fmt: skip
    """Premiers avis éligibles dans l'ordre du pool ; renvoie (records, stats de rejet)."""
    recs: list[dict] = []
    stats = {"examines": 0, "telechargement_echoue": 0, "non_eforms_ou_sans_html": 0,
             "hors_bornes_lots": 0, "deja_utilise": 0}  # fmt: skip
    for it in items:
        if len(recs) >= n:
            break
        if it["idweb"] in exclude:
            stats["deja_utilise"] += 1
            continue
        stats["examines"] += 1
        xml = fetch(it)
        if xml is None:
            stats["telechargement_echoue"] += 1
            continue
        avis = v3_avis.parse_avis(xml)
        if avis is None:
            stats["non_eforms_ou_sans_html"] += 1
            continue
        if not v3_avis.eligible(avis, min_lots=min_lots, max_lots=max_lots):
            stats["hors_bornes_lots"] += 1
            continue
        recs.append(v3_avis.build_record(avis, famille=FAMILLE, date_parution=it["dateparution"]))
    return recs, stats


def assert_no_pii(records: list[dict]) -> None:
    from boamp_eval.pii import find_residual_pii

    bad = [(r["idweb"], find_residual_pii(r["texte"])) for r in records
           if find_residual_pii(r["texte"])]  # fmt: skip
    if bad:
        raise SystemExit(f"PII résiduelle : {bad[:3]}")


def _write(path: Path, records: list[dict]) -> str:
    lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def used_ids(data_dir: Path) -> set[str]:
    ids: set[str] = set()
    for f in data_dir.glob("*.jsonl"):
        if f.name.startswith("v3-"):
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                ids.add(json.loads(line).get("idweb", ""))
    return ids


def main(n_dev: int, n_test: int, *, end: str | None = None, dev_only: bool = False,
         out_dir: str = "data", cache: str = "data/raw") -> None:  # fmt: skip
    out = Path(out_dir)
    client = BoampClient(cache_dir=cache, transport=_retry_get)
    items = pool(client, START, end)
    xml_cache = Path(cache) / "v3-xml"
    date = {r["idweb"]: r["dateparution"] for r in items}

    def fetch(it: dict) -> bytes | None:
        return fetch_xml(it["idweb"], date[it["idweb"]], xml_cache)

    excl = used_ids(out)
    dev, st_dev = select(items, n_dev, fetch, excl)
    out.mkdir(parents=True, exist_ok=True)
    assert_no_pii(dev)
    sha = {"v3-dev": _write(out / "v3-dev.jsonl", dev)}
    manifest: dict = {"version": 3, "date_extraction": datetime.now(UTC).strftime("%Y-%m-%d"),
                      "source_pool": BASE_URL, "source_xml": v3_avis.DILA_BASE, "seed": SEED,
                      "fenetre": [START, end], "taille_pool": len(items),
                      "bornes_lots": [MIN_LOTS, MAX_LOTS], "n_dev": len(dev),
                      "rejets_dev": st_dev}  # fmt: skip
    if not dev_only:
        taken = excl | {r["idweb"] for r in dev}
        rest = [i for i in items if i["idweb"] not in {r["idweb"] for r in dev}]
        test, st_test = select(rest, n_test, fetch, taken)
        assert_no_pii(test)
        sha["v3-test"] = _write(out / "v3-test.jsonl", test)
        manifest |= {"n_test": len(test), "rejets_test": st_test,
                     "lots_test": sum(r["n_lots"] for r in test),
                     "caracteres_test": sum(len(r["texte"]) for r in test)}  # fmt: skip
    manifest["sha256"] = sha
    (out / "manifest-v3.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in manifest.items() if k.startswith(("n_", "taille", "lots", "car"))}
        )
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-dev", type=int, default=5)
    ap.add_argument("--n-test", type=int, default=80)
    ap.add_argument("--end", default=None)
    ap.add_argument("--dev-only", action="store_true")
    a = ap.parse_args()
    main(a.n_dev, a.n_test, end=a.end, dev_only=a.dev_only)
