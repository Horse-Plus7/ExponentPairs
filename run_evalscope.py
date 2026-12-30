"""Score each candidate/reference through the installed EvalScope MathAcc output path."""

import argparse
from pathlib import Path

from dataset import ROOT, SPLITS, encode, read


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=SPLITS)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    from evalscope.metrics.nlp.metrics import MathAcc

    metric = MathAcc()
    rows = read(ROOT / "data" / f"{args.split}.inputs.jsonl")
    with args.output.open("xb") as out:
        for i, r in enumerate(rows, 1):
            (value,) = metric.apply([r["answer"]], [r["reference"]])
            if value not in (0.0, 1.0):
                raise ValueError(f"Unexpected MathAcc value: {value!r}")
            out.write(encode([dict(id=r["id"], prediction="YES" if value else "NO")]))
            if i % 64 == 0:
                out.flush()
                print(i, "/", len(rows), flush=True)


if __name__ == "__main__":
    main()
