# boamp-llm-eval

Français : [README.fr.md](README.fr.md)

Write-up on LinkedIn: [Three Claude models, 500 French public tenders](https://www.linkedin.com/pulse/three-claude-models-500-french-public-tenders-small-edge-bringold-r6zwe/). French version: [Trois modèles Claude face à 500 avis du BOAMP](https://www.linkedin.com/pulse/trois-mod%C3%A8les-claude-face-%C3%A0-500-avis-du-boamp-un-petit-bringold-eaule/).

A small, reproducible benchmark. It asks three Claude models to pull structured fields out of French public procurement notices (BOAMP) and scores each field against a reference. Everything is in the repository: the 100-notice dataset, the raw model responses, the scoring code, and the cost accounting.

The models are Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5. The nine fields are buyer, object, place of performance, procedure, deadline, CPV codes, lots, estimated amount and award criteria.

Read the limits before the numbers. On the first two runs, the input is not the published notice, and the confidence intervals overlap. On the first set the data does not rank the three models; on the second set (500 notices) only Opus over Haiku is established, by a small margin. The third run reads the published pages: there Opus does no better than Haiku.

## What it does

1. `build` samples 100 notices from the BOAMP open data (September 1 to November 15, 2026) and splits them into 80 for development and 20 for a hold-out. The sample is stratified by market family (JOUE 40, FNS 35, MAPA 25) and by contract type.
2. It renders each notice as plain French text, masks personal data, and keeps the structured fields as the reference.
3. One frozen prompt and one JSON schema go to all three models through the Message Batches API.
4. Each field has its own metric (normalized equality, F1 on sets, tolerance on amounts and dates). A bootstrap gives 95 % intervals.
5. The report lists scores, intervals, cost per notice and error counts.

## Run it

Python 3.13 or later and [uv](https://docs.astral.sh/uv/) are required.

```bash
uv sync
uv run pytest
uv run ruff check .
```

Rebuild the report from the saved responses. This needs no network and no API key.

```bash
uv run python -m boamp_eval.report_md      # writes reports/results-2026-11.md
uv run python -m boamp_eval.errors         # writes reports/analyse-erreurs.md
uv run python -m boamp_eval.batch replay --model claude-opus-5-5 --split dev --name e3-dev-opus
```

Run the models again. This spends money. Pass the key through the environment of the command only.

```bash
export ANTHROPIC_API_KEY=...   # your own key
uv run python -m boamp_eval.batch estimate --model claude-sonnet-5-5 --split dev --name my-run
uv run python -m boamp_eval.batch submit   --model claude-sonnet-5-5 --split dev --name my-run
uv run python -m boamp_eval.batch collect  --model claude-sonnet-5-5 --split dev --name my-run
```

`estimate` prices the worst case. `submit` refuses to start if the ledger in `data/costs-ledger.json` would pass the cap set in `src/boamp_eval/costs.py` (15 USD by default). `--effort` sets the effort level (default in this tool: `low`). `--split holdout` is refused unless `docs/FREEZE.md` is committed.

Rebuild the dataset from the BOAMP API (network needed):

```bash
uv run python -m boamp_eval.build --seed 20261118 --out data
```

The BOAMP database changes over time, so a rebuild can differ from the committed files. The committed files are the reference.

## Fourth run: initial notice plus corrective notice (v4)

Task chosen because it needs several documents: the model reads an initial JOUE notice and the corrective notice (rectificatif) that modifies it, and returns the final state (deadline, subject, lots with title, value and criteria) and the list of changes (fields changed, lots added, removed or modified). Protocol frozen before any call (`docs/FREEZE-v4.md`, with two amendments committed before the test calls). 60 pairs drawn at random (seed `boamp-v4-20261130`) from the corrective notices of 1 September to 29 November 2026, 30 where only the deadline changes and 30 with at least one other change. The reference comes from the structured data of the two DILA XML files. Haiku 5.5, Sonnet 5.5 and Opus 5.5, effort `low`, one pass (then a second control pass, see below), batch pricing. Report: `reports/results-v4.md`; analysis: `uv run python reports/analyse_v4.py`.

| Model | `v4_global`, 60 pairs [95 % CI] | Final state | Changes | Cost per pair (USD) |
|---|---|---|---|---|
| Haiku 5.5 | 0.873 [0.828 ; 0.914] | 0.895 | 0.850 | 0.00067 |
| Sonnet 5.5 | 0.920 [0.882 ; 0.953] | 0.920 | 0.921 | 0.01300 |
| Opus 5.5 | 0.899 [0.852 ; 0.940] | 0.917 | 0.881 | 0.02644 |

Paired differences, 98.33 % CI (Bonferroni over 3 comparisons): Sonnet minus Haiku +0.048 [+0.015 ; +0.085], established. Opus minus Haiku +0.026 [-0.018 ; +0.070] and Opus minus Sonnet -0.021 [-0.057 ; +0.006]: not established. The largest model does not do better than the middle one on this task. Total cost of the series: 2.5306 USD (9.1829 USD for the project, ledger `data/costs-ledger.json`). Limits: a corrective notice published in the JOUE is a complete notice, so the final state can be read from it alone; only the list of changes needs both documents. 94 % of real changes are deadline shifts, which is why the sample is stratified and the global score does not reflect the real mix. Lot additions and removals are almost absent from the data (4 pairs in the feasibility count). All three models invented a final deadline on the 3 pairs where the reference has none. Changes in free text or in tender documents are not in the reference.

Control run (second pass, same 60 pairs, same prompt, schema and scoring, amendment 3 of the freeze committed before the calls; report `reports/results-v4-pass2.md`): `v4_global` Haiku 0.877, Sonnet 0.916, Opus 0.910. Sonnet minus Haiku holds: +0.039, 98.33 % CI [+0.002 ; +0.077] (first pass +0.048). Opus minus Sonnet is again not established on `v4_global` (-0.006, CI [-0.021 ; +0.005]). Mean of the two passes per pair: Haiku 0.875, Sonnet 0.918, Opus 0.904; Sonnet minus Haiku +0.043 [+0.013 ; +0.077]. Between passes the score of a pair changed for 13 of 60 pairs with Haiku, 3 with Sonnet and 3 with Opus. Cost of the second pass: 2.4148 USD (11.5978 USD for the project). The lower bound of the second-pass interval is close to 0, and both passes use the same 60 pairs: they measure the models' answer variability, not a new sample of notices. In this copy, commit dates are publication dates; the freeze and its three amendments precede the calls in the source repository.

## Third run: 60 notices, published page (v3)

A harder task, chosen to give Opus a chance, with the protocol frozen before any call on the test set (`docs/FREEZE-v3.md`: set, prompt, scoring, decision rule and SHA-256 fingerprints of every file). This time the model reads the notice's published page, taken from the DILA XML dump, and extracts every lot: title, value and award criteria. The reference comes from the structured data in the same file. 60 JOUE notices published from 25 November 2026, drawn at random, none shared with the earlier runs. Haiku 5.5 and Opus 5.5, effort `low`, a single pass, batch pricing. Report: `reports/results-v3.md`; analysis: `uv run python reports/analyse_v3.py`.

| Model | `v3_global`, 60 notices [95 % CI] | Cost per notice (USD) |
|---|---|---|
| Haiku 5.5 | 0.853 [0.795 ; 0.906] | 0.00075 |
| Opus 5.5 | 0.857 [0.799 ; 0.910] | 0.02986 |

Opus minus Haiku: +0.004, paired 95 % CI [-0.019 ; +0.027]. The interval contains 0: no difference shown, for a cost per notice about 40 times higher. Limits of this run: 60 notices, Sonnet not run, the dev batch (5 notices) saturated at 1.0; the reference is drawn from the same file as the published page, so it is not independent ground truth. In this copy, commit dates are publication dates; the freeze precedes the calls in the source repository, and `batch.require_freeze` refuses any call on the test set without a committed freeze.

## Second run: 500 new notices (v2)

Protocol frozen before the first call (`docs/FREEZE-v2.md`, freeze commit `30818623188ff9ed35d6826d01c9fd6e2fbee22e`). 500 new notices (JOUE 200, FNS 175, MAPA 125), published 16 to 24 November 2026, none shared with the first set. Same prompt and schema, effort `low`, batch pricing. Full report: `reports/results-v2.md`; rebuild with `uv run python -m boamp_eval.report_v2`.

| Model | Hard score, 500 notices [95 % CI] | Cost, 500 notices (USD) |
|---|---|---|
| Haiku 5.5 | 0.939 [0.924 ; 0.954] | 0.0616 |
| Sonnet 5.5 | 0.943 [0.928 ; 0.958] | 1.0365 |
| Opus 5.5 | 0.953 [0.939 ; 0.967] | 2.0832 |

Paired differences, 98.33 % CI (decision rule fixed in advance): Opus minus Haiku +0.014 [+0.003 ; +0.025], established. Opus minus Sonnet +0.010 [-0.000 ; +0.022] and Sonnet minus Haiku +0.004 [-0.007 ; +0.014]: not established. The gap is small and holds for this set, this rendering, this prompt and this metric. `criteres` stays the weak field (0.720, 0.734, 0.776). Total cost of the three batches: 3.1813 USD (4.6099 USD for the project at the end of this run; 6.6524 USD with v3, ledger `data/costs-ledger.json`).

## First run: 100 notices (v1)

All figures come from `reports/results-2026-11.md`, which is generated from `data/runs/`. Same prompt, same schema and the same `max_tokens` (4096) for the three models, effort `low`, batch pricing.

The hard score is the mean over the fields that cannot be copied from the input: deadline, amount, criteria, CPV and place. 95 % intervals in brackets.

| Model | Dev (80 notices) | Hold-out (20 notices) | Cost per notice (dev, USD) |
|---|---|---|---|
| Haiku 5.5 | 0.852 [0.803 ; 0.900] | 0.896 [0.800 ; 0.988] | 0.00014 |
| Sonnet 5.5 | 0.864 [0.808 ; 0.920] | 0.909 [0.800 ; 1.000] | 0.00254 |
| Opus 5.5 | 0.917 [0.863 ; 0.967] | 0.859 [0.700 ; 1.000] | 0.00507 |

All the intervals overlap, on dev and on hold-out. The order changes between the two sets. No ranking is established.

Per field on dev, `criteres` is the weak one: Haiku 0.316, Sonnet 0.421, Opus 0.632 (19 notices). The other hard fields sit between 0.94 and 1.00 for all three models.

Default effort. After reading the results above, I ran Sonnet at its default effort (`high`) and Opus at its default (`medium`) on the dev set only. Same prompt.

| Model | Effort | Hard score (dev) | `criteres` | Cost per notice (USD) |
|---|---|---|---|---|
| Sonnet 5.5 | low | 0.864 [0.808 ; 0.920] | 0.421 | 0.00254 |
| Sonnet 5.5 | default (high) | 0.864 [0.808 ; 0.921] | 0.421 | 0.00274 |
| Opus 5.5 | low | 0.917 [0.863 ; 0.967] | 0.632 | 0.00507 |
| Opus 5.5 | default (medium) | 0.916 [0.856 ; 0.969] | 0.684 | 0.00585 |

More effort cost 8 to 15 % more and changed no score beyond the intervals.

Total spent on API calls for the whole project: 1.42 USD (including the first trial and the default-effort runs).

### Where the criteria errors come from

`reports/analyse-erreurs.md` classifies every wrong answer from the saved responses, with no new call. On dev, `criteres` has a reference for 19 notices (13 JOUE, 6 MAPA).

Most errors are a formatting artifact. For JOUE notices, my rendering of the input adds the criterion type after each label, for example "Prix (prix)" or "Valeur technique (qualité)". The prompt says to copy values as written, so many answers keep the suffix, and the metric requires an equal label. Haiku did it on 12 of 19 notices, Sonnet on 10, Opus on 6. With the suffix removed, all three models score 0.947 on this field. The remaining 0.053 is one notice, 26-108247.

That notice has 250 lots. The JSON list of lots is longer than `max_tokens`, so all three models are cut off and the answer is unusable. The same happens at default effort. I did not change the frozen parameters to recover it.

So the 0.316 to 0.632 gap on `criteres` mostly measures how literally each model copies a label that my input format decorated. It says little about reading award criteria. I kept the frozen metric for the headline numbers and report the suffix-free figure next to it as an after-the-fact reading.

## Limits

- The input is rebuilt from structured fields. The official notice text was not available, so the model reads a French rendering generated from the same JSON that gives the reference, not the notice as published.
- That makes the task partly circular. Object, buyer and lot titles are copied almost verbatim. They are reported separately (annex of the report) and left out of the main score.
- The sample covers 11 weeks of autumn 2026, with quotas chosen by me (40/35/25), not the real proportions of the notices.
- The numbers are small. 80 notices on dev, 20 on hold-out (JOUE 8, FNS 7, MAPA 5), and only 19 and 5 for `criteres`. Per-family conclusions are out of reach.
- The intervals overlap. I claim no superiority of one model over another.
- Effort `low` was a protocol choice for a fair comparison. The default-effort run covers Sonnet and Opus on dev only.
- The reference is the structured part of each notice. For FNS and MAPA, amounts and criteria that appear only in free text are not in the reference and are excluded from scoring.
- Masking uses patterns and the contact fields of each notice. A personal name with no title and outside those fields could remain.
- The hold-out was used once, after the freeze (`docs/FREEZE.md`). It must not be run again to tune anything.

## Layout

```
src/boamp_eval/   code (collection, rendering, masking, metrics, batch client, report)
data/             dev.jsonl, holdout.jsonl, manifest, raw responses (runs/), cost ledger
docs/             sources, metrics, freeze, costs
reports/          generated report and error analysis
tests/            tests, offline
```

## License

The code is under the MIT license (`LICENSE`).

The dataset (`data/dev.jsonl`, `data/holdout.jsonl`) is derived from BOAMP notices.

Source: BOAMP, DILA (Premier ministre). Data queried through the BOAMP API on November 18, 2026, published at https://www.data.gouv.fr/datasets/boamp. Licence Ouverte / Open Licence, version 1.0 (identifier `fr-lo` on data.gouv.fr, text: https://www.etalab.gouv.fr/wp-content/uploads/2014/05/Licence_Ouverte.pdf). Dataset page last updated: November 12, 2026.

The files are a modified selection: text rendering, extracted reference fields, masked personal data. They are not the official notices and the DILA neither endorses nor guarantees them. See `data/NOTICE.md`.
