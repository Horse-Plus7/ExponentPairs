"""One independent, greedy Qwen ChatML judgment per row, using a local Ollama server."""

import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

from dataset import ROOT, SPLITS, encode, read

SYSTEM = (
    "Act as a math grader. Does the candidate answer represent exactly the same number as "
    "the reference? e or E denotes a power of ten. Ignore presentation and language. "
    "Reply YES if equal or NO otherwise. Output one word only."
)
OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 8, "num_ctx": 512, "stop": ["<|im_end|>"]}


def prompt(row):
    question = f"Candidate: {row['answer']}\nReference: {row['reference']}\nVerdict:"
    return (
        f"<|im_start|>system\n{SYSTEM}<|im_end|>\n"
        f"<|im_start|>user\n{question}<|im_end|>\n<|im_start|>assistant\n"
    )


def generate(row, model, port):
    payload = dict(model=model, prompt=prompt(row), stream=False, raw=True, options=OPTIONS)
    request = Request(
        f"http://127.0.0.1:{port}/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        return json.load(response)["response"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=SPLITS)
    p.add_argument("output", type=Path)
    p.add_argument("--model", default="exponentpairs-qwen")
    p.add_argument("--port", type=int, default=11434)
    args = p.parse_args()
    rows = read(ROOT / "data" / f"{args.split}.inputs.jsonl")
    with args.output.open("xb") as out:
        for i, row in enumerate(rows, 1):
            reply = generate(row, args.model, args.port)
            out.write(encode([dict(id=row["id"], prediction=reply)]))
            if i % 64 == 0:
                out.flush()
                print(i, "/", len(rows), flush=True)
