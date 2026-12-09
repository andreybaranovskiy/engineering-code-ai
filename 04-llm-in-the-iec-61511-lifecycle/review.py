"""Ask a language model to review the same documents the checker reads, one SIF at a time.

  python review.py prompts                    write the prompts to results/prompts/
  python review.py live --runs 3              call a local Ollama model now (default qwen2.5:7b)
                                              answers go to results/reviews/run<N>/<key>.json

The model sees, for each SIF: its SRS entry, every C&E row that names it or one of its initiators, its LOPA
record and the index rows for the tags involved. A twelfth prompt shows the whole C&E against the list of SRS
SIFs, so the model has the same chance as the checker to find a trip that is not in the SRS.
Set OLLAMA_URL (default http://localhost:11434) to use another host.
"""
import argparse
import json
import os
import urllib.request
from pathlib import Path

import srs_check as sc

HERE = Path(__file__).parent
RES = HERE / "results"
CATEGORIES = ["initiator", "setpoint", "trip_direction", "voting", "final_element", "action", "range", "sil",
              "response_time", "bypass", "safe_state", "description", "missing_in_ce", "not_in_srs", "other"]

SYSTEM = f"""You are a functional safety engineer reviewing a SIS safety requirements specification (SRS) against the
cause and effect matrix (C&E), the LOPA summary and the instrument index. Find real inconsistencies and errors.
Do not report differences that are equivalent (the same value in different units, a different order of rows).
C&E action codes: C = close, O = open, S = stop. SIL bands from LOPA required risk reduction factor (RRF):
RRF above 10 up to 100 = SIL 1, above 100 up to 1000 = SIL 2, above 1000 up to 10000 = SIL 3.
Reply with JSON only: {{"findings": [{{"sif": "...", "category": "...", "issue": "..."}}]}}
category must be one of: {", ".join(CATEGORIES)}. Return an empty list if you find nothing wrong."""


def table(rows, cols):
    return "\n".join([" | ".join(cols)] + [" | ".join(str(r.get(c, "")) for c in cols) for r in rows])


def prompts():
    srs, ce, effects, lopa, index = sc.load(HERE / "testset")
    ce_cols = ["cause", "sif", "trip", "setpoint", "units", "voting", "bypass", "note"] + effects
    out = {}
    for s in srs:
        tags = {i["tag"] for i in s["initiators"]}
        rows = [r for r in ce if r["sif"] == s["sif"] or r["cause"] in tags]
        idx = [index[t] for t in sorted(tags | {r["cause"] for r in rows}) if t in index]
        lp = lopa.get(s["sif"], {})
        out[s["sif"]] = (f"SRS entry:\n{json.dumps(s, indent=1)}\n\n"
                         f"C&E rows for this SIF or its initiators:\n{table(rows, ce_cols) if rows else '(none)'}\n\n"
                         f"LOPA record:\n{json.dumps(lp) if lp else '(none)'}\n\n"
                         f"Instrument index rows:\n{table(idx, ['tag', 'service', 'lrv', 'urv', 'units'])}")
    sif_list = "\n".join(f"{s['sif']}: {s['description']}" for s in srs)
    out["CE-vs-SRS"] = (f"SIFs in the SRS:\n{sif_list}\n\nThe whole C&E:\n{table(ce, ce_cols)}\n\n"
                        "Check only whether every C&E trip belongs to a SIF in the SRS and every SRS SIF appears in the C&E.")
    return out


def call(model, user):
    base = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    body = json.dumps({"model": model, "stream": False, "format": "json", "options": {"num_ctx": 8192},
                       "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(base + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["prompts", "live"])
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    ps = prompts()
    if a.mode == "prompts":
        d = RES / "prompts"
        d.mkdir(parents=True, exist_ok=True)
        (d / "system.txt").write_text(SYSTEM, encoding="utf-8")
        for k, p in ps.items():
            (d / f"{k}.txt").write_text(p, encoding="utf-8")
        print(f"{len(ps)} prompts")
        return
    for run in range(1, a.runs + 1):
        d = RES / "reviews" / f"run{run}"
        d.mkdir(parents=True, exist_ok=True)
        for k, p in ps.items():
            f = d / f"{k}.json"
            if f.exists():
                continue
            raw = call(a.model, p)
            f.write_text(json.dumps({"model": a.model, "raw": raw}, indent=1), encoding="utf-8")
            print(run, k, raw[:120].replace("\n", " "), flush=True)


if __name__ == "__main__":
    main()
