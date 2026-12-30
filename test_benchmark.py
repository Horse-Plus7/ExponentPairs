import re
import unittest
from collections import Counter, defaultdict
from fractions import Fraction

from dataset import FORMATS, SPLITS, build, files
from report import RESULTS, generate
from run_ollama import prompt
from score import evaluate, parse

# Independent of the generator's mantissa, formula, and metadata.
NUMBER = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?")


class CorpusTests(unittest.TestCase):
    def test_byte_replay(self):
        for path, blob in files():
            self.assertEqual(path.read_bytes(), blob)

    def test_independent_exact_oracle_and_no_leakage(self):
        for split in SPLITS:
            inputs, keys = build(split)
            for row, key in zip(inputs, keys):
                self.assertEqual(set(row), {"id", "answer", "reference"})
                self.assertEqual(row["id"], key["id"])
                self.assertNotIn(row["id"], prompt(row))
                numbers = NUMBER.findall(row["answer"])
                self.assertEqual(len(numbers), 1)
                same = Fraction(numbers[0]) == Fraction(row["reference"])
                self.assertEqual(key["gold"], "YES" if same else "NO")
                if key["format"] != "decimal" and not same:
                    coefficient = re.split("[eE]", numbers[0])[0]
                    self.assertEqual(Fraction(coefficient), Fraction(row["reference"]))

    def test_crossed_pairs_and_balanced_blocks(self):
        for split, size in (("dev", 384), ("test", 1152)):
            rows, keys = build(split)
            self.assertEqual(len(rows), size)
            self.assertEqual(len({row["id"] for row in rows}), size)
            blocks = defaultdict(list)
            for row, key in zip(rows, keys):
                blocks[key["group"], key["format"]].append((row, key))
            self.assertEqual(len(blocks), len(SPLITS[split]) * len(FORMATS))
            for block in blocks.values():
                for field in ("answer", "reference"):
                    counts = Counter((row[field], key["gold"]) for row, key in block)
                    self.assertEqual(len(counts), 4)
                    for text, gold in counts:
                        self.assertEqual(counts[text, "YES"], 1)
                        self.assertEqual(counts[text, "NO"], 1)

    def test_disjoint_splits(self):
        dev, test = build("dev")[0], build("test")[0]
        for key in ("answer", "reference", "id"):
            self.assertTrue({r[key] for r in dev}.isdisjoint(r[key] for r in test))
        self.assertTrue(
            {Fraction(r["reference"]) for r in dev}.isdisjoint(Fraction(r["reference"]) for r in test)
        )


class ScoreTests(unittest.TestCase):
    def setUp(self):
        keys = build("dev")[1]
        self.oracle = [dict(id=r["id"], prediction=r["gold"]) for r in keys]

    def test_order_independent_perfect_score_and_paired_delta(self):
        baseline = [dict(r, prediction="NO") for r in self.oracle]
        result = evaluate("dev", reversed(self.oracle), baseline)
        for metric in ("accuracy", "pair_accuracy", "block_accuracy", "family_accuracy"):
            self.assertEqual(result["overall"][metric], 1)
        self.assertEqual(
            result["paired_comparison"],
            dict(accuracy_delta=0.5, delta_ci95=[0.5, 0.5], fixed=192, regressed=0),
        )

    def test_constant_yes_cannot_pass_pairs(self):
        rows = [dict(r, prediction=" yes\n") for r in self.oracle]
        result = evaluate("dev", rows)["overall"]
        self.assertEqual(result["accuracy"], 0.5)
        self.assertEqual(result["pair_accuracy"], 0)
        self.assertEqual(result["false_accept_rate"], 1)
        self.assertEqual(result["false_reject_rate"], 0)

    def test_invalid_stays_in_denominator(self):
        self.oracle[0]["prediction"] = "YES, because..."
        result = evaluate("dev", self.oracle)["overall"]
        self.assertEqual((result["items"], result["invalid"], result["correct"]), (384, 1, 383))
        self.assertEqual(result["false_accept"] + result["false_reject"], 0)

    def test_malformed_files_fail_closed(self):
        row = {"id": "a", "prediction": "YES"}
        for sample in (
            [],
            [row, row],
            [dict(row, id="b")],
            [dict(row, prediction=True)],
            [dict(row, label="NO")],
            [{"id": "a"}],
        ):
            with self.assertRaises(ValueError):
                parse(sample, {"a"})

    def test_published_report(self):
        self.assertEqual((RESULTS / "REPORT.md").read_bytes(), generate().encode())

    def test_single_regression_counts_once(self):
        changed = [dict(row) for row in self.oracle]
        changed[0]["prediction"] = "NO" if changed[0]["prediction"] == "YES" else "YES"
        result = evaluate("dev", changed, self.oracle)["paired_comparison"]
        self.assertEqual(result["fixed"], 0)
        self.assertEqual(result["regressed"], 1)


if __name__ == "__main__":
    unittest.main()
