# Part 4: ROUGE

**Script:** `rouge_eval.py`. **Outputs:**
- `rouge_table.md`: the per-pair P/R/F table for R-2, R-L and R-W, plus averages (report item 1)
- `rouge_scores.jsonl`: the same numbers as JSON
- `best_mid_worst.md`: the actual sets behind the best, middle and worst F for each metric (item 2)

## Implementation details
- **Linearization** follows the spec (`metrics.linearize`): sort the questions, wrap each in `<BOQ> q <EOQ>`, and join them with newlines.
- **The markers become tokens.** rouge-score's tokenizer lowercases and drops non-alphanumerics, so `<BOQ>`/`<EOQ>` become the tokens `boq`/`eoq`. These shared tokens inflate overlap a little for every pair.
- **ROUGE-W is our own code.** rouge-score does not implement it: `RougeScorer(['rougeW'])` raises `Invalid rouge type`. `metrics.rouge_w` implements Lin (2004) weighted LCS with f(k)=k^1.2 on rouge-score's own tokenizer, and `python metrics.py` runs its self-checks.

## Averages over the 20 pairs
| | P | R | F |
|---|---|---|---|
| ROUGE-2 | 0.601 | 0.617 | 0.600 |
| ROUGE-L | 0.668 | 0.682 | 0.665 |
| ROUGE-W | 0.569 | 0.584 | 0.568 |

## Best / middle / worst vs. our own ranking (draft judgments, to review)
| metric | best | middle | worst |
|---|---|---|---|
| R-2 | id 45 (1.00) | id 30 (0.67) | id 55 (0.25) |
| R-L | id 45 (1.00) | id 73 (0.64) | id 70 (0.39) |
| R-W | id 45 (1.00) | id 73 (0.50) | id 70 (0.30) |

- **id 45:** the generated question is *identical* to ours.
- **id 55, the R-2 "worst":** both gold facts are covered by two good questions ("Who introduced House of Deréon together with Beyoncé?" / "Who co-founded Beyond Productions with Beyoncé?"). They are just worded differently from ours ("With whom did…").
- **id 70, the R-L / R-W "worst":** a perfect 3/3 set, all good, worded differently ("Who was Fryderyk's elder sister?" vs. "What was the name of Chopin's elder sister?").

**The ranking doesn't match our judgment.** Manually, all three sets in each triplet are about equally good: full coverage, no bad question. The metrics' order reflects *how close the wording is to ours*, not quality.

None of the three variants tracks our judgment better on these triplets. Truly worse sets do exist, e.g. id 50 (1/3 coverage) and id 91 (a garbled question), but they land mid-table (R-L 0.39 and 0.51). R-2 is the most wording-sensitive: one changed word breaks two bigrams. R-W punishes broken runs even more. R-L is the most tolerant.

**If we had to pick one: ROUGE-L,** applied set-wise (see below). LCS tolerates insertions such as the LLM's longer questions, and it's the easiest to interpret.

## Alternative: set-matched ROUGE (`metrics.rouge_matched`)
Each gold question is matched to its best generated question, which gives recall. Each generated question is matched to its best gold question, which gives precision.

This ignores ordering and the alphabetical-sort artifact. Under the linearized version, two sets with the same questions in a different "first word" order align badly, and LCS can match words *across* question boundaries.

| | P | R | F |
|---|---|---|---|
| linearized R-L | 0.668 | 0.682 | 0.665 |
| **set-matched R-L** | 0.714 | 0.677 | 0.692 |
| linearized R-2 | 0.601 | 0.617 | 0.600 |
| set-matched R-2 | 0.603 | 0.564 | 0.578 |

Recall is per *gold question*, so a missed fact costs exactly 1/n_gold. That makes it a direct coverage proxy, which the linearized score is not.

It is still lexical. A paraphrase scores low and a fluent wrong question scores high, so it measures "same wording", not "same question".

## Pros and cons, briefly (for the report)
**Pros:**
- Cheap, deterministic and reproducible.
- Rewards copying the right entities and relations from the text.

**Cons:**
- Many valid paraphrases exist for one question, so ROUGE against a single human wording punishes good questions (ids 55, 70).
- Linearization adds the shared `boq`/`eoq` tokens and lets LCS match words across question boundaries.
- It says nothing about whether the answer is the span, or whether the question is fluent.

**Better options:**
- Set-matching as above.
- Matching with a threshold, then reporting coverage and precision as counts.
- Embedding similarity (BERTScore) instead of n-grams.
- Answer-based evaluation: does a QA model recover the span? That is Part 5.
