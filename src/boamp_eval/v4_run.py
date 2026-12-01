"""v4 : estimation, soumission, collecte et rejeu (Batches API), mêmes garde-fous que batch.py.

Le jeu `v4-test` n'est lu qu'après le commit de docs/FREEZE-v4.md (`batch.require_freeze`).
Estimation du pire cas : entrée comptée par l'endpoint (+ marge), sortie = max_tokens par avis,
tarif lot, sans cache ; la soumission est refusée si le cumul du registre + pire cas > plafond.

Usage : python -m boamp_eval.v4_run {estimate|submit|collect|replay} --model M --split v4-dev --name N
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from boamp_eval import batch, report, v4_task
from boamp_eval.costs import CostLedger, Usage, cost_usd

SPLITS = ("v4-dev", "v4-test")
FREEZE_V4 = Path("docs/FREEZE-v4.md")
GUARD_OUTPUT_TOKENS = (
    3000  # dev : 254 à 399 jetons de sortie par paire ; pire cas max_tokens dépasse le plafond
)
batch.FREEZE_FOR.setdefault("v4-test", FREEZE_V4)  # jeu lu seulement après un gel commité


def estimate(
    client, model: str, records: list[dict], *, max_tokens: int, effort: str
) -> batch.Estimate:
    tin = sum(
        client.count_tokens(
            v4_task.build_params(
                model,
                r["texte_initial"],
                r["texte_rectificatif"],
                effort=effort,
                max_tokens=max_tokens,
            )
        )
        + batch.SCHEMA_MARGIN_TOKENS
        for r in records
    )
    tout = max_tokens * len(records)
    return batch.Estimate(len(records), tin, tout,
                          cost_usd(model, Usage(input_tokens=tin, output_tokens=tout), batch=True))  # fmt: skip


def submit(client, model: str, records: list[dict], ledger: CostLedger, *, max_tokens: int,
           effort: str) -> dict:  # fmt: skip
    e = estimate(client, model, records, max_tokens=max_tokens, effort=effort)
    # garde : sortie attendue GUARD_OUTPUT_TOKENS par paire (max_tokens reste la limite de la requête)
    usd = cost_usd(model, Usage(input_tokens=e.input_tokens,
                                output_tokens=GUARD_OUTPUT_TOKENS * e.n), batch=True)  # fmt: skip
    ledger.guard(usd)
    return client.create_batch(v4_task.batch_requests(model, records, effort=effort,
                                                      max_tokens=max_tokens))  # fmt: skip


def load(split: str) -> list[dict]:
    batch.require_freeze(split)
    return [json.loads(x) for x in Path(f"data/{split}.jsonl").read_text().splitlines()]


def main(argv: list[str] | None = None) -> None:
    from boamp_eval.llm import HttpClient  # noqa: PLC0415

    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["estimate", "submit", "collect", "replay"])
    ap.add_argument("--model", required=True, choices=batch.MODELS)
    ap.add_argument("--split", choices=SPLITS, default="v4-dev")
    ap.add_argument("--effort", default=v4_task.DEFAULT_EFFORT)
    ap.add_argument("--max-tokens", type=int, default=v4_task.DEFAULT_MAX_TOKENS)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--name", required=True)
    ap.add_argument("--poll", type=float, default=30)
    a = ap.parse_args(argv)

    records = load(a.split)[: a.limit]
    base = Path("data/runs") / a.name
    meta_p, raw_p = base.with_suffix(".meta.json"), base.with_suffix(".jsonl")
    ledger = CostLedger(batch.LEDGER)
    if a.action == "replay":
        client, bid, meta = batch.RecordedBatch(raw_p), "replay", json.loads(meta_p.read_text())
        rows = batch.collect(client, bid, a.model, records, ledger, label=a.name, out_path=None,
                             record_costs=False)  # fmt: skip
    else:
        client = HttpClient()
        if a.action == "estimate":
            e = estimate(client, a.model, records, max_tokens=a.max_tokens, effort=a.effort)
            print(json.dumps(e.__dict__))
            return
        if a.action == "submit":
            b = submit(client, a.model, records, ledger, max_tokens=a.max_tokens, effort=a.effort)
            meta_p.parent.mkdir(parents=True, exist_ok=True)
            meta_p.write_text(json.dumps({"batch_id": b["id"], "model": a.model, "split": a.split,
                                          "effort": a.effort, "max_tokens": a.max_tokens,
                                          "n": len(records), "created_at": b["created_at"]},
                                         indent=1) + "\n")  # fmt: skip
            print(b["id"])
            return
        meta = json.loads(meta_p.read_text())
        b = batch.wait(client, meta["batch_id"], poll_s=a.poll)
        meta.update(ended_at=b["ended_at"], request_counts=b["request_counts"],
                    latency_s=batch.latency_s(b))  # fmt: skip
        rows = batch.collect(client, meta["batch_id"], a.model, records, ledger, label=a.name,
                             out_path=raw_p)  # fmt: skip
        meta["cost_usd"] = sum(r["cost_usd"] for r in rows)
        meta_p.write_text(json.dumps(meta, indent=1) + "\n")
    ev = v4_task.evaluate(records, rows)
    errs = sum(1 for r in ev if r["error"])
    print(
        json.dumps(
            {
                "n": len(ev),
                "v4_global": v4_task.v4_global(ev),
                "erreurs": errs,
                "ic95": report.bootstrap_ci(ev, v4_task.v4_global),
            },
            default=list,
        )
    )
    print(f"coût : {sum(r['cost_usd'] for r in rows):.4f} $ ; cumul {ledger.total_usd:.4f} $")


if __name__ == "__main__":
    main()
