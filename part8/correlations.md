Spearman ρ over the 20 gold pairs (one value per pair). `distinct` = number of different values the signal takes;
with few distinct values (or a constant), ρ rests on a handful of pairs or is undefined (nan).

| signal | distinct | ρ vs human: gold-fact coverage | ρ vs human: good rate | ρ vs human: mean fluency |
|---|---|---|---|---|
| ROUGE-2 F | 18 | 0.38 | 0.25 | -0.17 |
| ROUGE-L F | 18 | 0.50 | 0.41 | -0.01 |
| ROUGE-W F | 19 | 0.50 | 0.39 | 0.01 |
| set-matched ROUGE-L F | 19 | 0.47 | 0.38 | -0.08 |
| set-matched ROUGE-L recall | 19 | 0.51 | 0.34 | -0.09 |
| validation: with text → span | 1 | nan | nan | nan |
| validation: no text → span | 5 | 0.06 | -0.20 | 0.07 |
| judge: mean fluency | 2 | 0.61 | 0.61 | 0.39 |
| judge: CONSISTENT rate | 1 | nan | nan | nan |
| human: mean fluency | 3 | 0.09 | 0.31 | — |
| human: good rate | 4 | 0.68 | — | 0.31 |
| human: gold-fact coverage | 4 | — | 0.68 | 0.09 |

ROUGE variants against each other:

| | ROUGE-2 F | ROUGE-L F | ROUGE-W F |
|---|---|---|---|
| ROUGE-2 F | 1.00 | 0.75 | 0.75 |
| ROUGE-L F | 0.75 | 1.00 | 1.00 |
| ROUGE-W F | 0.75 | 1.00 | 1.00 |
