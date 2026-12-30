"""Strict, offline scoring and paired comparison for ExponentPairs v1."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import fmean

from dataset import FORMATS, ROOT, SPLITS, build, encode, read


def parse(rows, expected):
    """Reject incomplete submissions. Preserve invalid verdicts in the denominator."""
    predictions = {}
    for row in rows:
        if (
            not isinstance(row, dict)
            or set(row) != {"id", "prediction"}
            or type(row["id"]) is not str
            or type(row["prediction"]) is not str
        ):
            raise ValueError("Each row requires exactly two string fields, id and prediction")
        key = row["id"]
        if key in predictions:
            raise ValueError(f"Duplicate id: {key}")
        if key not in expected:
            raise ValueError(f"Unknown id: {key}")
        predictions[key] = row["prediction"].strip().upper()
    if expected - predictions.keys():
        raise ValueError(f"Missing {len(expected - predictions.keys())} predictions")
    return predictions


def bootstrap(values):
    """Percentile interval, resampling complete numerical families with replacement."""
    rng = Random(42)
    draws = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(5000))
    return [round(draws[i], 6) for i in (125, 4874)]


def metrics(labels, pred):
    pairs, blocks, families = defaultdict(list), defaultdict(list), defaultdict(list)
    hits = invalid = fp = fn = yes = 0
    for row in labels:
        group, fmt = row["group"], row["format"]
        verdict = pred[row["id"]]
        hit = verdict == row["gold"]
        hits += hit
        invalid += verdict not in {"YES", "NO"}
        yes += row["gold"] == "YES"
        fp += verdict == "YES" and row["gold"] == "NO"
        fn += verdict == "NO" and row["gold"] == "YES"
        pairs[group, fmt, row["side"]].append(hit)
        blocks[group, fmt].append(hit)
        families[group].append(hit)
    return {
        "items": len(labels),
        "correct": hits,
        "invalid": invalid,
        "accuracy": round(hits / len(labels), 6),
        "false_accept": fp,
        "false_reject": fn,
        "false_accept_rate": round(fp / (len(labels) - yes), 6),
        "false_reject_rate": round(fn / yes, 6),
        "pair_accuracy": round(fmean(all(p) for p in pairs.values()), 6),
        "block_accuracy": round(fmean(all(b) for b in blocks.values()), 6),
        "family_accuracy": round(fmean(all(f) for f in families.values()), 6),
    }


def evaluate(split, predictions, baseline=None):
    source, labels = build(split)
    for part, rows in (("inputs", source), ("labels", labels)):
        if (ROOT / "data" / f"{split}.{part}.jsonl").read_bytes() != encode(rows):
            raise ValueError("Corpus mismatch. Regenerate with python dataset.py")
    ids = {r["id"] for r in labels}
    pred = parse(predictions, ids)
    report = {"split": split, "overall": metrics(labels, pred)}
    report["by_format"] = {fmt: metrics([r for r in labels if r["format"] == fmt], pred) for fmt in FORMATS}
    groups = defaultdict(list)
    for r in labels:
        groups[r["group"]].append(r)

    def group_scores(verdicts):
        return [fmean(verdicts[r["id"]] == r["gold"] for r in rows) for rows in groups.values()]

    scores = group_scores(pred)
    report["accuracy_ci95"] = bootstrap(scores)
    if baseline is not None:
        other = parse(baseline, ids)
        differences = [a - b for a, b in zip(scores, group_scores(other))]
        report["paired_comparison"] = {
            "accuracy_delta": round(fmean(differences), 6),
            "delta_ci95": bootstrap(differences),
            "fixed": sum(pred[r["id"]] == r["gold"] != other[r["id"]] for r in labels),
            "regressed": sum(pred[r["id"]] != r["gold"] == other[r["id"]] for r in labels),
        }
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=SPLITS)
    p.add_argument("predictions", type=Path)
    p.add_argument("--against", type=Path)
    args = p.parse_args()
    reference = read(args.against) if args.against else None
    print(json.dumps(evaluate(args.split, read(args.predictions), reference), indent=2))
