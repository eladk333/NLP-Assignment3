# Part 3: Basic statistics

**Script:** `stats.py`. **Outputs:** `stats.md` (tables), `num_questions.png` (distribution), `question_length.png` (length boxplot).

**Length metric:** words per question (whitespace tokens). It's simple, readable, and close enough to tokens for comparing sets.
The original SQuAD questions are included as an extra reference point only.

| set | pairs | questions | q/pair mean | median | std | min–max | words/q mean |
|---|---|---|---|---|---|---|---|
| LLM, all 100 | 100 | 246 | 2.46 | 2 | 1.60 | 1–10 | 12.74 |
| LLM, 20 gold pairs | 20 | 39 | 1.95 | 2 | 1.00 | 1–4 | 11.77 |
| Gold (ours), 20 | 20 | 45 | 2.25 | 2 | 1.21 | 1–4 | 9.93 |
| SQuAD original, 100 | 100 | 336 | 3.36 | 3 | 0.67 | 3–6 | 9.86 |

## Observations
- **Count.** On the same 20 pairs the LLM asks slightly *fewer* questions than we did (1.95 vs 2.25). Part 7 shows that the gap is mostly merged facts, e.g. id 15, where one question bundles 3 publications, and a few missed facts (ids 50, 65, 91).
- **Distribution.** Both the LLM and our gold set are dominated by 1–2-question pairs: the span usually appears in one or two facts.
  - SQuAD always has ≥3 questions, because crowdworkers were asked for several questions per paragraph. Many of those are paraphrases, which is why SQuAD has more questions per pair than either set.
  - The LLM has a long tail (two pairs with 10) where the text *lists* many things about the span.
- **Length.** LLM questions are ~2–3 words longer than ours and SQuAD's (12.7 vs 9.9). The model copies more context into the question ("…in the epicentral area", "…due to her curves and the term's catchiness"). That makes its questions more specific, and sometimes less natural.
