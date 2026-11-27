"""Ask a language model to answer each question from the top 5 retrieved clauses, with citations.

  python answer.py prompts                   write every prompt to results/prompts/<config>/<qid>.json
  python answer.py live --model qwen2.5:7b   call an OpenAI-compatible endpoint now (default: local Ollama)
                                             answers go to results/answers/<config>/<qid>.json

Two configurations, the same model and prompt:
  A  everything in the project folders is indexed (R4 in eval_retrieval.py)
  B  the document register decides what is indexed (R5)
Set LLM_BASE_URL (default http://localhost:11434/v1) and LLM_API_KEY if your endpoint needs one.
"""
import argparse
import json
import os
import urllib.request
from pathlib import Path

import eval_retrieval as ev
import kb

HERE = Path(__file__).parent
RESULTS = HERE / "results"

SYSTEM = """You answer engineering questions from project documents. Use only the excerpts given.
Each excerpt starts with a label: [document number Rev X, clause N heading].
Rules:
- Answer in one or two sentences.
- Cite every clause you used: document number, revision and clause number exactly as in its label.
- For each citation, copy the exact sentence you relied on, word for word, into "quote".
- If excerpts disagree, use the latest revision and any approved amendment, and say so.
- If the excerpts do not answer the question, answer "Not stated in the documents provided." and give no citations.
Reply with JSON only, in this form:
{"answer": "...", "citations": [{"doc": "...", "rev": "...", "clause": "...", "quote": "..."}]}"""

CONFIGS = {"A": ev.CONFIGS[3][2], "B": ev.CONFIGS[4][2]}


def context(chunks):
    return "\n\n".join(f"{c.label()}\n{c.text}" for c in chunks)


def prompts():
    out = {}
    for name, cfg in CONFIGS.items():
        r, _ = ev.make(cfg)
        for q in ev.QUESTIONS:
            hits = r.search(q["q"], 5)
            out[(name, q["id"])] = {"system": SYSTEM,
                                    "user": f"Question: {q['q']}\n\nExcerpts:\n\n{context(hits)}",
                                    "retrieved": [c.cid for c in hits]}
    return out


def call(model, system, user):
    base = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
    body = json.dumps({"model": model, "temperature": 0,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "none")})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["prompts", "live"])
    ap.add_argument("--model", default="qwen2.5:7b")
    a = ap.parse_args()
    for (cfg, qid), p in prompts().items():
        if a.mode == "prompts":
            d = RESULTS / "prompts" / cfg
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{qid}.json").write_text(json.dumps(p, indent=1), encoding="utf-8")
        else:
            raw = call(a.model, p["system"], p["user"])
            d = RESULTS / "answers" / cfg
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{qid}.json").write_text(json.dumps({"model": a.model, "raw": raw}, indent=1), encoding="utf-8")
            print(cfg, qid, raw[:100].replace("\n", " "))


if __name__ == "__main__":
    main()
