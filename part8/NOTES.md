# Part 8: Wrap-up (draft for the report's last chapter)

> Draft written by Claude. The "human" numbers come from the **draft** Part 7 labels, which still need your review. Rerun `part7/manual_eval.py summarize` after correcting them and update the numbers here.

## The process in one paragraph
- **Part 1:** we annotated 20 pairs by hand, 45 questions (2.25 per pair).
- **Part 2:** Qwen4-35B-A3B (FP8, no reasoning) generated questions for all 100 pairs. We compared four prompts, and the best one has the model list the facts involving the span, then write one question per fact (2.46 q/pair).
- **Part 3:** statistics.
- **Part 4:** ROUGE against our gold set.
- **Part 5:** the same LLM validated each question by answering it, with and without the text.
- **Part 6:** the LLM judged fluency and answerability directly.
- **Part 7:** we judged the same questions and sets by hand.

## Results across methods (20 gold pairs unless noted)
| method | what it says |
|---|---|
| ROUGE-L F (linearized / set-matched) | 0.665 / 0.692: "moderately similar to ours" |
| Validation with text (100 pairs) | 99.2% answered with the span |
| Validation without text (100 pairs) | 41.1% answered with the span |
| LLM judge, CONSISTENT (100 pairs) | 96.7%; fluency 3 for 97.2% |
| Human: CONSISTENT / good / gold-fact coverage | 97.4% / 87.2% / 40 of 45 |

## Correlations and lessons
- **ROUGE tracks coverage only moderately** (Spearman ρ ≈ 0.5 between per-pair R-L F and gold-fact coverage). The non-exhaustive sets (ids 50, 91, 65) are all in the bottom five. But perfect sets that are merely worded differently (ids 70, 55) sit right beside them, so a single score can't separate the two. ROUGE measures closeness to one human wording.
- **Validation, judge and human agree on answer-correctness** (96–100%). They only differ on a handful of edge cases, and those edge cases are where the methods differ in kind:
  - Validation *does* the task, so it catches id 85 ("Whose estate was Nohant?"), which the judge approves.
  - The judge *reads* the question, so it flags ambiguity (id 91) that validation passes.
  - The judge sometimes contradicts its own stated reason (ids 3, 11).
- **Quality beyond correctness is where humans add most:** naturalness, vagueness, subtle misreadings, and above all *coverage*.
  - The model's sets are slightly smaller than ours, because it merges facts and misses inference questions (id 65).
  - Per-question metrics, automatic or LLM, cannot see a question that was never asked.
- **The prompt mattered more than anything else we tried.**
  - Zero-shot produced 1.8× more questions, mostly paraphrases.
  - The "list facts first" prompt cut the paraphrases.
  - Self-refine fixed duplicates but sometimes broke grammar.
- **Practical issues with a small model:**
  - Hidden reasoning leaks as plain text even with thinking off (Part 5).
  - The output isn't fully deterministic even at T=0 with batching.
  - Enumeration texts cause question explosions (10 questions for the Northwestern list).

## Using the same LLM to evaluate its own output
- **What it can measure well:** surface properties that need no knowledge beyond the text, such as fluency and "does the text answer this with X". For these it is cheap, consistent, and agreed with us ~97% on answerability.
- **Where it is weak:**
  - **Shared blind spots.** The model that misread id 85 also approves it when judging, so it repeats its own mistake.
  - **Leniency.** On the same 39 questions, fluency was 94.9% "perfect" by the judge vs. 84.6% by us.
  - **Label/explanation inconsistency** without reasoning.
  - **No view of what's missing.** Exhaustiveness and coverage need a reference or a human.
- **When it's a good idea:**
  - As a *filter or QA signal* over large outputs. Validation by performing the task is more trustworthy than asking for a verdict.
  - When the judge is a different or stronger model than the generator.
  - When it's calibrated on a human-labelled sample, as our 20 pairs are.
- **When it's not:**
  - As the sole evaluation of the same model.
  - For subtle quality: naturalness, vagueness.
  - For set-level properties.

  It complements human evaluation; it doesn't replace it.
