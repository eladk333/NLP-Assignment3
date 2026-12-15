# Part 6: LLM as a judge

**Script:** `judge.py`. **Outputs:**
- `llm_judge_outputs.jsonl`: one line per question, with the fluency score, answerability label, a one-sentence reason, and the raw reply
- `summary.md`: tables, plus the cross-tab against Part 5
- `judge.png`: distributions

## Procedure and scales
One call per generated question: same model, thinking off, T=0, JSON reply. The judge sees the text, the intended answer and the question.
- **Fluency, 3 levels:**
  - 3 = grammatical, fluent, natural
  - 2 = understandable but awkward or with a minor error
  - 1 = ungrammatical or unclear

  A 5-point scale gave us nothing more to read in practice. Three levels separate "fine", "would edit" and "bad".
- **Answerability, 4 categories:**
  - CONSISTENT = answerable, and the answer is the intended span
  - PARTIAL = the answer overlaps the span but is broader or narrower, or the question is ambiguous
  - DIFFERENT = answerable, but with something else
  - UNANSWERABLE

  Categorical rather than numeric, because the failure *type* matters and maps directly onto Part 5's outcomes.

## Results (all 100 pairs / 20 gold pairs)
| | all 100 | 20 gold |
|---|---|---|
| fluency 3 / 2 / 1 | 97.2% / 2.8% / 0% | 94.9% / 5.1% / 0% |
| CONSISTENT | 96.7% | 97.4% |
| PARTIAL / DIFFERENT / UNANSWERABLE | 2.0% / 0.8% / 0.4% | 2.6% / 0% / 0% |
| agreement with Part 5 (CONSISTENT ⇔ span recovered) | 96.7% | 97.4% |

## Agreement and disagreement with validation (Part 5)
Both processes say "fine" for ~96% of questions. The interesting part is the disagreements:
- **The judge catches a real error that validation also caught:** id 72, "nationality or regional origin of Józef Elsner" → DIFFERENT.
- **The judge misses one validation caught:** id 85, "Whose estate was Nohant?", is rated CONSISTENT, but its answer is "Sand('s)", not "Nohant". Asked *directly*, the judge sees the span in the question and approves it. Validation, which actually *performs* the task, exposes the problem.
- **The judge flags questions validation passes:**
  - Some are genuinely weak: id 91, a garbled "Who was Bond asked to investigate…"; id 13, the answer is arguably "the New York metropolitan area".
  - Some are wrong flags:
    - id 3, "What song on B'Day shares its name with Beyoncé's tour band?" → DIFFERENT, although song and band are both "Suga Mama".
    - id 11, "What instrument did Chopin write two concertos for?" → UNANSWERABLE, although the text says "two piano concertos".

  In several of these the judge's own *reason* argues for CONSISTENT and ends with the opposite label ("…so the answer is actually correct and consistent"). Without reasoning, the label is committed before the explanation.
- **Run-to-run variation.** A rerun of the judge changed a few labels, e.g. the id 9 "Bootylicious single" question went from DIFFERENT to CONSISTENT. Small categories, such as 5 PARTIAL or 2 DIFFERENT, are noisy.

**Takeaway.** Judge and validation agree on the easy majority. Validation is better at "is the answer the span", because it is the task itself and needs no interpretation. The judge adds the fluency dimension, which validation cannot measure, but its fluency scores are lenient: humans gave 2 more often (Part 7).
