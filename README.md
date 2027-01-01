# Cutoff Evidence Desk — score-tie review assurance

**A historical review target may depend on an arbitrary case ID.** When a risk score is quantized, analysts who have room for only the top K cases may face a large group tied at the cutoff. A single sorted list can look decisive, even though another equally score-consistent selection captures fewer exceptions. This independent, AI-assisted synthetic forensic analytics demonstration exposes that uncertainty before a reviewer signs off on a historical model or triage claim.

## Application preview

The working FastAPI application serves a responsive evidence desk: choose a synthetic scenario, vary the capacity and capture target, inspect/edit case JSON, compare the ID tie-break against the feasible capture range and hypothetical uniform tie-selection distribution, inspect segment allocation and export an evidence CSV. The application and real HTTP entry points were tested. Real screenshot capture was unavailable because this environment has no functioning browser runtime; no simulated screenshot is presented as a capture. The optional `browser_qa.py` captures actual desktop/mobile views when a supported Chromium runtime is present (see below).

## Who should use it?

Forensic investigation managers, AML analytics reviewers, model risk and data governance teams evaluating a **retrospective, labeled** cohort. It does not assign active investigations or determine guilt. Historical labels are not available when choosing a live review queue.

## Quickstart

Requires Python 3.10+; no API keys or remote data. Install the requirements in an environment with package access. Once installed, operation is local.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8768
```

Open http://127.0.0.1:8768. Select **Coarse score buckets**, load, inspect the interval and distribution, then switch to **Reverse ID ordering** (same scores/labels, reversed IDs). Change target to see the decision change. Switch to **Missing historical outcomes** or **Inventory not verified** to see how evidence quality limits claims. The CSV exports the observed case roster and ID-selected marker, not an operational recommendation.

### Architecture and contract

```
Seeded synthetic cohort / edited historical cases
       ↓ FastAPI + strict typed validation
Cutoff partition → sharp endpoint calculation → hypergeometric PMF
       ↓ JSON                                             ↓ CSV
Responsive browser evidence desk (local HTML/CSS/JS)   case evidence
```

GET `/api/sample?seed=10&scenario=coarse_scores`, GET `/api/scenarios`, GET `/api/benchmark`. POST `/api/analyze` or `/api/export` with:

```json
{"cases":[{"id":"C1","score":8000,"outcome":1,"segment":"A"},{"id":"C2","score":7000,"outcome":0,"segment":"B"},{"id":"C3","score":7000,"outcome":1,"segment":"A"}],"capacity":2,"target":2,"inventory_verified":true}
```

Scores must be integers in [0,10000], outcomes 0, 1 or null (unknown), unique nonempty IDs, nonempty operational segment strings, 1–5000 records, capacity within roster and target within capacity. Inventory assertion is explicit; it is not independently authenticated. CSV escapes common spreadsheet formula prefixes. No persistent client storage, outbound communication or action execution.

## Method and interpretation

Let A be records strictly above the Kth score; B the tied boundary of size m; r = K − |A|. Every feasible selection contains A and exactly r of B. Let a/a? denote known positives/unknown outcomes above the cutoff and p/u the corresponding counts in B. The sharp **conditional** endpoints for historical captured positives are:

- lower = a + max(0, r − (m − p))
- upper = a + a? + min(r, p + u)

Unknown labels are allowed to be 0 or 1, not silently counted as negatives in the upper endpoint. With complete eligible labels, a hypothetical uniformly random r-subset of B produces X ~ Hypergeometric(m,p,r), total a + X. The implementation computes probabilities via exact integer combinations; probabilities are displayed as floating-point. Expected historical captures are a + rp/m. This is a distribution of tie-selection randomness conditional on a fixed retrospective cohort, **not** a confidence interval, uncertainty about future outcomes, or moral basis for ranking cases.

Per-segment review-count bounds use the same combinatorial logic, without outcomes; they are marginal, not generally simultaneously attainable. Deterministic ID order is an illustrative baseline, not an approved tie policy.

- ROBUST_TARGET: even the lower endpoint reaches the target.
- TARGET_UNREACHABLE: even the upper endpoint misses.
- TIE_OR_LABEL_SENSITIVE: evidence permits both.
- HOLD_INVENTORY: completeness is not asserted; no decisive recommendation even if an interval appears narrow.

## Reproducible measured results

`python ties.py > benchmark.json` regenerates the paired benchmark. 180 seeds × six scenarios × 240 base synthetic cases = 259,200 scenario-case equivalents before deliberate hidden omissions. Fixed capacity 48 and historical capture target 31; case scores generated from a seeded uniform latent rank, stochastic binary labels with segment-specific risk. Fine and coarse scores use identical base outcomes; coarse quantization uses 2,500-point intervals (four bins). Reversal preserves evidence but changes ID order. Results are synthetic and are not client outcomes.

| Scenario (180 cohorts each) | ID ordering meets target | Robust meets | Sensitive | Unreachable | Inventory hold | Mean capture interval width |
|---|---:|---:|---:|---:|---:|---:|
| Fine scores | 151 | 151 | 0 | 29 | 0 | 0.00 |
| Coarse buckets | 99 | 40 | 134 | 6 | 0 | 11.61 |
| Reversed IDs | 140 | 40 | 134 | 6 | 0 | 11.61 |
| Missing labels (every third ID) | 0* | 0 | 180 | 0 | 0 | 30.36 |
| Unknown inventory | 99 | 0 | 0 | 0 | 180 | 11.61 |
| Hidden omission | 0 | 0 | 46 | 134 | 0 | 8.15 |

*Known-positive lower endpoint for the ID ordering, not the unobserved truth.

Coarse ID ordering meets 99/180, reversed meets 140/180, but both have just 40/180 robust successes; the mean uniform expectation is identical (~31.78). The intervals cover the true complete-cohort range in every matched, missing-label, and declared unknown-inventory case. In the intentionally misreported hidden-omission challenge (positive high-score records selectively omitted), the interval covers only 11/180 complete-cohort ranges and 128/180 false unreachable judgments arise despite the asserted inventory. This is a **failure** mode, not a production-ready assurance guarantee. In the JSON count `id_meets_but_not_robust`, an ID-selected lower bound reaches the target but the complete-cohort lower endpoint misses; it is not necessarily a false statement about that selected set.

## Validation

```sh
python -m unittest -v
node --check ui.js
python ties.py
```

29 automated tests: strict validation, exact endpoint cases, degenerate and 3,000-case combinatorics, input-order invariance, missing-outcome treatment, comparison to independent enumeration for 250 small random examples, exact PMF checks, benchmark regeneration, API/static delivery and CSV. Local HTTP smoke also exercises API and export. Optional browser QA: install Playwright and supported Chromium in your local environment, start the app, then run `python browser_qa.py`. The script captures actual app desktop/mobile, verifies the inventory hold workflow and CSV download; not run in this environment.

## Production work remaining

Use independently reconciled candidate inventories, verified score/version lineage, documented tie policy agreed before label inspection, eligible labels and time horizons, authorization, audited review selection and proper prospective validation. Handle delayed labels, verification bias, confounding, cost and jurisdiction-specific policies separately. Model accuracy, fairness, calibration and live investigation performance are outside this demonstration. Labels are synthetic, not proof of wrongdoing; do not use historical labels to choose a live case. This is AI-assisted independent work using only synthetic data; third-party libraries have their own terms. Public repository visibility is not a license grant.
