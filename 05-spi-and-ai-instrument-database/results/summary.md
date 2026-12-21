# Results: article 05, checking and filling the instrument index

## Part A: the checker on the export

37 rows. Defects found: 12 of 12. False findings: 0. Traps reported: 0 of 4.

| rule | tag | finding |
|---|---|---|
| C01 | 100-PT-1018 | tag appears 2 times |
| C02 | 100-TT1019 | tag does not match NNN-AAA-NNNN[A] |
| C03 | 100-FT-1015 | FT tag with type 'Level transmitter', expected 'Flow transmitter' |
| C04 | 100-TI-1014 | units 'barg' for a T measurement |
| C05 | 100-FT-1010 | LRV 50000 is not below URV 0 |
| C06 | 100-PT-1001 | operating 6.5 barg outside range 0-6 |
| C06 | 100-TT-1009 | operating 40 degC outside range -40-30 |
| C07 | 100-PI-1013 | 'V-110' is not in the process data |
| C08 | 100-LT-1003 | fluid 'Cooling water', process data 'Natural gas / condensate' |
| C09 | 100-PT-1002B | design_pressure_barg 10, process data 12 |
| C10 | 100-XV-1017 | IO type 'AI', expected 'DO' |
| C11 | 100-PT-1002C | system 'DCS' differs from the rest of group 100-PT-1002 |

Missed: none.

## Part B: filling the blank cells

20 rows, 160 blank cells, 147 of them fillable from the sources; 13 must stay blank.

| method | cells | correct | wrong | invented | missed | blank, right | accepted correct | accepted wrong or invented | rejected correct |
|---|---|---|---|---|---|---|---|---|---|
| code: join on line or equipment | 60 | 57 | 0 | 0 | 0 | 3 | 57 | 0 | 0 |
| model, run1: process-data fields | 60 | 46 | 6 | 2 | 5 | 1 | 32 | 2 | 14 |
| model, run1: data-book fields | 100 | 79 | 11 | 1 | 0 | 9 | 57 | 6 | 22 |
| pipeline, run1: code join + model for the data book | 160 | 136 | 11 | 1 | 0 | 12 | 114 | 6 | 22 |
| model, run2: process-data fields | 60 | 41 | 9 | 2 | 7 | 1 | 29 | 0 | 12 |
| model, run2: data-book fields | 100 | 79 | 11 | 3 | 0 | 7 | 54 | 8 | 25 |
| pipeline, run2: code join + model for the data book | 160 | 136 | 11 | 3 | 0 | 10 | 111 | 8 | 25 |
| model, run3: process-data fields | 60 | 44 | 7 | 0 | 6 | 3 | 30 | 0 | 14 |
| model, run3: data-book fields | 100 | 77 | 13 | 3 | 0 | 7 | 49 | 10 | 28 |
| pipeline, run3: code join + model for the data book | 160 | 134 | 13 | 3 | 0 | 10 | 106 | 10 | 28 |
| model, same value in all 3 runs: data-book fields | 100 | 76 | 9 | 1 | 5 | 9 | 56 | 6 | 20 |
| pipeline, consensus of 3 runs | 160 | 133 | 9 | 1 | 5 | 12 | 113 | 6 | 20 |

### The quote check, strict against by sentence (model, all eight fields)

| run | proposed | correct rejected: strict | correct rejected: by sentence | wrong or invented rejected: strict | wrong or invented rejected: by sentence |
|---|---|---|---|---|---|
| run1 | 145 | 71 | 36 | 13 | 12 |
| run2 | 145 | 66 | 37 | 21 | 17 |
| run3 | 144 | 76 | 42 | 16 | 13 |

### The vendor's phrasings, per run (model cells that the phrasing decides)

| phrasing | cells | run1: correct or blank, right | run2: correct or blank, right | run3: correct or blank, right |
|---|---|---|---|---|
| range in psig, kPa(g) or degF, to convert (URV) | 7 | 0 | 0 | 0 |
| configured range next to meter capacity (URV) | 1 | 0 | 0 | 0 |
| superseded range: must stay blank (LRV, URV, units) | 3 | 2 | 0 | 0 |
| 'as item 15 except' (range, connection, material) | 5 | 5 | 5 | 5 |

Model: qwen2.5:7b, local, through Ollama. Answers per run: run1 20 (0 unparsable), run2 20 (0 unparsable), run3 20 (0 unparsable).

### Model verdicts per field, all runs together

| field | correct | wrong | invented | missed | blank, right |
|---|---|---|---|---|---|
| fluid | 43 | 2 | 0 | 12 | 3 |
| design_pressure_barg | 48 | 3 | 2 | 6 | 1 |
| design_temp_degC | 40 | 17 | 2 | 0 | 1 |
| lrv | 47 | 7 | 2 | 0 | 4 |
| urv | 30 | 24 | 2 | 0 | 4 |
| units | 50 | 4 | 3 | 0 | 3 |
| process_connection | 57 | 0 | 0 | 0 | 3 |
| wetted_material | 51 | 0 | 0 | 0 | 9 |

Every model cell, with its evidence and the gate's decision: `results/model_cells.csv`.
