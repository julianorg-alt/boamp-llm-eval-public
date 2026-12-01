"""Génère reports/results-v4-pass2.md : 2e passage de la série v4-test (docs/FREEZE-v4.md, avenant 3).

Hors réseau : `uv run python reports/analyse_v4_pass2.py`. Réutilise `report_v4` et `v4_task` sans les modifier.
"""

import json
from pathlib import Path

from boamp_eval import batch, report_v4, v4_run, v4_task
from boamp_eval.costs import CostLedger

MODELS = (("haiku", "Haiku 5.5"), ("sonnet", "Sonnet 5.5"), ("opus", "Opus 5.5"))
NAMES = dict(MODELS)
PARTS = (("score", "`v4_global`"), ("etat_final", "état final"), ("modifications", "modifications"))
recs = v4_run.load("v4-test")
strate = {r["idweb"]: r["strate"] for r in recs}
truth = {r["idweb"]: r["verite"] for r in recs}


def load(prefix: str):
    ev, rows_by, meta = {}, {}, {}
    for key, _ in MODELS:
        n = f"{prefix}-{key}"
        rows = batch.collect(batch.RecordedBatch(Path(f"data/runs/{n}.jsonl")), "replay",
                             f"claude-{key}-5-5", recs, CostLedger(batch.LEDGER), label=n,
                             out_path=None, record_costs=False)  # fmt: skip
        rows_by[key] = {r["idweb"]: r for r in rows}
        ev[key] = v4_task.evaluate(recs, rows)
        meta[key] = json.loads(Path(f"data/runs/{n}.meta.json").read_text())
    return ev, rows_by, meta


ev1, _, meta1 = load("v4-test")
ev2, rows2, meta2 = load("v4-test2")
evm = {k: [{"idweb": a["idweb"], "error": a["error"] or b["error"],
            **{p: (a[p] + b[p]) / 2 for p, _ in PARTS}} for a, b in zip(ev1[k], ev2[k], strict=True)]
       for k, _ in MODELS}  # fmt: skip
S2, Sm = report_v4.summary(ev2), report_v4.summary(evm)


def f(x):
    return f"{x:.3f}".replace(".", ",")


def f4(x):
    return f"{x:.4f}".replace(".", ",")


def sg(x):
    return f"{x:+.4f}".replace(".", ",")


def ci(c):
    return f"{f(c[0])} à {f(c[1])}" if c else "n/d"


def scores(S, meta, title, cost=True):
    h = "| Modèle | `v4_global` | IC 95 % | État final | Modifications | Erreurs |" + (
        " Coût (lot) |" if cost else ""
    )
    out = ["", title, "", h, "|---|---|---|---|---|---|" + ("---|" if cost else "")]
    for key, name in MODELS:
        s = S[key]
        row = (f"| {name} | {f(s['score']['moy'])} | {ci(s['score']['ic95'])} | {f(s['etat_final']['moy'])} | "
               f"{f(s['modifications']['moy'])} | {s['erreurs']} |")  # fmt: skip
        out.append(row + (f" {f4(meta[key]['cost_usd'])} $ |" if cost else ""))
    return out


def ecarts(ev, title):
    out = [
        "",
        title,
        "",
        "| Comparaison | Partie | Écart | IC à 98,33 % | Verdict |",
        "|---|---|---|---|---|",
    ]
    for k, label in PARTS:
        for c in report_v4.compare(ev, key=k):
            v = "écart établi" if c["significatif"] else "pas de différence démontrée"
            d, lo, hi = sg(c["diff"]), sg(c["ic"][0]), sg(c["ic"][1])
            out.append(f"| {NAMES[c['a']]} - {NAMES[c['b']]} | {label} | {d} | {lo} à {hi} | {v} |")
    return out


# Critère de l'avenant 3 : l'IC du 2e passage exclut 0 dans le même sens qu'au 1er passage.
def sens(c):
    return None if not c["significatif"] else (1 if c["diff"] > 0 else -1)


cmp1 = {(c["a"], c["b"]): c for c in report_v4.compare(ev1)}
cmp2 = {(c["a"], c["b"]): c for c in report_v4.compare(ev2)}
out = ["# Résultats v4, 2e passage de contrôle (2026-12-01)", "",
       "Protocole : `docs/FREEZE-v4.md`, avenant 3, fixé avant les appels. Mêmes 60 paires, même consigne, même schéma, même notation, effort `low`, Batches API ; lots `v4-test2-*`. "
       "Le 1er passage est dans `reports/results-v4.md`. Rapport généré par `reports/analyse_v4_pass2.py`."]  # fmt: skip
