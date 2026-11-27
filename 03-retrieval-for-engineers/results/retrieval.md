| Config | What changes | Right clause first | Right clause in top 5 | Stale copy ranked above it | ...and it says something different |
|---|---|---|---|---|---|
| R1 | Fixed 400-character windows, BM25 | 14/28 | 25/28 | 10/28 | n/a |
| R2 | Clause chunks with their address (title, clause no.), BM25 | 9/28 | 26/28 | 14/28 | 5/28 |
| R3 | + character n-grams, fused (RRF) | 10/28 | 25/28 | 14/28 | 5/28 |
| R4 | + project glossary, clause numbers looked up | 10/28 | 28/28 | 16/28 | 6/28 |
| R5 | + document register (current revisions, TQ amendments) | 26/28 | 28/28 | 0/28 | 0/28 |

Right clause not first, or a stale copy above it, per config:

- R1: q01, q02, q05, q06, q07, q10, q16, q17, q18, q19, q20, q21, q27, q28
- R2: q01, q02, q04, q05, q06, q10, q13, q14, q15, q16, q17, q18, q19, q20, q21, q25, q26, q27, q28
- R3: q01, q02, q04, q05, q06, q13, q14, q15, q16, q17, q18, q19, q20, q21, q25, q26, q27, q28
- R4: q01, q02, q04, q05, q06, q13, q14, q15, q16, q17, q18, q19, q20, q21, q25, q26, q27, q28
- R5: q21, q26
