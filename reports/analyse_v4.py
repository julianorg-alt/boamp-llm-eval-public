"""Génère reports/results-v4.md depuis les lignes brutes versionnées (hors réseau, `uv run python reports/analyse_v4.py`)."""

import json
from pathlib import Path

from boamp_eval import batch, report_v4, v4_run, v4_task
from boamp_eval.costs import CostLedger

MODELS = (("haiku", "Haiku 5.5"), ("sonnet", "Sonnet 5.5"), ("opus", "Opus 5.5"))
recs = v4_run.load("v4-test")
strate = {r["idweb"]: r["strate"] for r in recs}
truth = {r["idweb"]: r["verite"] for r in recs}
ev, rows_by, meta = {}, {}, {}
for key, _ in MODELS:
    n = f"v4-test-{key}"
    rows = batch.collect(batch.RecordedBatch(Path(f"data/runs/{n}.jsonl")), "replay",
                         f"claude-{key}-5-5", recs, CostLedger(batch.LEDGER), label=n,
                         out_path=None, record_costs=False)  # fmt: skip
    rows_by[key] = {r["idweb"]: r for r in rows}
    ev[key] = v4_task.evaluate(recs, rows)
    meta[key] = json.loads(Path(f"data/runs/{n}.meta.json").read_text())
S = report_v4.summary(ev)


def f(x):
    return f"{x:.3f}".replace(".", ",")


def f4(x):
    return f"{x:.4f}".replace(".", ",")


def f5(x):
    return f"{x:.5f}".replace(".", ",")


def ci(c):
    return f"{f(c[0])} à {f(c[1])}" if c else "n/d"


out = ["# Résultats v4 : avis initial + rectificatif (2026-11-30)", "",
       "Protocole gelé avant les appels : `docs/FREEZE-v4.md`. Jeu `data/v4-test.jsonl` (60 paires), Haiku 5.5, Sonnet 5.5 et Opus 5.5, effort `low`, Batches API, un passage par modèle. Rapport généré par `reports/analyse_v4.py`.",
       "", "## Scores (moyenne par paire, IC 95 % bootstrap)", "",
       "| Modèle | `v4_global` | IC 95 % | État final | Modifications | Erreurs | Coût (lot) | $ par paire |",
       "|---|---|---|---|---|---|---|---|"]  # fmt: skip
for key, name in MODELS:
    s, c = S[key], meta[key]["cost_usd"]
    out.append(f"| {name} | {f(s['score']['moy'])} | {ci(s['score']['ic95'])} | {f(s['etat_final']['moy'])} | "
               f"{f(s['modifications']['moy'])} | {s['erreurs']} | {f4(c)} $ | {f5(c / s["n"])} $ |")  # fmt: skip
out += ["", "## Écarts appariés (IC à 98,33 % : Bonferroni sur 3 comparaisons)", "",
        "| Comparaison | Partie | Écart | IC | Verdict |", "|---|---|---|---|---|"]  # fmt: skip
names = dict(MODELS)
for k, label in (
    ("score", "`v4_global`"),
    ("etat_final", "état final"),
    ("modifications", "modifications"),
):
    for c in report_v4.compare(ev, key=k):
        v = "écart établi" if c["significatif"] else "pas de différence démontrée"
        d, lo, hi = (f"{x:+.4f}".replace(".", ",") for x in (c["diff"], *c["ic"]))
        out.append(f"| {names[c['a']]} - {names[c['b']]} | {label} | {d} | {lo} à {hi} | {v} |")  # fmt: skip
out += ["", "## Par strate (moyenne de `v4_global`)", "", "| Strate | Paires | " + " | ".join(n for _, n in MODELS) + " |",
        "|---|---|" + "---|" * len(MODELS)]  # fmt: skip
for st, label in (("date", "date limite seule"), ("autre", "au moins un autre changement")):
    ids = [i for i in strate if strate[i] == st]
    vals = [f(v4_task.v4_global([r for r in ev[k] if r["idweb"] in ids])) for k, _ in MODELS]
    out.append(f"| {label} | {len(ids)} | " + " | ".join(vals) + " |")
out += ["", "## Inventions et erreurs de modifications (totaux sur 60 paires)", "",
        "| Modèle | Lots inventés | Dates inventées | Modifications fausses | Modifications omises |", "|---|---|---|---|---|"]  # fmt: skip
for key, name in MODELS:
    tot = {"lots_inventes": 0, "date_inventee": 0, "atomes_faux": 0, "atomes_omis": 0}
    for i, r in rows_by[key].items():
        for k, v in report_v4.inventions(truth[i], r["pred"]).items():
            tot[k] += v
    out.append(
        f"| {name} | {tot['lots_inventes']} | {tot['date_inventee']} | {tot['atomes_faux']} | {tot['atomes_omis']} |"
    )
out += [
    "",
    "## Limites",
    "",
    "- Le rectificatif est un avis complet : l'état final se lit dans le rectificatif seul ; seule la partie « modifications » demande de croiser les deux textes.",
    "- 60 paires, une seule série, un passage par modèle, aucune paire écartée après coup. Strates fixées avant les appels (30 date limite seule, 30 autres changements) : les scores globaux ne reflètent pas la répartition réelle (94 % de reports de date limite).",
    "- Le script d'analyse a été modifié après les appels pour le seul format des nombres (virgule décimale) ; aucun calcul n'a changé (empreinte du gel : avenant 2).",
    "- Vérité tirée des champs eForms du même fichier XML DILA dont est tiré le texte publié ; les changements de texte libre ou de documents de consultation ne sont pas dans la vérité.",
]
Path("reports/results-v4.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