out += scores(S2, meta2, "## 2e passage seul : scores (moyenne par paire, IC 95 % bootstrap)")
out += ecarts(
    ev2, "## 2e passage seul : écarts appariés (IC à 98,33 %, Bonferroni sur 3 comparaisons)"
)
out += ["", "## L'écart du 1er passage tient-il ? (critère de l'avenant 3 : IC du 2e passage exclut 0, même sens)", "",
        "| Comparaison (`v4_global`) | 1er passage | 2e passage | Tient |", "|---|---|---|---|"]  # fmt: skip
for (a, b), c1 in cmp1.items():
    c2 = cmp2[(a, b)]
    s1, s2 = sens(c1), sens(c2)
    tient = (
        "oui"
        if s1 and s1 == s2
        else ("sans objet : pas établi au 1er passage" if not s1 else "non")
    )
    out.append(f"| {NAMES[a]} - {NAMES[b]} | {sg(c1['diff'])} ({sg(c1['ic'][0])} à {sg(c1['ic'][1])}) | "
               f"{sg(c2['diff'])} ({sg(c2['ic'][0])} à {sg(c2['ic'][1])}) | {tient} |")  # fmt: skip
out += scores(
    Sm, meta2, "## Moyenne des deux passages par paire : scores (IC 95 % bootstrap)", cost=False
)
out += ecarts(evm, "## Moyenne des deux passages par paire : écarts appariés (IC à 98,33 %)")
out += ["", "## Variabilité entre passages (60 paires, `v4_global`)", "",
        "| Modèle | Paires dont le score change | Écart absolu moyen par paire | Paires en hausse | Paires en baisse |", "|---|---|---|---|---|"]  # fmt: skip
for key, name in MODELS:
    d = [b["score"] - a["score"] for a, b in zip(ev1[key], ev2[key], strict=True)]
    ch = [x for x in d if abs(x) > 1e-9]
    out.append(f"| {name} | {len(ch)} sur {len(d)} ({100 * len(ch) / len(d):.0f} %) | {f4(sum(abs(x) for x in d) / len(d))} | "
               f"{sum(1 for x in d if x > 1e-9)} | {sum(1 for x in d if x < -1e-9)} |")  # fmt: skip
out += ["", "## 2e passage : par strate (moyenne de `v4_global`)", "", "| Strate | Paires | " + " | ".join(n for _, n in MODELS) + " |",
        "|---|---|" + "---|" * len(MODELS)]  # fmt: skip
for st, label in (("date", "date limite seule"), ("autre", "au moins un autre changement")):
    ids = [i for i in strate if strate[i] == st]
    vals = [f(v4_task.v4_global([r for r in ev2[k] if r["idweb"] in ids])) for k, _ in MODELS]
    out.append(f"| {label} | {len(ids)} | " + " | ".join(vals) + " |")
out += ["", "## 2e passage : inventions et erreurs de modifications (totaux sur 60 paires)", "",
        "| Modèle | Lots inventés | Dates inventées | Modifications fausses | Modifications omises |", "|---|---|---|---|---|"]  # fmt: skip
for key, name in MODELS:
    tot = {"lots_inventes": 0, "date_inventee": 0, "atomes_faux": 0, "atomes_omis": 0}
    for i, r in rows2[key].items():
        for k, v in report_v4.inventions(truth[i], r["pred"]).items():
            tot[k] += v
    out.append(f"| {name} | {tot['lots_inventes']} | {tot['date_inventee']} | {tot['atomes_faux']} | {tot['atomes_omis']} |")  # fmt: skip
out += ["", "## Limites", "",
        "- Deux passages sur les mêmes 60 paires : ils mesurent la variabilité des réponses du modèle, pas une nouvelle population d'avis. La moyenne des deux passages réduit le bruit de réponse, pas le bruit d'échantillonnage des paires.",
        "- Les IC de la moyenne des deux passages supposent les paires indépendantes ; ils ne comptent pas deux fois les 60 paires.",
        "- Mêmes limites que le 1er passage (`reports/results-v4.md`) : rectificatif complet, strates fixées, vérité tirée du même XML DILA.",
        "- Coût du 2e passage : " + f4(sum(m['cost_usd'] for m in meta2.values())) + " $."]  # fmt: skip
Path("reports/results-v4-pass2.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
