# ExponentPairs v1 results

Each cell below is recomputed from raw verdicts. See [the protocol](../README.md) for revisions, inference settings and limitations.

## Test

| Grader | Correct | Accuracy [95% CI] | Pair | Block | Entire family | False accept | False reject | Invalid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EvalScope base | 432/1152 | 37.50% [37.50%, 37.50%] | 37.50% | 37.50% | 0.00% | 360 | 360 | 0 |
| EvalScope patch | 864/1152 | 75.00% [75.00%, 75.00%] | 75.00% | 75.00% | 0.00% | 144 | 144 | 0 |
| Qwen2.5-0.5B-Instruct Q4_K_M | 319/1152 | 27.69% [25.61%, 29.77%] | 9.90% | 7.99% | 0.00% | 515 | 318 | 0 |

| Format | EvalScope base | EvalScope patch | Qwen2.5-0.5B-Instruct Q4_K_M |
|---|---:|---:|---:|
| decimal | 100.00% | 100.00% | 89.58% |
| bare | 100.00% | 100.00% | 7.64% |
| boxed | 100.00% | 100.00% | 18.75% |
| label | 0.00% | 100.00% | 11.81% |
| sentence | 0.00% | 100.00% | 23.61% |
| result | 0.00% | 100.00% | 14.58% |
| multiline | 0.00% | 0.00% | 43.75% |
| zh | 0.00% | 0.00% | 11.81% |

Paired change from base to patch is +37.50 percentage points. 432 judgments switched to correct and 0 switched to incorrect.

## Dev

| Grader | Correct | Accuracy [95% CI] | Pair | Block | Entire family | False accept | False reject | Invalid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EvalScope base | 144/384 | 37.50% [37.50%, 37.50%] | 37.50% | 37.50% | 0.00% | 120 | 120 | 0 |
| EvalScope patch | 288/384 | 75.00% [75.00%, 75.00%] | 75.00% | 75.00% | 0.00% | 48 | 48 | 0 |
| Qwen2.5-0.5B-Instruct Q4_K_M | 127/384 | 33.07% [28.65%, 37.24%] | 10.94% | 9.38% | 0.00% | 170 | 87 | 0 |

| Format | EvalScope base | EvalScope patch | Qwen2.5-0.5B-Instruct Q4_K_M |
|---|---:|---:|---:|
| decimal | 100.00% | 100.00% | 93.75% |
| bare | 100.00% | 100.00% | 10.42% |
| boxed | 100.00% | 100.00% | 22.92% |
| label | 0.00% | 100.00% | 16.67% |
| sentence | 0.00% | 100.00% | 35.42% |
| result | 0.00% | 100.00% | 18.75% |
| multiline | 0.00% | 0.00% | 50.00% |
| zh | 0.00% | 0.00% | 16.67% |

Paired change from base to patch is +37.50 percentage points. 144 judgments switched to correct and 0 switched to incorrect.

## Interpretation

Each numerical family uses the same eight formats. A fixed set of failing formats yields a zero-width interval over these families. The intervals do not capture uncertainty over new templates, prompts or model runs.

A constant YES verdict scores 50% accuracy and 0% pair accuracy on both splits. All three evaluated graders miss at least one item in every family.
