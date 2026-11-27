# 03 · Retrieval for engineers: a project knowledge base that cites the clause

Companion code for the article
[Retrieval for engineers: a project knowledge base that cites the clause](https://andreybaranovskiy.com/articles/retrieval-for-engineers).

A small project document set with revisions, technical queries and an uncontrolled site copy. It comes with
clause-level retrieval, a document register that decides what may be indexed, a prompt that asks a model for
cited answers, a citation checker, and the scoring. All documents and values are fictional.

## What is here

| path | what it is |
|---|---|
| `corpus/make_corpus.py` | builds the document set: 6 specifications (3 of them with a superseded revision), 2 technical queries, 1 uncontrolled copy |
| `corpus/docs/`, `corpus/site-copies/` | the documents as text, one numbered clause per paragraph |
| `corpus/register.csv` | the document register: revision, status, and which clause each TQ amends |
| `corpus/questions.json` | 30 questions with the clause that answers each, the right value and the superseded one |
| `corpus/glossary.csv` | the project glossary used for query expansion (CCTV, UPS, IDF, footage, outdoor, ...) |
| `kb.py` | clause chunking, BM25, character n-grams, rank fusion, glossary expansion, the register filter |
| `eval_retrieval.py` | measures retrieval one change at a time (R1 to R5) |
| `answer.py` | builds the prompts; calls any OpenAI-compatible endpoint (default: a local Ollama) |
| `cite_check.py` | the citation checker, C1 to C7 |
| `score.py` | scores the saved answers and reports what the checker caught |
| `test_kb.py` | tests |
| `results/` | the retrieval table, the 60 answers from the run in the article (qwen2.5:7b, local, 27 Nov 2026), and the scores |

## Reproduce the numbers (no model, no API key)

```
python eval_retrieval.py
python score.py
python -m unittest -v
```

Python 3.10+, standard library only.

## Run a model yourself

```
ollama pull qwen2.5:7b
python answer.py live --model qwen2.5:7b      # answers go to results/answers/A and B
python score.py
```

Any OpenAI-compatible endpoint works: set `LLM_BASE_URL` (default `http://localhost:11434/v1`) and,
if it needs one, `LLM_API_KEY`. Configuration A indexes everything in the folders; B lets the register decide.

## Using it on your own documents

- Export each specification to text with one numbered clause per paragraph. `kb.chunk_clauses` reads a
  heading line `5.2 Recording retention` followed by its text, and the document number and revision from the
  first three lines.
- Export your document register to `register.csv` with the same columns. The `file` column is how an
  uncontrolled copy is recognised: a file whose header names a document and revision the register does not
  hold *at that path* is not indexed.
- Write 20 to 30 questions your team actually asks, with the clause that answers each. That afternoon is the
  most useful part of the exercise.

## Notes

- There is no embedding model here, on purpose: everything runs with the standard library. `kb.Retriever`
  takes any ranking, so a dense retriever can be fused in with `kb.rrf` in a few lines.
- The checker knows nothing about the right answer. It only tests the citation against the documents and the
  register, so it cannot catch a wrong answer that quotes a current clause correctly.
