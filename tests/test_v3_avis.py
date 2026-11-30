"""v3 : parsing XML DILA, texte publié, vérité par lot (hors réseau, fixture synthétique)."""

import pytest

from boamp_eval import v3_avis as v

XML = """<?xml version="1.0" encoding="UTF-8"?>
<jo:ann xmlns:jo="http://boamp.journal-officiel.gouv.fr/XML/3.2.5">
<DONNEES><EFORMS><ContractNotice xmlns:cac="urn:cac" xmlns:cbc="urn:cbc" xmlns:efac="urn:efac"
 xmlns:efbc="urn:efbc" xmlns:ext="urn:ext">
 <efac:Organization><cac:Contact><cbc:Name>Jean Dupont</cbc:Name></cac:Contact></efac:Organization>
 <cac:ProcurementProjectLot><cbc:ID>LOT-0001</cbc:ID>
  <cac:ProcurementProject><cbc:Name>Lot 1 - Maçonnerie</cbc:Name>
   <cac:RequestedTenderTotal><ext:X><efbc:FrameworkMaximumAmount currencyID="EUR">600000</efbc:FrameworkMaximumAmount></ext:X></cac:RequestedTenderTotal>
  </cac:ProcurementProject>
  <cac:TenderingTerms><cac:AwardingTerms><cac:AwardingCriterion>
   <cac:SubordinateAwardingCriterion><cbc:Description>Prix : 70%</cbc:Description></cac:SubordinateAwardingCriterion>
   <cac:SubordinateAwardingCriterion><cbc:Description>Valeur technique : 30 points</cbc:Description></cac:SubordinateAwardingCriterion>
  </cac:AwardingCriterion></cac:AwardingTerms></cac:TenderingTerms>
 </cac:ProcurementProjectLot>
 <cac:ProcurementProjectLot><cbc:ID>LOT-0002</cbc:ID>
  <cac:ProcurementProject><cbc:Name>Lot 2 - Peinture</cbc:Name></cac:ProcurementProject>
 </cac:ProcurementProjectLot>
</ContractNotice></EFORMS></DONNEES>
<GESTION><REFERENCE><IDWEB>26-1</IDWEB></REFERENCE></GESTION>
<HTML><![CDATA[<?xml version="1.0"?><!DOCTYPE html PUBLIC "x" "y"><html><head><style>.a{color:red}</style><title>t</title></head>
<body><div>Lot&nbsp;1</div><div><span>Prix : 70%</span></div><p>Contact : Jean Dupont, a@b.fr, 01 02 03 04 05</p></body></html>]]></HTML>
</jo:ann>""".encode()


def test_xml_url():
    assert v.xml_url("26-1", "2026-11-20") == f"{v.DILA_BASE}/2026/11/20/26-1.xml"


def test_html_to_text_strips_style_and_tags():
    t = v.html_to_text(
        "<html><head><style>x{}</style></head><body><div>A</div><li>B  C</li></body></html>"
    )
    assert t == "A\nB C"


@pytest.mark.parametrize(
    "label,w",
    [
        ("Prix : 70%", 70.0),
        ("Qualité 12,5 %", 12.5),
        ("Technique : 30 points", 30.0),
        ("Sans poids", None),
    ],
)
def test_parse_weight(label, w):
    assert v.parse_weight(label) == w


def test_parse_avis_truth():
    a = v.parse_avis(XML)
    assert a["idweb"] == "26-1" and len(a["lots"]) == 2
    l1, l2 = a["lots"]
    assert l1 == {
        "id": "LOT-0001",
        "titre": "Lot 1 - Maçonnerie",
        "valeur": 600000.0,
        "criteres": [
            {"libelle": "Prix : 70%", "poids": 70.0},
            {"libelle": "Valeur technique : 30 points", "poids": 30.0},
        ],
    }
    assert l2["valeur"] is None and l2["criteres"] == []
    assert a["contact_names"] == ["Jean Dupont"]


def test_eligible_bounds():
    a = v.parse_avis(XML)
    assert v.eligible(a, min_lots=2, max_lots=5)
    assert not v.eligible(a, min_lots=3, max_lots=5)
    assert not v.eligible(a, min_lots=1, max_lots=1)
    assert not v.eligible(None, min_lots=1, max_lots=5)


def test_non_eforms_is_none():
    assert v.parse_avis(b"<jo:ann xmlns:jo='u'><DONNEES><FNSimple/></DONNEES></jo:ann>") is None


def test_build_record_masks_pii():
    r = v.build_record(v.parse_avis(XML), famille="JOUE", date_parution="2026-11-20")
    assert "@" not in r["texte"] and "01 02 03" not in r["texte"] and "Dupont" not in r["texte"]
    assert "color" not in r["texte"] and r["n_lots"] == 2
