# 05 · SPI and AI: checking and filling the instrument database from outside the tool

Companion code for the article
[SPI and AI: checking and filling the instrument database from outside the tool](https://andreybaranovskiy.com/articles/spi-and-ai-instrument-database).

A synthetic instrument index "as exported" from a design tool, with the line and equipment lists and an extract of
a vendor data book. Part A checks the export against itself and the process data. Part B proposes values for the
blank cells (a join in code for process data, a local language model for the vendor's free text) and passes every
proposal through a gate before it may go into a change file for the tool's own import. All data is fictional.

## What it shows

All numbers from `results/summary.md` (qwen2.5:7b, local, three runs, 16 and 21 Dec 2026).

- **Checking (part A).** 14 rules in standard-library Python found 12 of 12 injected defects in the 37-row
  export, with 0 false findings, and reported none of the 4 traps.
- **Filling from the process data.** A join in code on line or equipment id filled 57 of 57 cells correctly and
  left the 3 it could not fill blank. The model, given the same table, got 46, 41 and 44 of the 57 right.
- **Filling from the vendor's text.** Of 100 data-book cells (90 fillable), the model got 79, 79 and 77 right, with
  11, 11 and 13 wrong and 1, 3 and 3 invented. It converted none of the 7 ranges given in psig, kPa(g) or degF in
  any run, and took the meter capacity for the calibrated range in every run.
- **The gate** (the quote is in the source, and the index passes the same rules with the value applied). On the
  pipeline of join plus model, it accepted 114, 111 and 106 correct values, let 6, 8 and 10 wrong or invented ones
  through, and rejected 22, 25 and 28 correct ones, every one of them for its quote.
- **The quote check** was first strict (the whole quote verbatim) and was changed, after reading run 1, to check
  each quoted sentence. Strict would have rejected 71, 66 and 76 correct values; by sentence rejects 36, 37 and 42.
  Both variants are in `summary.md`.

## What it is not

A demonstration with fictional data. Nothing was run inside SPI or any other design tool: the code reads a CSV
export and writes a CSV change file. The column names are this repository's, not a vendor's export format. The
flange rating rule is a screening check without temperature derating, not a pressure-temperature rating check.
Not a substitute for an engineer's review of the data.

## Contents

| path | what it is |
|---|---|
| `testset/make_testset.py` | builds the export, the process data, the data book and the answer key |
| `testset/index_export.csv` | 37 rows: area 100 complete with 12 injected defects and 4 traps; area 200 with 160 blank cells |
| `testset/process_data.csv` | line and equipment list: fluid, operating and design conditions |
| `testset/databook.txt` | vendor data book extract, free text |
| `testset/truth.json` | the defects, the traps, and the value each blank cell should get (or blank, if the sources do not say) |
| `index_check.py` | the checker: rules C00-C13, standard library only |
| `fill.py` | the join in code, the model prompts and run, and the gate |
| `score.py` | scores the checker and every fill method against the key; writes `results/` |
| `test_index_check.py` | tests for every rule, the gate and the retrieval |
| `results/fills/` | every model answer from the runs in the article |
| `results/summary.md`, `results/model_cells.csv` | the scores, and every model cell with its evidence and the gate's decision |
| `results/changes_*.csv` | the change files each method would hand to an engineer |

## The rules

| rule | checks |
|---|---|
| C00 | required fields are blank (reported separately: it is the to-do list for filling) |
| C01 / C02 | duplicate tags; tag format |
| C03 | instrument type agrees with the tag letters |
| C04 | units fit the measured variable |
| C05 | LRV is below URV |
| C06 | the operating pressure or temperature of the line or equipment is inside the calibrated range |
| C07 | the line or equipment exists in the process data (ids compared without spaces, hyphens or case) |
| C08 / C09 | fluid and design conditions agree with the process data |
| C10 | IO type fits the instrument type (a local gauge has none) |
| C11 | transmitters of one A/B/C group agree on system, IO type, range and units |
| C12 | flange PN rating is not below the design pressure (screening only) |
| C13 | connection, material, fluid and units are in the project's lists |

## Run it (no model, no API key)

```
python index_check.py
python fill.py join
python score.py
python -m unittest -v
```

Python 3.10+, standard library only.

## Run a model yourself

```
ollama pull qwen2.5:7b
python fill.py live --runs 3      # answers go to results/fills/run1..3; an interrupted run resumes
python score.py
```

Set `OLLAMA_URL` to use another host.

## Using it on your own project

Export the instrument index to `index_export.csv` (rename your columns to the ones here, or change `load()`), the
line and equipment lists to `process_data.csv`, and put the vendor text in `databook.txt`. Change the lists in
`index_check.py` (tag pattern, units, connections, materials) to your project's. Then
`python index_check.py --dir yourfolder`. Load the accepted rows of a change file with your tool's own import,
after an engineer has reviewed them.

## Licence and trademarks

MIT (see `LICENSE` at the root of the repository). SmartPlant Instrumentation (SPI) is a trademark of Hexagon.
This work is independent and not affiliated with or endorsed by Hexagon.

Author: Andrey Baranovskiy
