# 04 · Where an LLM may sit in the IEC 61511 lifecycle, and where it must not

Companion code for the article
[Where an LLM may sit in the IEC 61511 lifecycle, and where it must not](https://andreybaranovskiy.com/articles/llm-in-the-iec-61511-lifecycle).

A synthetic SIS safety requirements specification (SRS), cause and effect matrix (C&E), LOPA summary and
instrument index for ten SIFs, with thirteen injected defects and two traps. It includes a deterministic consistency
checker, a script that asks a language model to do the same review, and a scorer. All data is fictional.

## What is here

| path | what it is |
|---|---|
| `testset/make_testset.py` | builds a clean, consistent document set, then injects the defects; writes the answer key |
| `testset/srs.json`, `ce.csv`, `lopa.csv`, `instrument_index.csv` | the four documents "as issued" |
| `testset/truth.json` | the 13 defects (11 rule-type, 2 semantic) and the 2 traps |
| `srs_check.py` | the checker: 12 rules (R01-R12), standard library only |
| `test_srs_check.py` | tests for every rule, plus a test that the checker finds every rule-type defect and nothing else |
| `review.py` | builds one review prompt per SIF (plus one for the whole C&E) and runs them on a local Ollama model |
| `score.py` | scores the checker and the saved model reviews against the key |
| `results/reviews/` | the 33 model answers from the run in the article (qwen2.5:7b, local, 3 runs, 7 Dec 2026) |
| `results/adjudication.csv` | my verdict on every model finding: right, wrong reason, false, or trap |
| `results/summary.md`, `results/llm_findings.csv` | the scores and every model finding |

## The rules

| rule | checks |
|---|---|
| R01 / R02 | every SRS SIF is in the C&E; every C&E trip belongs to an SRS SIF |
| R03 | the initiator tags agree |
| R04 | voting agrees, and MooN matches the number of initiators and cause rows |
| R05 | setpoints agree, after converting units in code |
| R06 | trip direction agrees (HH/H against LL/L) |
| R07 / R08 | every initiator trips every SRS final element, with the right action (close, open, stop) |
| R09 | the setpoint is inside the transmitter's calibrated range in the index |
| R10 | the SIL agrees with the band for the LOPA risk reduction factor |
| R11 | the SIF response time does not exceed the process safety time |
| R12 | no override in the C&E where the SRS says bypass is not permitted |

## Run it (no model, no API key)

```
python srs_check.py
python score.py
python -m unittest -v
```

Python 3.10+, standard library only.

## Run a model yourself

```
ollama pull qwen2.5:7b
python review.py live --runs 3      # answers go to results/reviews/run1..3
python score.py
```

Set `OLLAMA_URL` to use another host. The model's findings are matched to the key by SIF and category, which is
generous. Judge them yourself, as in `results/adjudication.csv`, before quoting a score.

## Using it on your own project

Export the SRS SIF tables to `srs.json` (or change `load()` to read your format), the C&E to `ce.csv` with
one row per initiator and one column per final element (C, O or S in the cells), the LOPA summary and the
instrument index, then run `python srs_check.py --dir yourfolder`. Add the rules your project needs: the code is
short on purpose.

## Notes

- A clean result means the four documents agree with each other. It does not mean any of them is right.
  Setpoints, SIL targets and the completeness of the SRS are engineering judgements for a competent person.
- If you use this on a project, record the version and its test results in the verification record, and treat it
  as a tool in the reviewer's hands, not as the reviewer.
