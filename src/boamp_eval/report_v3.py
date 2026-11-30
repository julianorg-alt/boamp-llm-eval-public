"""Rapport v3 : score par modèle, écarts appariés (bootstrap, IC Bonferroni), règle de décision.

Décision pré-enregistrée (docs/FREEZE-v3.md) : pour chaque comparaison de la famille, l'écart de
`v3_global` est « significatif » si l'IC apparié à 1 - alpha/k exclut 0 ; sinon « pas de
différence démontrée ». Aucune sélection a posteriori d'avis ; l'égalité est un résultat publiable.
"""

from __future__ import annotations

from itertools import combinations

from boamp_eval import report, v3_task

ALPHA_FAMILY = 0.05


def compare(ev: dict[str, list[dict]], *, alpha_family: float = ALPHA_FAMILY) -> list[dict]:
    pairs = list(combinations(sorted(ev), 2))
    alpha = alpha_family / len(pairs) if pairs else alpha_family
    out = []
    for a, b in pairs:
        ci = report.paired_diff_ci(ev[a], ev[b], v3_task.v3_global, alpha=alpha)
        out.append({"a": a, "b": b, "diff": ci[0] if ci else None, "ic": ci[1:] if ci else None,
                    "niveau": 1 - alpha, "significatif": report.excludes_zero(ci)})  # fmt: skip
    return out


def summary(ev: dict[str, list[dict]]) -> dict:
    return {m: {"n": len(rows), "v3_global": v3_task.v3_global(rows),
                "erreurs": sum(1 for r in rows if r["error"]),
                "ic95": report.bootstrap_ci(rows, v3_task.v3_global)}
            for m, rows in ev.items()}  # fmt: skip
