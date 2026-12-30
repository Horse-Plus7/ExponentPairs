"""Rebuild the Markdown scorecard offline from the published individual decisions."""

from dataset import FORMATS, ROOT, SPLITS, read
from score import evaluate

RESULTS = ROOT / "results"
RUNS = {"main": "EvalScope base", "patch": "EvalScope patch", "qwen": "Qwen2.5-0.5B-Instruct Q4_K_M"}


def pct(x):
    return f"{100 * x:.2f}%"


def generate():
    out = [
        "# ExponentPairs v1 results",
        "",
        "Each cell below is recomputed from raw verdicts. See [the protocol](../README.md) for revisions, "
        "inference settings and limitations.",
        "",
    ]
    for split in reversed(SPLITS):
        base = read(RESULTS / f"main.{split}.jsonl")
        reports = {name: evaluate(split, read(RESULTS / f"{name}.{split}.jsonl"), base) for name in RUNS}
        out += [
            f"## {split.title()}",
            "",
            "| Grader | Correct | Accuracy [95% CI] | Pair | Block | Entire family | False accept | False reject | Invalid |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, report in reports.items():
            m = report["overall"]
            low, high = report["accuracy_ci95"]
            out.append(
                f"| {RUNS[name]} | {m['correct']}/{m['items']} | {pct(m['accuracy'])} "
                f"[{pct(low)}, {pct(high)}] | {pct(m['pair_accuracy'])} | {pct(m['block_accuracy'])} "
                f"| {pct(m['family_accuracy'])} | {m['false_accept']} | {m['false_reject']} | {m['invalid']} |"
            )
        out += ["", "| Format | " + " | ".join(RUNS.values()) + " |", "|---|---:|---:|---:|"]
        for fmt in FORMATS:
            cells = [pct(r["by_format"][fmt]["accuracy"]) for r in reports.values()]
            out.append(f"| {fmt} | " + " | ".join(cells) + " |")
        delta = reports["patch"]["paired_comparison"]
        out += [
            "",
            f"Paired change from base to patch is {100 * delta['accuracy_delta']:+.2f} percentage points. "
            f"{delta['fixed']} judgments switched to correct and {delta['regressed']} switched to incorrect.",
            "",
        ]
    out += [
        "## Interpretation",
        "",
        "Each numerical family uses the same eight formats. A fixed set of failing formats yields a "
        "zero-width interval over these families. The intervals do not capture uncertainty over new templates, "
        "prompts or model runs.",
        "",
        "A constant YES verdict scores 50% accuracy and 0% pair accuracy on both splits. "
        "All three evaluated graders miss at least one item in every family.",
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    print(generate(), end="")
