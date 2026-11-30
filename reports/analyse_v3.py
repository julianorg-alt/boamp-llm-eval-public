import json
from pathlib import Path

from boamp_eval import batch, report, v3_run, v3_task
from boamp_eval.costs import CostLedger

recs = v3_run.load("v3-test")
ev = {}
for m in ("haiku", "opus"):
    n = f"test-{m}"
    model = f"claude-{m}-5-5"
    rows = batch.collect(
        batch.RecordedBatch(Path(f"data/runs/{n}.jsonl")),
        "replay",
        model,
        recs,
        CostLedger(batch.LEDGER),
        label=n,
        out_path=None,
        record_costs=False,
    )
    ev[m] = v3_task.evaluate(recs, rows)
    meta = json.loads(Path(f"data/runs/{n}.meta.json").read_text())
    print(
        m,
        "global",
        v3_task.v3_global(ev[m]),
        "IC95",
        report.bootstrap_ci(ev[m], v3_task.v3_global, n_boot=10000),
        "erreurs",
        sum(1 for r in ev[m] if r["error"]),
        "cout",
        round(meta["cost_usd"], 4),
        "lat_s",
        meta.get("latency_s"),
    )
    print("  troncatures", sum(1 for r in rows if r.get("pred") is None))
print(
    "opus - haiku",
    report.paired_diff_ci(
        ev["opus"], ev["haiku"], v3_task.v3_global, n_boot=10000, seed=20261118, alpha=0.05
    ),
)
