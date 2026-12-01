"""v4 : parsing d'un avis eForms (état structuré) et différences avis initial / rectificatif."""

from boamp_eval import v4_pairs as p


def notice(lots, deadline="2026-12-28+01:00|12:00:00+01:00", obj="Travaux", cpv="45000000"):
    body = ""
    for lid, titre, val, crit in lots:
        v = (
            (
                f'<cac:RequestedTenderTotal><ext:X><efbc:FrameworkMaximumAmount currencyID="EUR">{val}'
                "</efbc:FrameworkMaximumAmount></ext:X></cac:RequestedTenderTotal>"
            )
            if val
            else ""
        )
        c = "".join(
            f"<cac:SubordinateAwardingCriterion><cbc:Description>{x}</cbc:Description>"
            "</cac:SubordinateAwardingCriterion>"
            for x in crit
        )
        d, h = deadline.split("|")
        body += (
            f"<cac:ProcurementProjectLot><cbc:ID>{lid}</cbc:ID><cac:ProcurementProject>"
            f"<cbc:Name>{titre}</cbc:Name>{v}</cac:ProcurementProject>"
            f"<cac:TenderingProcess><cac:TenderSubmissionDeadlinePeriod><cbc:EndDate>{d}</cbc:EndDate>"
            f"<cbc:EndTime>{h}</cbc:EndTime></cac:TenderSubmissionDeadlinePeriod></cac:TenderingProcess>"
            f"<cac:TenderingTerms><cac:AwardingTerms><cac:AwardingCriterion>{c}</cac:AwardingCriterion>"
            "</cac:AwardingTerms></cac:TenderingTerms></cac:ProcurementProjectLot>"
        )
    return (
        '<?xml version="1.0"?><jo:ann xmlns:jo="u"><DONNEES><EFORMS><ContractNotice xmlns:cac="c" '
        'xmlns:cbc="b" xmlns:efac="e" xmlns:efbc="f" xmlns:ext="x">'
        f"<cac:ProcurementProject><cbc:Name>{obj}</cbc:Name><cac:MainCommodityClassification>"
        f"<cbc:ItemClassificationCode>{cpv}</cbc:ItemClassificationCode></cac:MainCommodityClassification>"
        f"</cac:ProcurementProject>{body}</ContractNotice></EFORMS></DONNEES>"
        "<GESTION><REFERENCE><IDWEB>26-1</IDWEB></REFERENCE></GESTION>"
        "<HTML><![CDATA[<html><body><div>Texte</div></body></html>]]></HTML></jo:ann>"
    ).encode()


L1 = ("LOT-0001", "Lot 1 - A", "1000", ["Prix : 60%", "Technique : 40%"])
L2 = ("LOT-0002", "Lot 2 - B", None, [])
L3 = ("LOT-0003", "Lot 3 - C", "500", [])


def test_parse_notice_state():
    n = p.parse_notice(notice([L1, L2]))
    assert n["idweb"] == "26-1" and n["objet"] == "Travaux" and n["cpv"] == ["45000000"]
    assert n["date_limite"] == "2026-12-28T12:00" and sorted(n["lots"]) == ["LOT-0001", "LOT-0002"]
    assert n["lots"]["LOT-0001"]["valeur"] == 1000.0
    assert n["lots"]["LOT-0001"]["criteres"][0] == {"libelle": "Prix : 60%", "poids": 60.0}
    assert "Texte" in n["texte"]


def test_deadline_is_earliest_over_lots():
    xml = notice([L1], deadline="2026-12-28+01:00|12:00:00+01:00")
    assert p.parse_notice(xml)["date_limite"] == "2026-12-28T12:00"
    assert p.parse_notice(notice([L1, L2]))["date_limite"] == "2026-12-28T12:00"


def test_parse_none_when_not_eforms():
    assert p.parse_notice(b"<a><HTML>x</HTML></a>") is None


def test_diff_date_only_and_none():
    a = p.parse_notice(notice([L1, L2]))
    assert p.diff(a, a)["atoms"] == []
    b = p.parse_notice(notice([L1, L2], deadline="2027-01-05+01:00|10:00:00+01:00"))
    assert p.diff(a, b)["atoms"] == ["champ:date_limite"]


def test_diff_lots_added_removed_modified():
    a = p.parse_notice(notice([L1, L2, L3]))
    b = p.parse_notice(notice([("LOT-0001", "Lot 1 - A bis", "1000", ["Prix : 60%", "Technique : 40%"]),
                               L2, ("LOT-0004", "Lot 4 - D", None, [])]))  # fmt: skip
    d = p.diff(a, b)
    assert set(d["atoms"]) == {"champ:titre_lot", "supp:LOT-0003", "ajout:LOT-0004", "mod:LOT-0001"}
    assert d["ambigu"] is False


def test_diff_value_criteria_object_cpv():
    a = p.parse_notice(notice([L1]))
    b = p.parse_notice(notice([("LOT-0001", "Lot 1 - A", "2000", ["Prix : 70%", "Technique : 30%"])],
                              obj="Autre", cpv="45100000"))  # fmt: skip
    assert set(p.diff(a, b)["atoms"]) == {
        "champ:valeur_lot",
        "champ:criteres_lot",
        "champ:objet",
        "champ:cpv",
        "mod:LOT-0001",
    }


def test_diff_lot_only_deadline_is_ambiguous():
    a = p.parse_notice(notice([L1, L2]))
    b = p.parse_notice(notice([L1, L2]))
    b["lots"]["LOT-0002"]["date_limite"] = "2030-01-01T00:00"
    assert p.diff(a, b)["ambigu"] is True


def test_truth_record_and_eligibility():
    a = p.parse_notice(notice([L1, L2]))
    b = p.parse_notice(notice([L1, L2], deadline="2027-01-05+01:00|10:00:00+01:00"))
    assert p.truth(b, p.diff(a, b)) == {
        "date_limite": "2027-01-05T10:00", "objet": "Travaux",
        "lots": [{"id": k, "titre": v["titre"], "valeur": v["valeur"], "criteres": v["criteres"]}
                 for k, v in sorted(b["lots"].items())],
        "modifications": ["champ:date_limite"],
    }  # fmt: skip
    assert p.eligible(a, b, max_chars=10_000, max_lots=30)
    assert not p.eligible(a, b, max_chars=3, max_lots=30)
    assert not p.eligible(a, b, max_chars=10_000, max_lots=1)
    assert not p.eligible(a, a, max_chars=10_000, max_lots=30)  # aucun changement structuré
