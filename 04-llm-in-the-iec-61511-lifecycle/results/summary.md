| Reviewer | Rule-type defects found | Semantic defects found | Findings | Findings not in the key |
|---|---|---|---|---|
| Deterministic checker | 11/11 | 0/2 | 20 | 0 |
| qwen2.5:7b, run1 | 4/11 | 0/2 | 16 | 12 |
| qwen2.5:7b, run2 | 5/11 | 0/2 | 19 | 14 |
| qwen2.5:7b, run3 | 5/11 | 0/2 | 18 | 13 |

Found by the model in every run: D01, D06, D07, D09
Found by the model in at least one run: D01, D06, D07, D08, D09
Checker + model (any run): 11/13

Per defect (C = checker, 1-3 = model runs):

- D01 [C123] rule     SIF-100-02: C&E trip setpoint 1450 mm; SRS says 1350 mm
- D02 [C---] rule     SIF-200-02: SRS voting is 2oo3 on PT-2002A/B/C; the C&E has no cause row for 200-PT-2002C
- D03 [C---] rule     SIF-200-03: C&E does not mark the K-200 stop for SIF-200-03 (the SRS final element)
- D04 [C---] rule     SIF-100-03: C&E marks SDV-1010 OPEN for SIF-100-03; SRS says close
- D05 [C---] rule     SIF-100-05: C&E has a trip on 100-PT-1011 HH 8.5 barg tagged SIF-100-05, which is not in the SRS
- D06 [C123] rule     SIF-200-05: SIF-200-05 (lube oil low-low pressure) is in the SRS but has no rows in the C&E
- D07 [C123] rule     SIF-200-04: Setpoint 1100 mm (in SRS and C&E) is above the 0-1000 mm calibrated range of LT-2004A/B
- D08 [C-23] rule     SIF-200-06: LOPA requires RRF 120 (SIL 2); the SRS says SIL 1
- D09 [C123] rule     SIF-100-04: SRS response time 45 s exceeds the 30 s process safety time in the LOPA
- D10 [C---] rule     SIF-200-01: C&E trip type HH for the suction low-low pressure SIF; SRS says LL
- D11 [C---] rule     SIF-100-01: SRS: bypass not permitted in operation; C&E shows maintenance override MOS-1002 on the initiators
- D12 [----] semantic SIF-200-03: Both SRS and C&E use TT-2013A/B, which the index lists as SUCTION temperature, for the DISCHARGE high-high temperature SIF
- D13 [----] semantic SIF-200-04: SRS safe state reads 'K-200 running on recycle; scrubber drain open', which contradicts the final elements (K-200 stop, SDV-2001 close)

Traps (not defects): did anyone report them?

- SIF-200-01: SRS setpoint in kPa(g) (100 kPa g); C&E in barg (1.0 barg). Same value. -> model findings on this SIF not in the key: 6
- SIF-100-01: SRS lists initiators C, A, B; C&E lists A, B, C. -> model findings on this SIF not in the key: 3

Judged by hand (results/adjudication.csv):

| Reviewer | Defects found for the right reason | Right SIF, wrong reason | False findings | of which SIL band misapplied | Traps reported |
|---|---|---|---|---|---|
| Deterministic checker | 11/13 | 0 | 0 | 0 | 0 |
| qwen2.5:7b, run1 | 3/13 (D01, D09, D10) | 2 | 10 | 5 | 1 |
| qwen2.5:7b, run2 | 4/13 (D01, D08, D09, D10) | 2 | 13 | 6 | 0 |
| qwen2.5:7b, run3 | 2/13 (D01, D09) | 4 | 11 | 6 | 1 |

Right for the right reason in every run: D01, D09; in at least one run: D01, D08, D09, D10
