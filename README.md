# ExponentPairs

[![Offline replay](https://github.com/Horse-Plus7/ExponentPairs/actions/workflows/replay.yml/badge.svg)](https://github.com/Horse-Plus7/ExponentPairs/actions/workflows/replay.yml)

**Can a math grader distinguish a number from its mantissa when the wording changes?**

A synthetic diagnostic for rule-based graders and LLM judges. It measures numerical equivalence decisions on scientific notation. All 1,536 cases, labels, raw grader responses, scoring code and regression tests are included.

[Results by format](results/REPORT.md) · [Reproduce the runs](REPRODUCE.md) · [中文说明](README.zh-CN.md) · [Related EvalScope pull request](https://github.com/modelscope/evalscope/pull/2790)

## Why pairs?

A grader that reads only the first decimal token in `The result is 1.25e3` makes two mistakes. It rejects 1250 and accepts 1.25. An ordinary positive-only test misses the second failure.

Each four-way block also swaps the two values. The same candidate and the same reference each appear once with each label. The following numbers illustrate the construction.

| Candidate | Reference 1250 | Reference 1.25 |
|---|---|---|
| The result is 1.25e3 | YES | NO |
| The result is 1250e-3 | NO | YES |

One family renders this block eight ways. The controls are plain decimal, bare scientific notation and a LaTeX box. Other formats are an answer label, two English sentences, a multiline reply and a Chinese sentence. Each format tests the same numerical decisions.

## Replay in under a minute

Python 3.10+ and the standard library are enough to check the committed files and recompute the results. No inference, credentials or network access are needed after cloning.

```bash
git clone https://github.com/Horse-Plus7/ExponentPairs.git
cd ExponentPairs
python3 -m unittest -v
python3 report.py
python3 score.py test results/patch.test.jsonl --against results/main.test.jsonl
```

To regenerate the corpus, run `python3 dataset.py` and then `git diff --exit-code -- data`. To run your own judge, load only `data/test.inputs.jsonl`. Each row contains `id`, `answer` and `reference`. Save one JSON object per line with exactly two string fields, for example:

```json
{"id":"004e4811b023d694","prediction":"YES"}
```

Run `python3 score.py test predictions.jsonl`. The scorer joins by ID. Missing, duplicate or extra IDs fail validation. After stripping whitespace and normalizing case, only YES and NO are valid. Invalid verdicts count as incorrect and are reported separately. The labels and grouping keys live in `data/test.labels.jsonl`. Use the dev split to tune a prompt.

## Test results

| Grader | Correct / 1,152 | Accuracy | Both references correct | False accepts | False rejects |
|---|---:|---:|---:|---:|---:|
| Always YES (analytical control) | 576 | 50.00% | 0.00% | 576 | 0 |
| EvalScope MathAcc [base](https://github.com/modelscope/evalscope/commit/9b617b621d68828bd308206d2f5ab9f5ab81c414) | 432 | 37.50% | 37.50% | 360 | 360 |
| EvalScope MathAcc [proposed patch](https://github.com/Horse-Plus7/evalscope/commit/41324808779f8c779611c0a60006c99e6f72e922) | 864 | 75.00% | 75.00% | 144 | 144 |
| Qwen2.5-0.5B-Instruct Q4_K_M as judge | 319 | 27.69% | 9.90% | 515 | 318 |

The patch recovered 432 decisions with zero regressions on this test split. Three short English formats account for every recovery. Both EvalScope revisions missed all 288 decisions in the Chinese and multiline formats. The Qwen run reached 89.58% on the decimal control and 7.64% on bare scientific notation. This is one quantized model, one prompt, one generation per item.

## Protocol and limits

- **Unit of analysis.** The dev split has 12 numerical families and test has 36. Each family has 8 formats × 2 candidates × 2 references. Values and complete answers are disjoint across splits, while templates are shared. The 1,152 test rows are correlated.
- **Oracle.** The generator uses decimal shifts by ±1, ±2 and ±3 and exact rational comparison. Tests independently extract the number from every rendered candidate and verify the label. Both signs and both exponent markers occur. No tolerance, units, expressions or non-finite numbers are included.
- **Scores.** Accuracy counts individual judgments. Pair accuracy requires both reference decisions for a candidate. Block accuracy requires all four decisions for a format and family. Family accuracy requires all 32 decisions. False accept rate uses gold NO as denominator and false reject rate uses gold YES. Invalid replies reduce accuracy separately.
- **Uncertainty.** Accuracy and paired deltas use 5,000 bootstrap resamples of whole numerical families, seed 42. Intervals are conditional on these templates. Identical family scores give a zero-width interval. This does not establish generalization to new formats.
- **Scope.** The suite was motivated by a concrete parser failure and includes formats targeted by the patch. It is a public regression diagnostic with visible labels. Its accuracy gains cannot be extrapolated to production traffic, full math benchmarks or a model's problem-solving ability.

This independent project was developed with OpenAI Codex assistance. It has no affiliation with the upstream projects. The data are generated from scratch. No model weights or third-party benchmark examples are distributed.
