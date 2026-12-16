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

| method | cells | correct | wrong | invented | missed | blank, right | accepted wrong or invented | rejected correct |
|---|---|---|---|---|---|---|---|---|
| code: join on line or equipment | 60 | 57 | 0 | 0 | 0 | 3 | 0 | 0 |
| model, run1: process-data fields | 60 | 46 | 6 | 2 | 5 | 1 | 2 | 14 |
| model, run1: data-book fields | 100 | 79 | 11 | 1 | 0 | 9 | 6 | 22 |
| pipeline, run1: code join + model for the data book | 160 | 136 | 11 | 1 | 0 | 12 | 6 | 22 |

### The quote check, strict against by sentence (model, all eight fields)

| run | proposed | correct rejected: strict | correct rejected: by sentence | wrong or invented rejected: strict | wrong or invented rejected: by sentence |
|---|---|---|---|---|---|
| run1 | 145 | 71 | 36 | 13 | 12 |

Model: qwen2.5:7b, local, through Ollama. Answers per run: run1 20 (0 unparsable).

### Model verdicts per field, all runs together

| field | correct | wrong | invented | missed | blank, right |
|---|---|---|---|---|---|
| fluid | 16 | 0 | 0 | 3 | 1 |
| design_pressure_barg | 17 | 0 | 1 | 2 | 0 |
| design_temp_degC | 13 | 6 | 1 | 0 | 0 |
| lrv | 16 | 2 | 0 | 0 | 2 |
| urv | 10 | 8 | 0 | 0 | 2 |
| units | 17 | 1 | 1 | 0 | 1 |
| process_connection | 19 | 0 | 0 | 0 | 1 |
| wetted_material | 17 | 0 | 0 | 0 | 3 |

Every model cell, with its evidence and the gate's decision: `results/model_cells.csv`.
