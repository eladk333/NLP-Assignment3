# Part 5: LLM validation

**Script:** `validate.py`. **Outputs:**
- `validation_outputs.jsonl`: one line per generated question. It has the question, the with-text answer, the no-text answer, and for each whether it matches the span and how.
- `summary.md`: the table below
- `validation.png`: chart of the main rates

## Procedure
For each of the 246 generated questions (all 100 pairs), the model (Qwen4, thinking off, T=0) is called twice:
1. **With text:** "Answer the question using ONLY the text below. Reply with the shortest span copied from the text… If the text does not answer the question, reply exactly: UNANSWERABLE".
2. **Without text:** "Answer the question from your own knowledge. Reply with a short answer only… If you cannot know the answer, reply exactly: UNKNOWN".

**Equivalence rule** (`llm.answer_matches`):
- First, a normalized string match: lowercase, no punctuation or articles, then equal or one contains the other.
- Otherwise, a separate yes/no LLM call: "do these two answers refer to the same thing?"
- 97.6% of with-text matches were decided by string match alone.

The no-text answer is compared both with the span and with the model's own with-text answer.

**A pitfall we hit and fixed.** Even with thinking off, Qwen4 sometimes answered the no-text prompt with a plain-text "Thinking Process: …" preamble. With a 40-token cap, 38/246 answers were truncated mid-reasoning. 13 of those still counted as matches because the span appeared inside the truncated text; the rest counted as wrong. We fixed it in three ways and reran:
- added a system prompt
- added "Do not explain or show your reasoning"
- raised the cap to 200 tokens and kept only the final answer line (`llm.qa`)

The 11 long answers that remain are genuine answers, just verbose or hedged.

The fix changed the numbers by more than noise: no-text → span went from 46.7% to 41.1%, and UNKNOWN from 15.9% to 32.1%. The stricter prompt makes the model abstain more instead of guessing, so the no-text rate is sensitive to the prompt.

**Caveats of the matching rule:**
- Containment is character-level and works in both directions. A multi-candidate answer such as "her father, Michael Jackson, Stevie Wonder…" counts as matching "Michael Jackson".
- The YES/NO equivalence call is capped at 4 tokens and its reply isn't saved. A leaked preamble there would silently count as NO. It only decides the ~2% of cases the string match doesn't.

## Results
| measure | all 100 pairs | 20 gold pairs |
|---|---|---|
| questions | 246 | 39 |
| with text → span | 99.2% | 100.0% |
| with text → UNANSWERABLE | 0.0% | 0.0% |
| no text → span | 41.1% | 30.8% |
| no text → same as with-text answer | 40.2% | 30.8% |
| no text → UNKNOWN | 32.1% | 38.5% |
| pairs with ALL questions valid (with text) | 98.0% | 100.0% |

## Discussion
**With the text, almost every question is answered correctly.** Both failures are real generation errors:
- id 72 asks for Elsner's *origin* ("Silesian") while the span is "Józef Elsner".
- id 85, "Whose estate was Nohant?", has the answer "Sand's", while the span is "Nohant".

As a QA filter this would remove 2/246 questions. That's useful, but the check is easy: the same model wrote the questions *from* the text, so it can find its own answer again.

**Without the text, ~40% are still answered correctly.** These are famous facts: Coldplay, Victoria and Albert's nine children, Chopin's Romantic era, Beyoncé's citing Michael Jackson. Even inauguration trivia can fail: for the 2009-inauguration question the model guessed "Love Will Keep Us Together" instead of "America the Beautiful". Questions about obscure details (Chopin's tutors, the Beichuan Fault slip) get UNKNOWN or a wrong guess.

The 20-pair subset is harder (30.8%). Its texts are 10 Beyoncé, 7 Chopin (mostly his early life: tutors, sister, portraitist), the Federal Register, a Bond plot and an earthquake fault, and many of its questions target minor details. A high no-text rate means the question doesn't *require* reading the text. For a reading-comprehension dataset that is a weakness, and it can be used as a filter in the other direction too.

**"Same as with-text answer" is almost identical to "→ span"** (40.2 vs 41.1%), because the with-text answer is almost always the span.

**Nondeterminism.** vLLM batches requests, so T=0 is not bit-exact across runs: two runs of the same script differed by ~2 points on the no-text rates. Numbers should be read as ±2 points.
