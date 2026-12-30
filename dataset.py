"""Deterministic crossed-pair construction for ExponentPairs v1. Python 3.10+."""

import json
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPLITS = {"dev": range(12), "test": range(12, 48)}
FORMATS = {
    "decimal": "{decimal}",
    "bare": "{sci}",
    "boxed": r"\boxed{{{sci}}}",
    "label": "Answer: {sci}",
    "sentence": "The final answer is {sci}.",
    "result": "The result is {sci}",
    "multiline": "I shifted the decimal point.\nAnswer: {sci}",
    "zh": "答案是 {sci}。",
}


def encode(rows):
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def build(split):
    """Cross two candidate values with the same two references, within every rendering."""
    inputs, labels = [], []
    for i in SPLITS[split]:
        group = f"{split}-{i:02}"
        sign = -1 if i % 2 else 1
        a = Decimal(sign * (101 + 17 * i)).scaleb(-2)
        exponent = (1 + (i // 2) % 3) * (-1 if (i // 6) % 2 else 1)
        b = a.scaleb(exponent)
        # Swapping the mantissa and reference makes the wrong answer the dropped exponent
        # in BOTH directions. Decimal rendering is a control, with the same references.
        for side, (coefficient, power, value) in enumerate(((a, exponent, b), (b, -exponent, a))):
            marker = "e" if (i // 2 + side) % 2 else "E"
            sci = f"{coefficient:f}{marker}{power:+d}"
            assert Fraction(sci) == Fraction(value)
            for fmt, pattern in FORMATS.items():
                answer = pattern.format(decimal=format(value, "f"), sci=sci)
                for ref in (a, b):
                    reference = format(ref, "f")
                    digest = sha256(f"v1|{answer}|{reference}".encode()).hexdigest()[:16]
                    inputs.append(dict(id=digest, answer=answer, reference=reference))
                    labels.append(
                        dict(
                            id=digest,
                            group=group,
                            side=side,
                            format=fmt,
                            power=power,
                            gold="YES" if Fraction(sci) == Fraction(ref) else "NO",
                        )
                    )
    assert len({r["id"] for r in inputs}) == len(inputs)
    return sorted(inputs, key=lambda r: r["id"]), sorted(labels, key=lambda r: r["id"])


def files():
    for split in SPLITS:
        for partition, rows in zip(("inputs", "labels"), build(split)):
            yield ROOT / "data" / f"{split}.{partition}.jsonl", encode(rows)


if __name__ == "__main__":
    for path, content in files():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
        print(sha256(content).hexdigest(), path.name)
