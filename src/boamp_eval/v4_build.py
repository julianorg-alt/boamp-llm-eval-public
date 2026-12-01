"""Jeu v4 : paires avis initial + rectificatif JOUE (eForms), vérité = état final et modifications.

Sélection pré-enregistrée : rectificatifs JOUE `appeloffre/standard` parus dans la fenêtre, à lien
`annonce_lie` unique vers un avis INITIAL ; triés par SHA-256(graine + ":" + idweb du rectificatif) ;
on parcourt cet ordre une seule fois, on télécharge les deux XML (dump DILA), on garde les paires
éligibles (au moins un changement structuré, pas de date de lot ambiguë, <= MAX_LOTS lots,
<= MAX_CHARS caractères pour les deux textes) et on remplit les quotas par strate (`date` : seul
changement = date limite ; `autre` : au moins un autre changement), d'abord dev puis test.
Aucun choix manuel, aucun regard sur les scores.

Usage : uv run python -m boamp_eval.v4_build
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from boamp_eval import v3_avis, v4_pairs
from boamp_eval.client import BASE_URL, BoampClient
from boamp_eval.pii import Masker, find_residual_pii
from boamp_eval.v3_build import _retry_get

SEED = "boamp-v4-20261130"
WINDOW = ("2026-09-01", "2026-11-29")
MAX_LOTS = 30
MAX_CHARS = 60_000
QUOTAS = {"dev": {"date": 2, "autre": 2}, "test": {"date": 30, "autre": 30}}
RECT_WHERE = ("etat='RECTIFICATIF' AND famille='JOUE' AND nature_categorise='appeloffre/standard'"
              " AND dateparution>='{a}' AND dateparution<='{b}'")  # fmt: skip


def order_key(idweb: str, seed: str = SEED) -> str:
    return hashlib.sha256(f"{seed}:{idweb}".encode()).hexdigest()


def _all(client: BoampClient, where: str, select: str) -> list[dict]:
    out: dict[str, dict] = {}
    offset = 0
    while True:
        page = client.records(where=where, select=select, limit=100, offset=offset,
                              order_by="idweb")  # fmt: skip
        out.update({r["idweb"]: r for r in page["results"]})
        offset += 100
        if offset >= page["total_count"] or offset >= 10000:
            break
    return list(out.values())


def rectificatifs(client: BoampClient, start: str, end: str) -> list[dict]:
    """Une fenêtre à la fois (la pagination Explore s'arrête à 10 000 enregistrements)."""
    return _all(client, RECT_WHERE.format(a=start, b=end), "idweb,dateparution,annonce_lie")


def initiaux(client: BoampClient, ids: list[str]) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    for i in range(0, len(ids), 50):
        chunk = ",".join(f"'{x}'" for x in ids[i : i + 50])
        where = f"idweb in ({chunk}) AND famille='JOUE' AND nature_categorise='appeloffre/standard'"
        meta.update({r["idweb"]: r for r in _all(client, where, "idweb,dateparution,etat")})
    return meta


def link_pairs(rect: list[dict], meta: dict[str, dict]) -> list[dict]:
    out = []
    for r in rect:
        lie = r.get("annonce_lie") or []
        m = meta.get(lie[0]) if len(lie) == 1 else None
        if m and m.get("etat") == "INITIAL":
            out.append({"rect": r["idweb"], "initial": m["idweb"], "date_rect": r["dateparution"],
                        "date_initial": m["dateparution"]})  # fmt: skip
    return sorted(out, key=lambda p: order_key(p["rect"]))


def fetch_xml(idweb: str, date: str, cache: Path,
              transport: Callable[[str], bytes] = _retry_get) -> bytes | None:  # fmt: skip
    path = cache / f"{idweb}.xml"
    if path.exists():
        return path.read_bytes()
    try:
        body = transport(v3_avis.xml_url(idweb, date))
    except Exception:  # noqa: BLE001 - 404 ou réseau : paire écartée, comptée dans le manifeste
        return None
    cache.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return body


def build_record(item: dict, a: dict, b: dict, d: dict) -> dict:
    masker = Masker(
        a["contact_names"] + b["contact_names"], keep=[a["buyer"] or "", b["buyer"] or ""]
    )
    return {
        "idweb": item["rect"], "idweb_initial": item["initial"], "famille": "JOUE",
        "date_parution": item["date_rect"], "strate": v4_pairs.category(d),
        "n_lots_initial": len(a["lots"]), "n_lots_final": len(b["lots"]),
        "texte_initial": masker.mask(a["texte"]), "texte_rectificatif": masker.mask(b["texte"]),
        "verite": masker.mask_obj(v4_pairs.truth(b, d)),
    }  # fmt: skip


def select(items: list[dict], quotas: dict[str, dict[str, int]], fetch: Callable[[str, str], bytes | None],
           *, max_chars: int = MAX_CHARS, max_lots: int = MAX_LOTS) -> tuple[dict, dict]:  # fmt: skip
    """Un seul passage dans l'ordre du pool ; le dev se remplit avant le test, par strate."""
    out: dict[str, list[dict]] = {"dev": [], "test": []}
    cnt = {s: {"date": 0, "autre": 0} for s in out}
    st = {"examines": 0, "telechargement_echoue": 0, "non_eforms": 0, "ineligible": 0}
    for it in items:
        if all(cnt[s][k] >= quotas[s][k] for s in out for k in ("date", "autre")):
            break
        st["examines"] += 1
        xa, xb = fetch(it["initial"], it["date_initial"]), fetch(it["rect"], it["date_rect"])
        if xa is None or xb is None:
            st["telechargement_echoue"] += 1
            continue
        a, b = v4_pairs.parse_notice(xa), v4_pairs.parse_notice(xb)
        if a is None or b is None:
            st["non_eforms"] += 1
            continue
        if not v4_pairs.eligible(a, b, max_chars=max_chars, max_lots=max_lots):
            st["ineligible"] += 1
            continue
        d = v4_pairs.diff(a, b)
        k = v4_pairs.category(d)
        for s in ("dev", "test"):
            if cnt[s][k] < quotas[s][k]:
                out[s].append(build_record(it, a, b, d))
                cnt[s][k] += 1
                break
    return out, st


def assert_no_pii(records: list[dict]) -> None:
    bad = [(r["idweb"], x) for r in records for x in
           (find_residual_pii(r["texte_initial"]) + find_residual_pii(r["texte_rectificatif"]))]  # fmt: skip
    if bad:
        raise SystemExit(f"PII résiduelle : {bad[:3]}")


def _write(path: Path, records: list[dict]) -> str:
    lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(out_dir: str = "data", cache: str = "data/raw") -> None:
    client = BoampClient(cache_dir=cache, transport=_retry_get)
    rect: dict[str, dict] = {}
    for a, b in (
        ("2026-09-01", "2026-09-30"),
        ("2026-10-01", "2026-10-31"),
        ("2026-11-01", WINDOW[1]),
    ):
        rect.update({r["idweb"]: r for r in rectificatifs(client, a, b)})
    ids = sorted({x for r in rect.values() for x in (r.get("annonce_lie") or [])})
    pairs = link_pairs(list(rect.values()), initiaux(client, ids))
    xml_cache = Path(cache) / "v4-xml"
    out, st = select(pairs, QUOTAS, lambda i, d: fetch_xml(i, d, xml_cache))
    for rs in out.values():
        assert_no_pii(rs)
    o = Path(out_dir)
    sha = {f"v4-{k}": _write(o / f"v4-{k}.jsonl", rs) for k, rs in out.items()}
    manifest = {"version": 4, "date_extraction": datetime.now(UTC).strftime("%Y-%m-%d"),
                "source_pool": BASE_URL, "source_xml": v3_avis.DILA_BASE, "seed": SEED,
                "fenetre": list(WINDOW), "rectificatifs_joue": len(rect), "paires_lien_unique": len(pairs),
                "bornes": {"max_lots": MAX_LOTS, "max_caracteres": MAX_CHARS}, "quotas": QUOTAS,
                "n_dev": len(out["dev"]), "n_test": len(out["test"]), "rejets": st, "sha256": sha}  # fmt: skip
    (o / "manifest-v4.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: manifest[k]
                for k in ("rectificatifs_joue", "paires_lien_unique", "n_dev", "n_test", "rejets")
            }
        )
    )


if __name__ == "__main__":
    main()
