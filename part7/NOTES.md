# Part 7: Manual evaluation

> **The judgments in `manual_eval.json` are a DRAFT filled in by Claude**, like part 1's draft. Review them and correct them before submission. Then rerun `python part7/manual_eval.py summarize` to regenerate `summary.md` and `manual_vs_llm.png`.

> **Anchoring caveat:** the draft labels were made with the LLM judge's labels shown next to each question. The human–judge agreement below is therefore inflated, and it should be redone blind when you review.

## Procedure
- `python part7/manual_eval.py init` builds the worksheet `manual_eval.json` for the 20 gold pairs. Each pair has its text, our gold questions, and every generated question with empty fields.
- **Per question:**
  1. **fluency:** 3/2/1, the same scale as the LLM judge
  2. **answerability:** CONSISTENT/PARTIAL/DIFFERENT/UNANSWERABLE, the same scale as the judge
  3. **good:** 1/0, meaning "would we keep it in the gold set as is?"

  Criteria 1–2 deliberately reuse the judge's scales so human and LLM labels can be compared one-to-one. "Good" is binary because it is a keep/drop decision. It is stricter than 1+2: a correct but vague or contorted question is not "good".
- **Per set:**
  - `gold_covered`: how many of our gold facts the generated set asks about
  - `extra_valid`: good generated questions whose fact is missing from our gold set
  - `paraphrase_dups`: redundant generated questions
  - a free-text note

## Results (draft)
- **Question level, 39 questions:**
  - fluency 3: 84.6%; fluency 2: 15.4%
  - CONSISTENT: 97.4%; PARTIAL: 1 question (id 91)
  - good: **34/39 (87.2%)**
- **Set level:**
  - Gold-fact coverage is **40/45**, and **17/20** sets are exhaustive. The misses:
    - id 50: blackface cover and spokesperson facts
    - id 65: the inference question "which birth date is not accepted"
    - id 91: "addresses Bond by name", and a garbled question
  - Paraphrase duplicates appear in only 1/20 sets (id 50: "What is the name of the French fashion magazine?").
  - No valid generated fact was missing from our gold set (extra_valid = 0).
  - The model *merges* facts we split, e.g. id 15, where one question lists all three publications, and id 1.
- **Agreement with the automatic methods, on these 39 questions:**

| comparison | agreement |
|---|---|
| fluency, human vs LLM judge (exact) | 89.7% |
| answerability, human vs LLM judge (4 classes) | 100% |
| CONSISTENT vs not, human vs Part 5 validation | 97.4% |

The 4-class answerability agreement is 100% in this run. An earlier run of the judge disagreed on id 9; see the Part 6 note on nondeterminism.

## What we learn
- **Answer-correctness is the easy criterion.** Human, judge and validation all agree that nearly every question on these 20 pairs is answered by the span.
- **The model's real failures are elsewhere, and only humans flag them:**
  - **Fluency or naturalness**, where the judge is lenient: it gives 3 where we give 2.
  - **Vagueness**, e.g. id 50: "What is the name of the French fashion magazine?".
  - **Subtle misreadings that keep the right answer**, e.g. id 91: "leader of the Spectre *meeting*".
  - **Coverage of facts never asked**, which no per-question metric can see.

  Exhaustiveness needs the gold set, or a human looking at the text.
