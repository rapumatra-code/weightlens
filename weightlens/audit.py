"""Core audit logic for WeightLens.

Input is a metagraph-style snapshot exported by the user (JSON), e.g. from
their own subtensor / bittensor SDK script. WeightLens never needs a wallet,
a private key, or network access: it audits the snapshot offline and explains
every flag it raises. Flags are *signals for human review*, not accusations.
"""
from __future__ import annotations

import csv
import io
import json
import math
from collections import defaultdict


# ---------------------------------------------------------------- loading
def load_snapshot(text: str) -> dict:
    """Parse and validate a snapshot JSON document."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("snapshot must be a JSON object")
    neurons = data.get("neurons")
    if not isinstance(neurons, list) or not neurons:
        raise ValueError("snapshot.neurons must be a non-empty list")
    seen = set()
    for n in neurons:
        if "uid" not in n:
            raise ValueError("every neuron needs a uid")
        uid = int(n["uid"])
        if uid in seen:
            raise ValueError(f"duplicate uid {uid}")
        seen.add(uid)
        for field in ("stake", "incentive", "emission"):
            v = float(n.get(field, 0.0))
            if v < 0:
                raise ValueError(f"neuron {uid}: {field} must be >= 0")
    weights = {}
    for v_uid, row in (data.get("weights") or {}).items():
        clean = {}
        for m_uid, w in row.items():
            w = float(w)
            if w < 0:
                raise ValueError("weights must be >= 0")
            if w > 0:
                clean[int(m_uid)] = w
        weights[int(v_uid)] = clean
    data["_weights"] = weights
    return data


def weights_from_csv(text: str) -> dict:
    """Long-format CSV: validator_uid,miner_uid,weight -> weights dict."""
    out: dict[int, dict[int, float]] = defaultdict(dict)
    reader = csv.DictReader(io.StringIO(text))
    required = {"validator_uid", "miner_uid", "weight"}
    if not required.issubset(set(reader.fieldnames or [])):
        raise ValueError(f"CSV needs columns {sorted(required)}")
    for row in reader:
        w = float(row["weight"])
        if w > 0:
            out[int(row["validator_uid"])][int(row["miner_uid"])] = w
    return dict(out)


# ---------------------------------------------------------------- metrics
def gini(values) -> float:
    vals = sorted(v for v in values if v > 0)
    if not vals:
        return 0.0
    n, total = len(vals), sum(vals)
    cum = sum((i + 1) * v for i, v in enumerate(vals))
    return (2 * cum) / (n * total) - (n + 1) / n


def hhi(values) -> float:
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum((v / total) ** 2 for v in values)


def top_share(values, k: int = 5) -> float:
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum(sorted(values, reverse=True)[:k]) / total


def cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    dot = sum(w * b.get(uid, 0.0) for uid, w in a.items())
    na = math.sqrt(sum(w * w for w in a.values()))
    nb = math.sqrt(sum(w * w for w in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def jaccard_topk(a: dict, b: dict, k: int = 10) -> float:
    ta = {uid for uid, _ in sorted(a.items(), key=lambda x: -x[1])[:k]}
    tb = {uid for uid, _ in sorted(b.items(), key=lambda x: -x[1])[:k]}
    if not ta and not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def normalize(row: dict) -> dict:
    total = sum(row.values())
    return {uid: w / total for uid, w in row.items()} if total > 0 else {}


# ---------------------------------------------------------------- audit
def audit(snapshot: dict, copy_threshold: float = 0.98,
          cluster_threshold: float = 0.90) -> dict:
    neurons = {int(n["uid"]): n for n in snapshot["neurons"]}
    weights = {v: normalize(r) for v, r in snapshot["_weights"].items() if r}
    findings = []

    def flag(severity, code, message, evidence):
        findings.append({"severity": severity, "code": code,
                         "message": message, "evidence": evidence})

    incentives = [float(n.get("incentive", 0)) for n in neurons.values()]
    emissions = [float(n.get("emission", 0)) for n in neurons.values()]
    stakes = {uid: float(n.get("stake", 0)) for uid, n in neurons.items()}

    # --- concentration -------------------------------------------------
    conc = {
        "incentive_gini": round(gini(incentives), 4),
        "incentive_hhi": round(hhi(incentives), 4),
        "incentive_top5_share": round(top_share(incentives), 4),
        "emission_top5_share": round(top_share(emissions), 4),
        "earning_neurons": sum(1 for v in incentives if v > 0),
        "total_neurons": len(neurons),
    }
    if conc["incentive_top5_share"] > 0.60:
        flag("medium", "INCENTIVE_CONCENTRATION",
             "Top 5 neurons capture over 60% of incentive; check whether "
             "this reflects genuinely better work or a closed loop.",
             {"top5_share": conc["incentive_top5_share"]})

    # --- validator behaviour -------------------------------------------
    validators = [uid for uid, n in neurons.items()
                  if n.get("validator_permit") or uid in weights]
    total_val_stake = sum(stakes.get(v, 0) for v in validators) or 1.0

    for v in validators:
        row = weights.get(v, {})
        if not row:
            if stakes.get(v, 0) / total_val_stake > 0.02:
                flag("medium", "INACTIVE_VALIDATOR",
                     f"Validator {v} holds >2% of validator stake but set "
                     "no weights in this snapshot.",
                     {"uid": v, "stake_share": round(stakes[v] / total_val_stake, 4)})
            continue
        if v in row and row[v] > 0.01:
            flag("high", "SELF_WEIGHTING",
                 f"Validator {v} assigns {row[v]:.1%} of its weight to "
                 "its own uid.",
                 {"uid": v, "self_weight": round(row[v], 4)})
        if len(row) == 1:
            flag("medium", "SINGLE_MINER_WEIGHTS",
                 f"Validator {v} weights exactly one miner.",
                 {"uid": v, "miner": next(iter(row))})

    # --- pairwise similarity: weight-copying & clusters ----------------
    pairs = []
    vlist = sorted(weights)
    parent = {v: v for v in vlist}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, a in enumerate(vlist):
        for b in vlist[i + 1:]:
            sim = cosine(weights[a], weights[b])
            jac = jaccard_topk(weights[a], weights[b])
            if sim >= cluster_threshold:
                pairs.append({"a": a, "b": b, "cosine": round(sim, 4),
                              "jaccard_top10": round(jac, 4)})
                parent[find(a)] = find(b)
            if sim >= copy_threshold:
                flag("high", "NEAR_IDENTICAL_WEIGHTS",
                     f"Validators {a} and {b} have near-identical weight "
                     f"vectors (cosine {sim:.3f}); possible weight-copying "
                     "or a shared scoring service — verify before accusing.",
                     {"a": a, "b": b, "cosine": round(sim, 4)})

    clusters = defaultdict(list)
    for v in vlist:
        clusters[find(v)].append(v)
    big_clusters = []
    for members in clusters.values():
        if len(members) >= 3:
            share = sum(stakes.get(v, 0) for v in members) / total_val_stake
            big_clusters.append({"validators": sorted(members),
                                 "stake_share": round(share, 4)})
            if share > 0.25:
                flag("high", "CORRELATED_VALIDATOR_CLUSTER",
                     f"{len(members)} validators move together "
                     f"(cosine >= {cluster_threshold}) and jointly hold "
                     f"{share:.0%} of validator stake.",
                     {"validators": sorted(members),
                      "stake_share": round(share, 4)})

    # --- stake-weighted support vs incentive divergence -----------------
    support = defaultdict(float)
    for v, row in weights.items():
        share = stakes.get(v, 0) / total_val_stake
        for m, w in row.items():
            support[m] += share * w
    divergences = []
    total_inc = sum(incentives) or 1.0
    for uid, n in neurons.items():
        inc_share = float(n.get("incentive", 0)) / total_inc
        sup = support.get(uid, 0.0)
        if inc_share > 0.05 and sup < inc_share * 0.4:
            divergences.append({"uid": uid,
                                "incentive_share": round(inc_share, 4),
                                "stake_weighted_support": round(sup, 4)})
            flag("medium", "INCENTIVE_SUPPORT_GAP",
                 f"Neuron {uid} earns {inc_share:.1%} of incentive but "
                 f"only {sup:.1%} stake-weighted validator support in "
                 "this snapshot (may be timing: weights vs payout lag).",
                 divergences[-1])

    # --- explainable risk score -----------------------------------------
    points = {"high": 25, "medium": 10, "low": 3}
    score = min(100, sum(points[f["severity"]] for f in findings))

    return {
        "netuid": snapshot.get("netuid"),
        "block": snapshot.get("block"),
        "concentration": conc,
        "validators_checked": len(validators),
        "similar_pairs": sorted(pairs, key=lambda p: -p["cosine"]),
        "clusters": big_clusters,
        "divergences": divergences,
        "findings": findings,
        "risk_score": score,
        "verdict": ("review urgently" if score >= 50 else
                    "review recommended" if score >= 20 else
                    "no strong signals in this snapshot"),
        "note": "Flags are statistical signals for human review, not proof "
                "of misconduct. Shared scoring services and payout lag "
                "can produce the same patterns legitimately.",
    }
