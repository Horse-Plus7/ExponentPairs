# Reproduction guide

## Offline replay

After cloning, run the following from the repository root with Python 3.10 or later.

```bash
python3 -m unittest -v
python3 dataset.py
python3 report.py > results/REPORT.md
git diff --exit-code -- data results
shasum -a 256 -c SHA256SUMS
```

On Linux, `sha256sum -c SHA256SUMS` also works. This verifies data, recorded decisions and the scorecard. Re-running inference is optional. The runners refuse to overwrite existing prediction files.

## Re-run MathAcc

The original runs used CPython 3.12.3 and the two commits below. Install in a fresh environment with Python 3.12. The commands use the same dependencies for both revisions. Run them from this repository in a new shell. GitHub access is required for source downloads.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
scratch=$(mktemp -d)
base=9b617b621d68828bd308206d2f5ab9f5ab81c414
patch=41324808779f8c779611c0a60006c99e6f72e922
git clone --no-checkout https://github.com/Horse-Plus7/evalscope.git "$scratch/scope"
git -C "$scratch/scope" checkout --detach "$base"
python -m pip install -e "$scratch/scope" 'math-verify[antlr4_13_2]==0.9.0' 'latex2sympy2-extended==1.11.0' 'sympy==1.14.0' 'antlr4-python3-runtime==4.13.2'
for run in main patch; do
  if [ "$run" = patch ]; then git -C "$scratch/scope" checkout --detach "$patch"; fi
  for split in test dev; do
    file="$scratch/$run.$split.jsonl"
    python run_evalscope.py "$split" "$file"
    cmp "$file" "results/$run.$split.jsonl"
  done
done
```

Each row makes a fresh `MathAcc().apply([answer], [reference])` decision on the full output text. The runner reads only input files. No ground-truth verdicts are passed to EvalScope. Parser dependencies are pinned above. Transitive dependencies and platform-specific execution paths may change.

## Re-run the local Qwen judge

The recorded run used an Apple M2 with Metal, Ollama 0.33.2, one worker, raw ChatML, temperature 0, seed 42, context 512 and up to 8 new tokens. The exact prompt and stop sequence are in [run_ollama.py](run_ollama.py). Test ran before dev. The server received one request per item in file order, with no conversation history, retries, constrained decoding or external tools. Each JSONL file records the unedited response text.

With Ollama running on localhost, the following commands create a local model alias from the [Qwen GGUF repository](https://modelscope.cn/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF). The model file is 491,400,032 bytes. Use a fresh alias or model directory if the name already exists.

```bash
scratch=$(mktemp -d)
url=https://modelscope.cn/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/2e50b77b0eee3083842019e257b74854323d880a/qwen2.5-0.5b-instruct-q4_k_m.gguf
curl -fL "$url" -o "$scratch/model.gguf"
echo "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  $scratch/model.gguf" | shasum -a 256 -c -
echo 'FROM ./model.gguf' > "$scratch/Modelfile"
ollama create exponentpairs-qwen -f "$scratch/Modelfile"
for split in test dev; do
  python3 run_ollama.py "$split" "$scratch/qwen.$split.jsonl"
  python3 score.py "$split" "$scratch/qwen.$split.jsonl" --against "results/qwen.$split.jsonl"
done
```

For a different loopback port, add `--port PORT` to the runner and set the Ollama CLI host accordingly. Hardware, runtime and quantization can affect fresh outputs even at temperature zero. Use the stored decisions to reproduce the published figures exactly.
