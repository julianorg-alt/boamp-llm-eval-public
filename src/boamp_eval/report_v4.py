"""Rapport v4 : score par modèle et par partie, écarts appariés (bootstrap, IC Bonferroni).

Décision pré-enregistrée (docs/FREEZE-v4.md) : pour chacune des 3 comparaisons de la famille
(Haiku-Sonnet, Haiku-Opus, Sonnet-Opus), l'écart de `v4_global` est « significatif » si l'IC apparié
à 1 - 0,05/3 exclut 0 ; sinon « pas de différence démontrée ». L'égalité est un résultat publiable.
"""

from __future__ import annotations

from itertools import combinations

from boamp_eval import report, v4_task

ALPHA_FAMILY = 0.05
N_BOOT = 10000
SEED = 20261118


def compare(ev: dict[str, list[dict]], *, alpha_family: float = ALPHA_FAMILY, key: str = "score",
            n_boot: int = N_BOOT) -> list[dict]:  # fmt: skip
    pairs = list(combinations(sorted(ev), 2))
    alpha = alpha_family / len(pairs) if pairs else alpha_family

    def stat(rows):
        return v4_task.part_mean(rows, key)

    out = []
    for a, b in pairs:
        ci = report.paired_diff_ci(ev[a], ev[b], stat, alpha=alpha, n_boot=n_boot, seed=SEED)
        out.append({"a": a, "b": b, "diff": ci[0] if ci else None, "ic": ci[1:] if ci else None,
                    "niveau": 1 - alpha, "significatif": report.excludes_zero(ci)})  # fmt: skip
    return out


def summary(ev: dict[str, list[dict]], *, n_boot: int = N_BOOT) -> dict:
    def one(rows, key):
        return {"moy": v4_task.part_mean(rows, key),
                "ic95": report.bootstrap_ci(rows, lambda r: v4_task.part_mean(r, key),
                                            n_boot=n_boot, seed=SEED)}  # fmt: skip

    return {m: {"n": len(rows), "erreurs": sum(1 for r in rows if r["error"]),
                **{k: one(rows, k) for k in ("score", "etat_final", "modifications")}}
            for m, rows in ev.items()}  # fmt: skip


def inventions(truth: dict, pred: dict | None) -> dict[str, int]:
    """Lots inventés (absents de l'état final), date inventée (vérité nulle), atomes faux ou omis."""
    if not isinstance(pred, dict):
        return {"lots_inventes": 0, "date_inventee": 0, "atomes_faux": 0,
                "atomes_omis": len(truth["modifications"])}  # fmt: skip
    ids = {
        str(x.get("id", "")).strip().upper() for x in pred.get("lots") or [] if isinstance(x, dict)
    }
    real = {x["id"].strip().upper() for x in truth["lots"]}
    t = set(truth["modifications"])
    p = v4_task.atoms_pred(pred.get("modifications"))
    return {"lots_inventes": len(ids - real),
            "date_inventee": int(truth["date_limite"] is None and bool(pred.get("date_limite"))),
            "atomes_faux": len(p - t), "atomes_omis": len(t - p)}  # fmt: skip
