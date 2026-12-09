# WeightLens — Bittensor Incentive & Validator-Weight Auditor

**Track:** Developer Tools & Infrastructure, 2026 Bittensor Global Hackathon.

Subnet owners and validators ask the same question every tempo: *is the
incentive actually going to the best miners — or is someone copying weights,
self-weighting, or sitting on stake without voting?* WeightLens answers it
offline, from a snapshot you export yourself. No wallet, no private key, no
network access, no dependencies (Python 3 standard library only).

## What it checks

| Check | Signal |
|---|---|
| Near-identical validator weight vectors (cosine ≥ 0.98) | possible weight-copying / shared scoring service |
| Correlated validator clusters (cosine ≥ 0.90, union-find) + joint stake share | collusion risk concentration |
| Validator weighting its own uid | self-dealing |
| High-stake validator setting no weights | inactive stake diluting consensus |
| Incentive concentration (Gini, HHI, top-5 share) | closed-loop reward capture |
| Incentive share vs stake-weighted validator support gap | payout/support divergence (incl. timing lag) |

Every finding ships with a plain-English explanation and the evidence
numbers. The 0–100 risk score is a transparent sum of finding severities
(high 25 / medium 10 / low 3, capped) — no black box. Flags are statistical
signals for human review, **not accusations**: a shared scoring service or
payout lag can produce the same patterns legitimately, and the report says so.

## Quick start (30 seconds, synthetic demo)

```bash
python3 -m weightlens.cli demo
# risk_score=60/100  findings=3  verdict=review urgently
#   [HIGH] SELF_WEIGHTING: Validator 0 assigns 20.0% of its weight to its own uid.
#   [MEDIUM] INACTIVE_VALIDATOR: Validator 9 holds >2% of validator stake ...
#   [HIGH] NEAR_IDENTICAL_WEIGHTS: Validators 7 and 8 ... (cosine 1.000)
```

The demo data is deterministic and **clearly labelled synthetic** in the
console, JSON, and HTML report — it plants one copycat pair, one
self-weighting validator, and one inactive validator so you can see every
flag type. Open `weightlens-demo.html` for the visual report.

## Audit a real subnet

Export a metagraph snapshot with your own tooling (subtensor / bittensor SDK)
into this JSON shape, then run the auditor:

```json
{
  "netuid": 1,
  "block": 1234567,
  "neurons": [
    {"uid": 0, "hotkey": "5...", "validator_permit": true,
     "stake": 12000.0, "incentive": 0.0, "emission": 0.0}
  ],
  "weights": {"0": {"17": 0.42, "23": 0.31}}
}
```

```bash
python3 -m weightlens.cli analyze snapshot.json
# optional: weights as long-format CSV (validator_uid,miner_uid,weight)
python3 -m weightlens.cli analyze snapshot.json --weights-csv weights.csv
```

Outputs: `weightlens-report.json` (machine-readable, CI-friendly) and
`weightlens-report.html` (self-contained, shareable with your subnet team).

## Tests

```bash
python3 -m unittest discover -s tests -v   # 18 tests
```

Covers metric math (Gini/HHI/cosine/Jaccard), input validation, every flag
type, a clean-snapshot zero-score case, and demo determinism.

## Roadmap

- Direct subtensor export helper (`weightlens export --netuid N`) so the
  snapshot step disappears.
- Multi-tempo diffing: flag *changes* (a validator that suddenly starts
  mirroring another) rather than single-snapshot states.
- Alert webhook when a subnet's risk score crosses a threshold.

## AI disclosure

Built with AI assistance (code, tests, and docs drafted with an AI coding
assistant, then reviewed and run locally: 18/18 tests pass, demo output
verified). The hackathon page itself invites AI-IDE use ("Prepare with AI").
