"""v4 : avis initial + rectificatif JOUE (eForms) -> état structuré, différences, vérité.

Le rectificatif est un avis eForms complet : sa vérité est l'état final (champs eForms du
rectificatif) ; les champs modifiés sont la différence entre les champs eForms des deux fichiers.
Atomes de modification : `champ:<nom>` (nom dans `v4_task.CHAMPS`), `ajout:<LOT>`, `supp:<LOT>`,
`mod:<LOT>` (lot présent des deux côtés dont le titre, la valeur ou les critères changent).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from boamp_eval import v3_avis as v3

_CPV_TAG = "ItemClassificationCode"


def _kids(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el if v3._ln(c) == name]  # noqa: SLF001


def _deadline(el: ET.Element) -> str | None:
    for per in el.iter():
        if v3._ln(per) != "TenderSubmissionDeadlinePeriod":  # noqa: SLF001
            continue
        d, t = v3._txt(v3._child(per, "EndDate")), v3._txt(v3._child(per, "EndTime"))  # noqa: SLF001
        if d:
            return f"{d[:10]}T{(t or '00:00')[:5]}"
    return None


def parse_notice(xml: bytes) -> dict | None:
    """État structuré d'un avis eForms ; None si ce n'en est pas un (ou sans lot exploitable)."""
    root = ET.fromstring(xml)  # noqa: S314 - XML public DILA, entrée de confiance du dépôt
    idweb = v3._txt(v3._find(root, "IDWEB"))  # noqa: SLF001
    notice = v3._find(root, "ContractNotice")  # noqa: SLF001
    html = v3._txt(v3._child(root, "HTML"))  # noqa: SLF001
    if not idweb or notice is None or not html:
        return None
    lots: dict[str, dict] = {}
    for el in _kids(notice, "ProcurementProjectLot"):
        t = v3.lot_truth(el)
        if not t["id"] or not t["titre"] or t["id"] in lots:
            return None
        lots[t["id"]] = {"titre": t["titre"], "valeur": t["valeur"], "criteres": t["criteres"],
                         "date_limite": _deadline(el)}  # fmt: skip
    if not lots:
        return None
    proj = next(iter(_kids(notice, "ProcurementProject")), None)
    dates = [x["date_limite"] for x in lots.values() if x["date_limite"]]
    base = base_names(notice)
    return {
        "idweb": idweb,
        "html": html,
        "lots": lots,
        "date_limite": min(dates) if dates else None,
        "objet": v3._txt(v3._child(proj, "Name")) if proj is not None else None,  # noqa: SLF001
        "cpv": sorted(
            v3._txt(x) or ""
            for x in (proj.iter() if proj is not None else [])
            if v3._ln(x) == _CPV_TAG
        ),  # fmt: skip
        "texte": v3.html_to_text(html),
        **base,
    }


def base_names(notice: ET.Element) -> dict:
    names = [
        v3._txt(v3._find(c, "Name"))
        for c in notice.iter()  # noqa: SLF001
        if v3._ln(c) == "Contact" and v3._find(c, "Name") is not None
    ]  # noqa: SLF001, fmt: skip
    pn = v3._find(notice, "PartyName")  # noqa: SLF001
    return {"contact_names": [n for n in names if n],
            "buyer": v3._txt(v3._find(pn, "Name")) if pn is not None else None}  # fmt: skip


def _crit(lot: dict) -> tuple:
    return tuple(sorted((c["libelle"], c["poids"]) for c in lot["criteres"]))


def diff(a: dict, b: dict) -> dict:
    """Différences structurées avis initial `a` -> rectificatif `b`."""
    atoms: set[str] = set()
    if a["date_limite"] != b["date_limite"]:
        atoms.add("champ:date_limite")
    if a["objet"] != b["objet"]:
        atoms.add("champ:objet")
    if a["cpv"] != b["cpv"]:
        atoms.add("champ:cpv")
    la, lb = a["lots"], b["lots"]
    atoms |= {f"supp:{k}" for k in la.keys() - lb.keys()}
    atoms |= {f"ajout:{k}" for k in lb.keys() - la.keys()}
    ambigu = False
    for k in la.keys() & lb.keys():
        x, y = la[k], lb[k]
        changed = False
        for name, flag in (("titre", "champ:titre_lot"), ("valeur", "champ:valeur_lot")):
            if x[name] != y[name]:
                atoms.add(flag)
                changed = True
        if _crit(x) != _crit(y):
            atoms.add("champ:criteres_lot")
            changed = True
        if changed:
            atoms.add(f"mod:{k}")
        if x["date_limite"] != y["date_limite"] and a["date_limite"] == b["date_limite"]:
            ambigu = True
    return {"atoms": sorted(atoms), "ambigu": ambigu}


def truth(b: dict, d: dict) -> dict:
    return {
        "date_limite": b["date_limite"], "objet": b["objet"],
        "lots": [{"id": k, "titre": v["titre"], "valeur": v["valeur"], "criteres": v["criteres"]}
                 for k, v in sorted(b["lots"].items())],
        "modifications": list(d["atoms"]),
    }  # fmt: skip


def eligible(a: dict | None, b: dict | None, *, max_chars: int, max_lots: int) -> bool:
    if not a or not b:
        return False
    d = diff(a, b)
    return (
        bool(d["atoms"]) and not d["ambigu"]
        and len(a["lots"]) <= max_lots and len(b["lots"]) <= max_lots
        and len(a["texte"]) + len(b["texte"]) <= max_chars
    )  # fmt: skip


def category(d: dict) -> str:
    """Strate de tirage : `date` si le seul changement est la date limite, sinon `autre`."""
    return "date" if d["atoms"] == ["champ:date_limite"] else "autre"
