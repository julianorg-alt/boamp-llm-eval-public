"""v3 : avis BOAMP bruts (XML publié par la DILA) -> texte publié + vérité par lot.

Entrée du modèle : le HTML publié de l'avis (balise `<HTML>` du fichier XML), converti en texte
par suppression des balises et des feuilles de style, sans reformulation ni reconstruction.
Vérité : lots eForms du bloc `<DONNEES>` du même fichier (identifiant, titre, valeur, critères).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from boamp_eval.pii import Masker

DILA_BASE = "https://echanges.dila.gouv.fr/OPENDATA/BOAMP"
_WEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:%|points?\b|pts?\b)", re.IGNORECASE)
_VALUE_TAGS = ("EstimatedOverallContractAmount", "FrameworkMaximumAmount")


def xml_url(idweb: str, date_parution: str) -> str:
    y, m, d = date_parution[:10].split("-")
    return f"{DILA_BASE}/{y}/{m}/{d}/{idweb}.xml"


def _ln(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _child(el: ET.Element, name: str) -> ET.Element | None:
    return next((c for c in el if _ln(c) == name), None)


def _txt(el: ET.Element | None) -> str | None:
    t = (el.text or "").strip() if el is not None else ""
    return t or None


def _find(el: ET.Element, name: str) -> ET.Element | None:
    return next((e for e in el.iter() if _ln(e) == name), None)


class _Text(HTMLParser):
    SKIP = {"style", "script", "head", "title"}
    BLOCK = {"div", "p", "li", "ul", "ol", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6", "table"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):  # noqa: ARG002
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    html = re.sub(r"^\s*<\?xml[^>]*\?>", "", html)
    html = re.sub(r"<!DOCTYPE[^>]*>", "", html, flags=re.IGNORECASE)
    p = _Text()
    p.feed(html)
    lines = (re.sub(r"[ \t ]+", " ", ln).strip() for ln in "".join(p.out).split("\n"))
    return "\n".join(ln for ln in lines if ln)


def parse_weight(label: str | None) -> float | None:
    """Pondération écrite à la fin du libellé (« Prix : 70% »), sinon None."""
    m = list(_WEIGHT.finditer(label or ""))
    return float(m[-1].group(1).replace(",", ".")) if m else None


def _num(s: str | None) -> float | None:
    try:
        return float(s) if s is not None else None
    except ValueError:
        return None


def lot_truth(lot: ET.Element) -> dict:
    proj = _child(lot, "ProcurementProject")
    value = None
    if proj is not None:
        for tag in _VALUE_TAGS:
            value = _num(_txt(_find(proj, tag)))
            if value is not None:
                break
    crit = []
    for sub in lot.iter():
        if _ln(sub) != "SubordinateAwardingCriterion":
            continue
        label = _txt(_child(sub, "Description"))
        pn = _num(_txt(_find(sub, "ParameterNumeric")))
        crit.append({"libelle": label, "poids": pn if pn is not None else parse_weight(label)})
    return {
        "id": _txt(_child(lot, "ID")),
        "titre": _txt(_child(proj, "Name")) if proj is not None else None,
        "valeur": value,
        "criteres": [c for c in crit if c["libelle"]],
    }


def parse_avis(xml: bytes) -> dict | None:
    """None si l'avis n'est pas un eForms (JOUE) exploitable."""
    root = ET.fromstring(xml)  # noqa: S314 - XML public DILA, entrée de confiance du dépôt
    idweb = _txt(_find(root, "IDWEB"))
    notice = _find(root, "ContractNotice")
    html = _txt(_child(root, "HTML"))
    if not idweb or notice is None or not html:
        return None
    lots = [lot_truth(e) for e in notice if _ln(e) == "ProcurementProjectLot"]
    names = [
        _txt(_find(c, "Name"))
        for c in notice.iter()
        if _ln(c) == "Contact" and _find(c, "Name") is not None
    ]
    pn = _find(notice, "PartyName")
    buyer = _txt(_find(pn, "Name")) if pn is not None else None
    return {"idweb": idweb, "html": html, "lots": lots,
            "contact_names": [n for n in names if n], "buyer": buyer}  # fmt: skip


def eligible(avis: dict | None, *, min_lots: int, max_lots: int) -> bool:
    if not avis:
        return False
    lots = avis["lots"]
    ids = [x["id"] for x in lots]
    return (
        min_lots <= len(lots) <= max_lots
        and all(ids)
        and len(set(ids)) == len(ids)
        and all(x["titre"] for x in lots)
    )


def build_record(avis: dict, *, famille: str, date_parution: str) -> dict:
    masker = Masker(avis["contact_names"], keep=[avis["buyer"] or ""])
    return {
        "idweb": avis["idweb"],
        "famille": famille,
        "date_parution": date_parution,
        "n_lots": len(avis["lots"]),
        "texte": masker.mask(html_to_text(avis["html"])),
        "verite": {"lots": masker.mask_obj(avis["lots"])},
    }
