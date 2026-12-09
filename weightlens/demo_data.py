"""Deterministic SYNTHETIC snapshot for demos/tests.

Clearly labelled synthetic: it plants one near-identical validator pair,
one self-weighting validator, and one inactive high-stake validator so the
demo shows every flag type. It is NOT real chain data.
"""
import random


def synthetic_snapshot(seed: int = 42) -> dict:
    rng = random.Random(seed)
    neurons = []
    for uid in range(64):
        is_val = uid < 10
        neurons.append({
            "uid": uid,
            "hotkey": f"5SyntheticHotkey{uid:03d}",
            "validator_permit": is_val,
            "stake": round(rng.uniform(5000, 20000), 2) if is_val else round(rng.uniform(0, 50), 2),
            "incentive": 0.0,
            "emission": 0.0,
        })
    miners = list(range(10, 64))
    quality = {m: rng.random() ** 2 for m in miners}
    weights = {}
    for v in range(9):  # validator 9 stays inactive on purpose
        # each honest validator perceives quality with wide lognormal noise,
        # so honest pairs stay well below the copy threshold
        row = {m: round(quality[m] * rng.lognormvariate(0, 0.7), 6)
               for m in miners}
        weights[str(v)] = {str(m): w for m, w in row.items() if w > 0.02}
    # planted copycat: validator 8 mirrors validator 7 with tiny noise
    weights["8"] = {m: round(w * rng.uniform(0.995, 1.005), 6)
                    for m, w in weights["7"].items()}
    # planted self-weighting: validator 0 gives itself 20%
    weights["0"]["0"] = round(0.25 * sum(weights["0"].values()), 6)
    # incentive roughly follows quality so the snapshot looks plausible
    total_q = sum(quality.values())
    for n in neurons:
        if n["uid"] in quality:
            n["incentive"] = round(quality[n["uid"]] / total_q, 6)
            n["emission"] = round(n["incentive"] * 1000, 4)
    return {"netuid": 999, "block": 0, "synthetic": True,
            "neurons": neurons, "weights": weights}
