# NLP Assignment 3: Prompting, Question Generation and Evaluation

**Names and IDs:** _TODO_

> **Status: draft.** Parts 1 and 7 hold judgments drafted by an AI assistant (Claude), which the authors still have to check and correct (see §1 and §7). Every number here comes from the files in this repository and can be regenerated with the commands in `README.md`.

**Model.** `Qwen/Qwen4-35B-A3B-FP8`: a mixture-of-experts model with 35B total parameters (under the 40B limit), about 3B of them active per token. It was served locally with vLLM on one NVIDIA L40S. Every call used `enable_thinking=False`, `reasoning_effort="off"` and temperature 0. The client code is in `llm.py`.

**Deliverables:**

| file | content |
|---|---|
| `part1/annotations.jsonl` | gold set |
| `part2/generations.jsonl` | generated questions |
| `part5/validation_outputs.jsonl` | validation outputs |
| `part6/llm_judge_outputs.jsonl` | LLM-judge outputs |

All four use one id convention: `id` / `pair_id` is the 0-based line number in `assignment/data.jsonl`.

---

## 1. Manual annotation

**Selection.** We chose 20 pairs at random (`random.seed(42)` over shuffled indices). We kept at most one pair per context, so all 20 texts are different. The ids are 1, 9, 10, 15, 30, 37, 41, 42, 45, 48, 50, 55, 56, 65, 70, 73, 76, 78, 91, 92. The worksheet showed only the text and the span; the SQuAD questions were removed.

**Format.** `annotations.jsonl` has one object per pair: `id`, `title`, `answer_span`, `context` and `questions` (a list of strings). `part2/generations.jsonl` uses the same format; the validation and judge outputs have one row per question, keyed by `pair_id` and `q_index`.

**Result.** 45 questions, 2.25 per pair on average (range 1–4).

**Guidelines.**
1. Write one question per distinct fact in the text that leads to the span.
2. According to the text, the answer must be exactly the span.
3. Questions must be fluent and understandable to someone who has read the text.

**Judgment calls.**
- **Paraphrase vs. new question.** In id 91, "Who is the leader of Spectre?" and "Whom does Bond identify at the Spectre meeting?" count as the same fact, so we kept only the first. In id 15, publishing the Federal Register, the Code of Federal Regulations and the Statutes at Large count as three questions (different objects). Reviewing the set, we found we did not apply one rule everywhere. Id 50's "which French magazine in 2011" and "which magazine, blackface" are arguably one fact. The rule we should have stated is: *a different predicate or a different event makes a new question; a different way to identify the same event does not.*
- **One-question pairs.** Ids 10, 30, 41, 42, 45, 48 and 56 admit only one question: the span appears once, in a single fact.
- **Inference questions.** Id 65's "Which birth date of Chopin is not generally accepted as correct?" combines two sentences. We kept it, but it is the weakest gold item.
- **Span form.** In id 55 the span is "her mother", and the text also names her ("Tina"). We phrased the questions so the natural answer is "her mother".

**Reflection.** _TODO (authors): time spent, how hard comprehensiveness was, and disagreements between us._ The hardest part was deciding when two questions are "the same". Our gold sets have only 2.25 questions per pair, while the SQuAD sets in the data have 3.36. Many SQuAD sets contain paraphrases, and 6 of the 100 even repeat a question verbatim.

---

## 2. Automatic generation

The prompt is built only from `context` and `answer_span`; the SQuAD questions are never shown to the model.

### Methods tried (`part2/generate.py`)

| variant | prompt |
|---|---|
| `zeroshot` | One-sentence task description; "one question per line". |
| `fewshot` | Explicit rules (comprehensive, distinct, answer exactly the span, fluent, text only) and two hand-written examples. One is the assignment's own example; the other is an invented Eiffel Tower text, not from the data. |
| `facts` | The same rules and examples, plus a structured JSON output with three fields: `facts` (every statement in the text that involves the span), `candidates` (one question per fact) and `questions` (the final list, after dropping wrong-answer candidates and merging paraphrases). |
| `refine` | Self-refinement: a second call reviews the `fewshot` list. It removes wrong or duplicate questions, fixes wording and adds missed facts. |

### Comparison (`part2/compare.md`)

| variant | q/pair (100) | R-2 F | R-L F | R-W F | set-matched R-L F | self-check: answered with the span |
|---|---|---|---|---|---|---|
| **facts** | 2.46 | **0.600** | **0.665** | **0.568** | **0.692** | **97.6%** |
| refine | 2.57 | 0.588 | 0.633 | 0.531 | 0.675 | 95.7% |
| fewshot | 3.14 | 0.552 | 0.600 | 0.492 | 0.669 | 96.2% |
| zeroshot | 4.37 | 0.427 | 0.479 | 0.385 | 0.645 | 95.0% |

- The ROUGE columns are computed against our 20 gold sets, with the spec's linearization (§4). "Set-matched" scores each question against its best counterpart instead of comparing two long strings (defined in §4).
- The last column (the self-check) covers all of a variant's questions over the 100 pairs (246 for `facts`). The same model answers each question from the text, and we check with the §5 matching rule whether the answer is the span. Per-question rows are in `variants/<v>.qa_check.jsonl`. Because the same model generated the questions, this measures self-consistency, not independent validation.
- The self-check has a known flaw. It was scored before we fixed answer extraction for replies the model gives in JSON form, so it contains a few parse failures (the "answer" is `}`): 2 for `facts`, 2 for `refine`, 1 for `zeroshot`. The raw replies were not saved, so we cannot re-extract them. Scored by §5's final pipeline, `facts` gets 98.0%. `facts` stays first either way; the order of the other three could change, since they are within about one point of each other.

### Final method: `facts`

It is best on every column. On the 20 gold pairs it generates 1.95 questions per pair, against our 2.25; `refine` is closer in size (2.15), `fewshot` (2.80) and `zeroshot` (4.20) over-generate.

- **Zero-shot.** It writes several phrasings of the same fact. For id 1, three of its four questions ask which band "Hymn for the Weekend" is by.
- **Few-shot.** The rules and examples reduce this, but the model still writes about one question per surface phrasing, not per fact.
- **Facts.** Asking first for an explicit list of facts gives the model a unit to count ("one question per fact"). We think that is where most of the gain comes from, though we did not run an ablation to separate the fact list from the JSON format.
- **Refine.** It removes duplicates but sometimes breaks a fluent question while "fixing" it. In id 1 it dropped a needed "with": "Which British rock band did Beyoncé make an uncredited featured appearance on the track …?". It also costs two calls per pair.

**Is `facts` "reasoning"?** The assignment asks for low or no reasoning effort. Qwen4's thinking mode was off for every call, and no generation reply contains a reasoning trace (we checked all raw replies in `part2/variants/`). The fact list is a structured part of the visible output: it decomposes the task, but it is not a free-form chain of thought. We think this is within the rules, but a reader may disagree. In that case the method to use is `fewshot`, which produces no intermediate output. It is 0.065 lower in R-L F and over-generates more (3.14 questions per pair). Every later part could be rerun on it with `python part2/generate.py --final fewshot`.

**Caveats.**
- The ROUGE columns come from the same 20 pairs that §4 reports on, so the chosen method's §4 scores are slightly optimistic.
- Differences between `facts` and `refine` are small (set-matched R-L 0.692 vs. 0.675, n=20), and we did not test them for significance.

### Known defects of the final output
- **Wrong target.** Id 72 asks "What was the nationality or regional origin of Józef Elsner…?" (answer: Silesian; span: Józef Elsner). Id 85 asks "Whose estate was Nohant?" (answer: Sand; span: Nohant).
- **Paraphrase pairs that survived the merge step:**
  - id 72: two "who taught him at the Conservatory" questions
  - id 17: "In what year did Prince Albert die?" and a reworded version of it
  - id 97: "known as the Buddha" vs. "known as 'the awakened one'"
  - id 78: two "who went to Berlin with Chopin" questions
- **Misreading that keeps the span.** Id 77 asks "Which student's fascination influenced some of Chopin's works…?". In the text the fascination is Chopin's (with the student), not hers. The answer is still the span, so validation passes it. The judge's own reason notes the problem, but it still labels the question CONSISTENT.
- **Enumeration explosion.** Ids 8 and 13 get 10 questions each, because their texts list 10 things about the span. Id 8's first question copies the whole list (67 words), and the next nine ask about each item separately.

---

## 3. Basic statistics (`part3/stats.md`)

We measure length in words per question (whitespace tokens). This is simple and readable. Counting characters gives the same ordering: 70.2 vs. 58.8 characters on the 20 gold pairs.

| set | pairs | questions | q/pair mean | median | std | min–max | words/q mean | words/q median |
|---|---|---|---|---|---|---|---|---|
| LLM, all 100 | 100 | 246 | 2.46 | 2 | 1.60 | 1–10 | 12.74 | 12 |
| LLM, 20 gold pairs | 20 | 39 | 1.95 | 2 | 1.00 | 1–4 | 11.77 | 12 |
| Gold (ours), 20 | 20 | 45 | 2.25 | 2 | 1.21 | 1–4 | 9.93 | 9 |
| SQuAD original, 100 | 100 | 336 | 3.36 | 3 | 0.67 | 3–6 | 9.86 | 9 |

![questions per pair](part3/num_questions.png)

*Figure 1. Questions per pair, as a fraction of pairs in each set.*

![question length](part3/question_length.png)

*Figure 2. Words per question (box = quartiles, line = median, triangle = mean).*

- **Count.** On the same 20 pairs, the LLM asks slightly fewer questions than we did (1.95 vs. 2.25). The manual comparison in §7 explains why:
  - **Missed facts (the main reason).** Ids 50, 65 and 91 miss 6 of our facts between them.
  - **Merged facts.** In id 15, one question lists all three publications.
  - With n=20, a difference of 0.3 per pair is small. The subset is also not representative. The LLM generates 1.95 questions per pair there but 2.46 over all 100, so the span takes part in fewer facts than average in the texts we annotated.
- **Distribution.** Both the LLM and our gold set are dominated by pairs with 1–2 questions, because the span usually takes part in one or two facts.
  - The LLM has a long tail: two pairs with 10 questions, both enumeration texts.
  - SQuAD never has fewer than 3 questions, and 74 of 100 pairs have exactly 3. This looks like a selection effect: the course staff probably chose pairs with at least 3 questions. Several SQuAD sets contain paraphrases, and 6 repeat a question verbatim.
- **Length.** On the same pairs, LLM questions are about 1.8 words longer than ours (11.8 vs. 9.9; median 12 vs. 9). The model copies more of the context into the question, e.g. id 9: "…in the 2000s due to her curves and the term's catchiness". That makes its questions more specific and often less natural.

---

## 4. Evaluation with ROUGE

**Linearization** follows the spec (`metrics.linearize`): sort the questions alphabetically, wrap each in `<BOQ> … <EOQ>`, and join them with newlines. We score with the `rouge-score` package.

**ROUGE-W** is not in `rouge-score`: scoring with `RougeScorer(['rougeW'])` raises `ValueError: Invalid rouge type: rougeW`. We implemented it in `metrics.rouge_w`, following Lin (2004): weighted LCS with f(k)=k^1.2, P and R computed as f⁻¹(WLCS/f(len)), and F as the harmonic mean. It reproduces the worked example in Lin's paper, and with f(k)=k (no weighting) it equals `rougeL` on all 20 pairs. `python metrics.py` runs the self-checks.

**Tokenization side effects.** The tokenizer lowercases text and drops non-alphanumeric characters:
- `<BOQ>`/`<EOQ>` become the ordinary tokens `boq`/`eoq`, which every pair shares. Without them, the average F drops from 0.600 to 0.580 (R-2) and from 0.665 to 0.636 (R-L).
- Accented names are split: "Deréon" becomes `der`, `on`.

### Per-pair scores (`part4/rouge_table.md`)

| id | span | #gold | #gen | R-2 P | R-2 R | R-2 F | R-L P | R-L R | R-L F | R-W P | R-W R | R-W F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Coldplay | 4 | 3 | 0.708 | 0.630 | 0.667 | 0.571 | 0.509 | 0.538 | 0.428 | 0.381 | 0.403 |
| 9 | Bootylicious | 4 | 4 | 0.648 | 0.793 | 0.713 | 0.472 | 0.576 | 0.519 | 0.394 | 0.481 | 0.433 |
| 10 | 1835 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 15 | The Office of the Federal Register | 4 | 2 | 0.680 | 0.515 | 0.586 | 0.846 | 0.647 | 0.733 | 0.665 | 0.509 | 0.576 |
| 30 | her mother | 1 | 1 | 0.571 | 0.800 | 0.667 | 0.667 | 0.909 | 0.769 | 0.596 | 0.813 | 0.688 |
| 37 | Blue Ivy Carter | 2 | 3 | 0.366 | 0.714 | 0.484 | 0.429 | 0.818 | 0.562 | 0.378 | 0.722 | 0.496 |
| 41 | Tidal | 1 | 1 | 0.308 | 0.400 | 0.348 | 0.571 | 0.727 | 0.640 | 0.483 | 0.614 | 0.540 |
| 42 | 300 million | 1 | 1 | 0.733 | 0.733 | 0.733 | 0.875 | 0.875 | 0.875 | 0.729 | 0.729 | 0.729 |
| 45 | America the Beautiful | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 48 | People | 1 | 1 | 0.417 | 0.500 | 0.455 | 0.692 | 0.818 | 0.750 | 0.576 | 0.680 | 0.624 |
| 50 | L'Officiel | 3 | 2 | 0.440 | 0.275 | 0.338 | 0.500 | 0.317 | 0.388 | 0.405 | 0.257 | 0.314 |
| 55 | her mother | 2 | 2 | 0.263 | 0.238 | 0.250 | 0.500 | 0.455 | 0.476 | 0.393 | 0.357 | 0.374 |
| 56 | Romantic era | 1 | 1 | 0.818 | 0.818 | 0.818 | 0.917 | 0.917 | 0.917 | 0.851 | 0.851 | 0.851 |
| 65 | 22 February 1810 | 2 | 1 | 0.462 | 0.250 | 0.324 | 0.714 | 0.400 | 0.513 | 0.561 | 0.314 | 0.403 |
| 70 | Ludwika | 3 | 3 | 0.346 | 0.310 | 0.327 | 0.407 | 0.367 | 0.386 | 0.320 | 0.288 | 0.303 |
| 73 | eolomelodicon | 4 | 4 | 0.672 | 0.804 | 0.732 | 0.588 | 0.702 | 0.640 | 0.458 | 0.546 | 0.498 |
| 76 | Ambroży Mieroszewski | 2 | 2 | 0.750 | 0.750 | 0.750 | 0.560 | 0.560 | 0.560 | 0.443 | 0.443 | 0.443 |
| 78 | Feliks Jarocki | 2 | 2 | 0.400 | 0.435 | 0.417 | 0.577 | 0.625 | 0.600 | 0.454 | 0.492 | 0.473 |
| 91 | Franz Oberhauser | 4 | 2 | 0.577 | 0.429 | 0.492 | 0.593 | 0.444 | 0.508 | 0.442 | 0.331 | 0.379 |
| 92 | 3.5 metres | 2 | 2 | 0.857 | 0.938 | 0.896 | 0.889 | 0.970 | 0.928 | 0.798 | 0.870 | 0.832 |
| **avg** | | 2.25 | 1.95 | **0.601** | **0.617** | **0.600** | **0.668** | **0.682** | **0.665** | **0.569** | **0.584** | **0.568** |

### Best, middle and worst per metric, compared with our ranking (`part4/best_mid_worst.md`)

Middle means the 11th of the 20 pairs sorted by F in ascending order (the upper median). There are ties:
- **Best:** ids 10 and 45 both score F=1.000 on all three metrics. Both are single questions identical to ours, and we show id 45.
- **Middle:** ids 30 and 1 tie for R-2; ids 73 and 41 tie for R-L.

R-L and R-W pick the same three pairs, so there are only two distinct triplets.

| metric | metric's order (F) | our order | agree? |
|---|---|---|---|
| R-2 | 45 (1.00) > 30 (0.67) > 55 (0.25) | 45 > 55 > 30 | top only |
| R-L | 45 (1.00) > 73 (0.64) > 70 (0.39) | 45 > 70 > 73 | top only |
| R-W | 45 (1.00) > 73 (0.50) > 70 (0.30) | 45 > 70 > 73 | top only |

Our reasons:
- **Id 45** is identical to our question.
- **Id 55** covers both of our facts with two natural questions ("Who co-founded Beyond Productions with Beyoncé?" / "Who introduced House of Deréon together with Beyoncé?"). They are only worded differently from ours ("With whom did Beyoncé…").
- **Id 30** is one correct but wordier question ("…credit as the person who helped her fight…").
- **Id 70** is a perfect three-of-three set ("Who was Fryderyk's elder sister?" vs. our "What was the name of Chopin's elder sister?").
- **Id 73** covers all four facts, but two of its questions are awkward ("What instrument did Chopin perform his Rondo Op. 1 on at the concert of 10 June 1825?").

In every triplet the metric gets the trivial best case right and orders the other two by how close their wording is to ours, which is the reverse of our order. On these triplets none of the three variants matches our judgment better than the others.

Across all 20 gold pairs, ROUGE does carry some signal. Its per-pair F correlates with our gold-fact coverage from §7 (Spearman ρ = 0.38 for R-2, 0.50 for R-L and R-W; `part8/correlations.md`). All three incomplete sets (ids 50, 91, 65) are in the bottom five by R-L. But coverage is 1.0 for 17 of the 20 pairs, so this ρ rests on three pairs. Complete sets that are only worded differently (ids 70 and 55) also sit right next to them, so a low score cannot tell "missed facts" from "different wording".

**Choosing one variant: ROUGE-L.**
- LCS tolerates the insertions the LLM makes (its questions are longer).
- It correlates a little better with coverage than ROUGE-2 (ρ = 0.50 vs. 0.38). ROUGE-W ranks the pairs almost identically (ρ = 0.995 between them). Coverage is below 1 for only three pairs, so this is weak evidence and serves only as a tie-breaker.
- It is the easiest to interpret.
- ROUGE-2 is the most sensitive to wording, since one changed word breaks two bigrams.

### Alternatives we tried (`part4/rouge_table.md`)

| metric (average over 20 pairs) | P | R | F |
|---|---|---|---|
| ROUGE-L, linearized (spec) | 0.668 | 0.682 | 0.665 |
| ROUGE-L, set-matched | 0.714 | 0.677 | 0.692 |
| ROUGE-Lsum (LCS computed per line, i.e. per question) | 0.762 | 0.774 | 0.757 |
| ROUGE-L, linearized without BOQ/EOQ | 0.632 | 0.660 | 0.636 |
| ROUGE-2, linearized (spec) | 0.601 | 0.617 | 0.600 |
| ROUGE-2, set-matched | 0.603 | 0.564 | 0.578 |
| ROUGE-1, linearized | 0.788 | 0.796 | 0.780 |

- **Set-matched ROUGE** (`metrics.rouge_matched`): match each gold question to its best-scoring generated question (recall), and each generated question to its best gold question (precision).
  - This removes the order artifacts of a single string. With LCS over one linearized string, words can match across question boundaries, and the alphabetical sort decides which questions line up.
  - A missed gold fact costs at most 1/n_gold of recall. It costs less when the missed question still overlaps some other question.
  - In practice it does not correlate better with coverage: ρ = 0.47 for set-matched F and 0.51 for set-matched recall, against 0.50 for the linearized F.
- **ROUGE-Lsum** computes the LCS per line, so it respects question boundaries. It scores higher because cross-question matching no longer adds noise.

### Reflection on ROUGE for question generation

**Pros.** It is cheap, deterministic and reproducible. It rewards questions that copy the right entities and relations from the text.

**Cons in general.** One question has many valid phrasings. Comparing against one human wording penalizes good questions (ids 55, 70) and rewards fluent wrong ones. A question with a single changed word that asks for a different entity can still score high. ROUGE says nothing about whether the answer is the span, or whether the question is fluent.

**Cons of our usage.** Linearizing a *set* into one string makes the score depend on alphabetical order. LCS can match words across question boundaries, and the shared `boq`/`eoq` tokens inflate every score.

**Better ways to use ROUGE:**
- Score per question with optimal matching. Use the Hungarian algorithm for one-to-one matches, and report coverage and precision as counts above a threshold.
- Use multi-reference ROUGE, scoring each generated question against all gold paraphrases.
- Use ROUGE-Lsum.

**Other ways to evaluate question generation:**
- Embedding similarity (BERTScore).
- Answer-based evaluation: does a QA model recover the span? That is §5.
- LLM or human judgment (§6, §7).

---

## 5. Validation with an LLM

### Procedure (`part5/validate.py`, prompts in `llm.py`)

For each of the 246 generated questions on all 100 pairs, the model is called twice:
1. **With text:** "Answer the question using ONLY the text below. Reply with the shortest span copied from the text… If the text does not answer the question, reply exactly: UNANSWERABLE".
2. **Without text:** "Answer the question from your own knowledge. Reply with a short answer only… Do not explain or show your reasoning. If you cannot know the answer, reply exactly: UNKNOWN".

As a baseline, we ran the same procedure on our own 45 gold questions.

**Answer extraction** (`llm.extract_answer`):
- The model sometimes writes a plain-text "Thinking Process:" preamble even with thinking off, and sometimes answers in JSON.
- We take the text after the last "Final answer", the JSON `answer` field, or the last line.
- Replies like "UNKNOWN", "not sure" or "not available" count as abstentions.

**Equivalence rule** (`llm.answer_matches`):
- **Abstention** counts as a miss.
- **Long answers.** An answer longer than 15 tokens is not the short answer we asked for; it is usually a hedge or a list of candidates. It counts as a miss (`too_long`; 9 no-text answers).
- **Token match.** After normalization (lowercase, accents and punctuation removed, articles dropped), the answer matches if it equals the span, or contains the span as a contiguous token sequence with at most one extra token.
- **LLM check.** Otherwise a separate YES/NO call decides. It sees the text, the question, the reference and the candidate, and is told to say NO for a different or merely related entity, a broader or narrower answer, a list of alternatives, or a cut-off answer.
- **Logging.** Every decision and every judge reply is saved.

**An earlier, more lenient rule** used character containment in both directions and an LLM check without the text. Its outputs are in commit `a24fca5` (`part5/validation_outputs.jsonl`). Reviewing them, we found it had accepted wrong answers: "The National Archives and Records Administration (NARA)" for "The Office of the Federal Register", a list of candidates ("her father, Mathew Knowles, as well as…") for "Michael Jackson", and "the New York metropolitan area" for "New York". So we tightened it. All numbers below use the strict rule.

### Results (`part5/summary.md`)

| measure | generated, all 100 pairs | generated, 20 gold pairs | our gold questions, 20 pairs |
|---|---|---|---|
| questions | 246 | 39 | 45 |
| with text → span | **98.0%** | 100.0% | 95.6% |
|   (decided by token match, share of matches) | 92.9% | 87.2% | 86.0% |
| no text → span | **38.2%** | 25.6% | 20.0% |
| no text → same as with-text answer | 38.2% | 25.6% | 22.2% |
| no text → abstained (UNKNOWN etc.) | 32.1% | 43.6% | 40.0% |
| no text → wrong guess | 29.7% | 30.8% | 40.0% |
| pairs where all questions are valid (with text) | 96.0% | 100.0% | 90.0% |

![validation](part5/validation.png)

*Figure 3. Validation outcomes for the generated questions (all pairs and gold pairs) and for our own gold questions.*

**Output format** (`validation_outputs.jsonl`), one line per question:
- `pair_id`, `q_index` (the question's position in its set), `in_gold_subset`, `model`, `answer_span`, `question`.
- `with_text` and `no_text`, each holding:
  - `answer` (extracted), `raw` (the full reply), `truncated`, `abstained`;
  - `vs_span: {match, how, judge_reply}`, where `how` is `abstained` / `too_long` / `string` / `llm_yes` / `llm_no`.
- `no_text` also has `vs_with_text_answer`, the no-text answer compared with the with-text answer.

`validation_gold_questions.jsonl` has the same format, for our gold questions.

### Discussion

**With the text, 5 of 246 questions fail.** Each failure points to a real problem in the question:
- id 72 asks for Elsner's origin ("Silesian"), not for Elsner.
- id 85, "Whose estate was Nohant?", has the answer Sand.
- id 13, "What is the premier gateway for legal immigration…?" and "…most populous urban agglomerations…", are answered by the *metropolitan area*, not by "New York".
- id 44, "Whom is the song 'Glory' dedicated to?", gets "their child". That is correct but unspecific: the text names Blue Ivy only elsewhere.

Used as a filter, validation would remove these 5 questions (2%) and nothing else. Two of our own gold questions fail:
- id 50, "Whose spokesperson…" → "the magazine". Validation is right here: the natural answer is "the magazine", not the span.
- id 70, "With whom did Chopin occasionally play duets?" → "her brother". A model error.

So the check is not perfect even on human questions.

**Without the text, 38% are still answered correctly.** These are famous facts (Coldplay, Victoria's nine children, "Suga Mama"), plus questions whose wording gives the answer away. 3 of id 8's 10 questions name Northwestern in the centre they ask about ("…the Initiative for Sustainability and Energy at Northwestern?"), and 6 of the 10 are answered "Northwestern University". Obscure details get "UNKNOWN" or a wrong guess (e.g. "Scott Weiland" for "Chris Daughtry").

A question answerable without the text does not *test reading*. For a reading-comprehension dataset that is a weakness, and the no-text rate can be used as a filter in that direction. On the 20 gold pairs, our questions and the LLM's are about equally answerable without the text (20.0% vs. 25.6%).

**"Same as the with-text answer" is almost the same as "→ span".** For the generated questions the two rates are identical (38.2% and 25.6%), because the with-text answer is almost always the span. For our gold questions they differ slightly (22.2% vs. 20.0%), because the with-text answer is sometimes not the span (ids 50 and 70).

**Caveats.**
- **Matcher errors.** Of the 12 no-text matches decided by the LLM check, about 5 are doubtful: "2012" for "January 7, 2012", a hedged "around 30", "Mazurkas and polonaises…" for "Polish", "Third" for "three", and "Sandra Deréon (Tina Knowles)" for "her mother". So the no-text rate is, if anything, slightly too high.
- **Run-to-run variation.** vLLM batches requests, so temperature 0 is not bit-exact across runs. We saw this when rerunning: for example, one of the 39 with-text answers on the gold pairs flipped between runs. We did not keep those intermediate runs, so we cannot quantify the effect. Small differences (a point or two) should not be over-read.
- **Prompt sensitivity.** In an early run, before we added the system prompt and "do not explain" (not committed; recorded in the history of `part5/NOTES.md`), 46.7% of no-text answers matched the span and 15.9% abstained. The matcher has changed since, so we cannot separate the effect of the prompt from that of the matcher.

---

## 6. LLM as a judge

### Procedure (`part6/judge.py`)

There is one call per generated question, on all 100 pairs. The full prompt is in the appendix. The judge sees the text, the span (as the intended answer) and the question. It replies in JSON and writes a short reason before the labels.

**Scales.** We use categories rather than a numeric score, because the *kind* of failure matters and maps onto §5's outcomes.

- **Fluency (3 levels):**

  | score | meaning |
  |---|---|
  | 3 | grammatical, fluent, natural |
  | 2 | understandable but awkward or with a minor error |
  | 1 | ungrammatical or unclear |

  Three levels separate "keep", "would edit" and "bad". The judge never used 1, and neither did we.
- **Answerability (4 categories):**

  | label | meaning |
  |---|---|
  | CONSISTENT | answerable from the text; the answer is the intended span |
  | PARTIAL | the answer overlaps the span but is broader or narrower, or the question is ambiguous |
  | DIFFERENT | answerable, but with something else |
  | UNANSWERABLE | the text does not answer it |

**Order of reason and labels matters.** In a first run (commit `a24fca5`, `part6/llm_judge_outputs.jsonl`) the JSON listed the labels before the reason. The judge sometimes committed to a label and then wrote a reason that contradicted it:
- Id 3 was labelled DIFFERENT, and its reason ended "…which matches the intended answer span".
- Id 85 was labelled CONSISTENT, and its reason said "…making 'Sand' the correct answer".

With the reason first, which is the run reported below, both of these come out right.

### Results (`part6/summary.md`)

| | all 100 pairs (246 q) | 20 gold pairs (39 q) |
|---|---|---|
| fluency 3 / 2 / 1 | 98.4% / 1.6% / 0% | 97.4% / 2.6% / 0% |
| CONSISTENT / PARTIAL / DIFFERENT / UNANSWERABLE | 98.8% / 0% / 1.2% / 0% | 100% / 0% / 0% / 0% |

![judge](part6/judge.png)

*Figure 4. Distribution of the judge's fluency and answerability labels, for all 100 pairs and for the 20 gold pairs.*

**Comparison with validation** (§5, with text):

| judge \ validation | span recovered | not recovered |
|---|---|---|
| CONSISTENT | 241 | 2 |
| DIFFERENT | 0 | 3 |

- **Agreement:** 99.2%. A judge that always said CONSISTENT would agree 98.0%, so raw agreement mostly reflects the majority class. Cohen's κ = 0.75.
- **The 3 questions both flag** are real errors: id 72 (Elsner's origin), id 85 (Nohant) and id 13 ("one of the most populous urban agglomerations" → the metropolitan area).
- **Validation flags, the judge passes (2):** id 13's "premier gateway for legal immigration" (same metropolitan-area problem) and id 44's "Glory" question.
- **The judge flags, validation passes:** none.
- On the 20 gold pairs both say "all fine", so the comparison there has no information.

**Output format** (`llm_judge_outputs.jsonl`), one line per question: `pair_id`, `q_index`, `in_gold_subset`, `answer_span`, `question`, `fluency`, `answerability`, `reason` and `raw` (the full reply).

### Discussion

**Where the two processes agree.** They agree on the clear cases. When the judge writes its reason first, it in effect *performs* the task ("the text says 'Sand's estate at Nohant', so the answer is Sand"), so it behaves like validation.

**What validation catches better.** Validation is stricter about *specificity*. Our matching rule penalizes "their child" and "the metropolitan area". The judge reads the question with the span next to it and accepts one of the two id 13 questions and the id 44 question; it flags the other id 13 question as DIFFERENT.

**A possible structural bias.** The judge is shown the span, which may anchor it towards CONSISTENT; validation never sees the span. We did not test this (e.g. with a judge run that hides the span), so it is a hypothesis.

**Halo effect.** In the labels-first run (commit `a24fca5`), 3 of the 5 PARTIAL questions also got fluency 2, while only 4 of the other 241 did. The answerability judgment leaked into fluency. Judging fluency in a separate call, without the text or the answer, would avoid this.

**Fluency is lenient.** On the 39 questions of the gold pairs, the judge gives fluency 3 to 97.4% and we give it to 82.1% (§7).

**Implication.** A judge and a validator built on the same model are not independent, and their agreement does not show that either is correct. Their *disagreements* are the useful output: every one we inspected was a borderline or bad question.

---

## 7. Manual evaluation

> **Draft:** the labels in `part7/manual_eval.json` were drafted by an AI assistant with the LLM-judge labels in view, then revised after an independent blind review by a second instance. The authors still have to relabel blind, hiding the §5 and §6 outputs, and rerun `python part7/manual_eval.py summarize`. Until then the human–judge agreement below is optimistic.

### Procedure and scales

`part7/manual_eval.json` holds, for each of the 20 gold pairs, the text, our gold questions and every generated question.

**Per question:**
1. **Fluency** (3/2/1) and 2. **answerability** (CONSISTENT/PARTIAL/DIFFERENT/UNANSWERABLE), using the same definitions as the judge (§6), so human and LLM labels can be compared one to one.
3. **Good** (1/0): would we keep the question in a gold set, with at most a light wording edit? A question that is correct but vague, contorted, or misreads the text is not good.

**Per set:**
- **gold_covered:** how many of our gold questions' facts the set asks about. Only CONSISTENT questions count, and a question that bundles several facts covers each of them.
- **extra_valid:** good generated questions whose fact is missing from our gold set.
- **paraphrase_dups:** redundant generated questions.

We chose counts over a 1–5 "exhaustiveness" rating, because counts say *which* facts are missing and can be added up across pairs.

### Results (`part7/summary.md`)

**Question level (39 questions):**
- fluency 3/2/1: 82.1% / 17.9% / 0%
- answerability: CONSISTENT 97.4%, PARTIAL 1 question (id 91)
- good: **35/39 (89.7%)**

**Set level:**
- **Coverage:** 39 of 45 gold facts are covered, and 17 of 20 sets are exhaustive.
- **Misses:**
  - id 50 misses the blackface-cover and spokesperson facts.
  - id 65 misses the inference question.
  - id 91 covers only "leader"; its second question is garbled.
- **Duplicates:** 2 of 20 sets contain one (id 50: a vague rewording; id 78: two "who went to Berlin" questions).
- **Extra facts:** no good generated question asks about a fact we missed. Id 37's question about her Revel performances is a new fact, but too contorted to count as good.

**Per pair:**

| id | span | #gold | #gen | gold covered | extra valid | paraphrase dups | note |
|---|---|---|---|---|---|---|---|
| 1 | Coldplay | 4 | 3 | 4/4 | 0 | 0 | P0 merges gold 'released the track' + 'featured appearance' (near-paraphrases) |
| 9 | Bootylicious | 4 | 4 | 4/4 | 0 | 0 |  |
| 10 | 1835 | 1 | 1 | 1/1 | 0 | 0 |  |
| 15 | The Office of the Federal | 4 | 2 | 4/4 | 0 | 0 | the 3 'publishes X' gold questions are merged into one |
| 30 | her mother | 1 | 1 | 1/1 | 0 | 0 |  |
| 37 | Blue Ivy Carter | 2 | 3 | 2/2 | 0 | 0 | q2 is a new fact (Revel performances) but badly phrased, so not counted as extra_valid |
| 41 | Tidal | 1 | 1 | 1/1 | 0 | 0 |  |
| 42 | 300 million | 1 | 1 | 1/1 | 0 | 0 |  |
| 45 | America the Beautiful | 1 | 1 | 1/1 | 0 | 0 |  |
| 48 | People | 1 | 1 | 1/1 | 0 | 0 |  |
| 50 | L'Officiel | 3 | 2 | 1/3 | 0 | 1 | misses blackface-cover and spokesperson facts; q1 is a vague, underspecified rewording of q0 |
| 55 | her mother | 2 | 2 | 2/2 | 0 | 0 |  |
| 56 | Romantic era | 1 | 1 | 1/1 | 0 | 0 |  |
| 65 | 22 February 1810 | 2 | 1 | 1/2 | 0 | 0 | misses 'date not generally accepted' inference question |
| 70 | Ludwika | 3 | 3 | 3/3 | 0 | 0 |  |
| 73 | eolomelodicon | 4 | 4 | 4/4 | 0 | 0 |  |
| 76 | Ambroży Mieroszewski | 2 | 2 | 2/2 | 0 | 0 |  |
| 78 | Feliks Jarocki | 2 | 2 | 2/2 | 0 | 1 | q0 and q1 both ask who went to Berlin with Chopin in 1828 |
| 91 | Franz Oberhauser | 4 | 2 | 1/4 | 0 | 0 | covers only 'leader' (q0); q1 is PARTIAL so it covers nothing; misses 'addresses Bond by name', 'investigate', 'presumed dead' |
| 92 | 3.5 metres | 2 | 2 | 2/2 | 0 | 0 |  |

![manual vs judge](part7/manual_vs_llm.png)

*Figure 5. Our (draft) labels vs. the LLM judge on the same 39 questions, and gold-fact coverage per pair (red = incomplete).*

**Questions we did not mark good or fluent:**

| id | question | human fluency/judge | good | why |
|---|---|---|---|---|
| 1 | Which British rock band did Beyoncé make an uncredited featured appearance on the track 'Hymn for the Weekend' with? | 2/3 | 1 | awkward, but correct |
| 15 | What publishes the Federal Register, Code of Federal Regulations, and United States Statutes at Large, among others? | 2/3 | 1 | copies the text's list |
| 37 | Beyoncé's first performances after giving birth followed the birth of whom? | 2/3 | 0 | contorted |
| 50 | What is the name of the French fashion magazine? | 3/3 | 0 | too vague |
| 73 | What instrument did Chopin perform his own improvisation and part of a concerto by Moscheles on in May 1825? | 2/3 | 1 | stranded preposition |
| 73 | What instrument did Chopin perform his Rondo Op. 1 on at the concert of 10 June 1825? | 2/3 | 1 | stranded preposition |
| 91 | Who does Bond identify as the leader of the Spectre meeting? | 3/3 | 0 | misreads "leader of Spectre" |
| 91 | Who was Bond asked to investigate after being presumed dead years earlier? | 2/2 | 0 | garbled: Bond asks Moneypenny |
| 92 | What was the average horizontal-parallel-to-the-fault slip on the Beichuan Fault in the epicentral area? | 2/3 | 1 | awkward hyphenation |

**Agreement with the automatic methods, on the same 39 questions:**

| comparison | agreement |
|---|---|
| fluency, human vs. LLM judge | 84.6% (Cohen's κ = 0.21) |
| answerability (4 classes), human vs. LLM judge | 97.4% |
| CONSISTENT vs. not, human vs. §5 validation | 97.4% |

Of the 39 questions, 38 are CONSISTENT for everyone, so answerability agreement says little here. The one disagreement is id 91's garbled question. We label it PARTIAL; the judge's own reason calls its modifier dangling, but it still labels the question CONSISTENT. Fluency is where the methods really differ: in all 6 fluency disagreements we gave 2 and the judge gave 3, never the reverse.

### What we learn
- **Answer-correctness is the easy criterion.** Humans, the judge and validation agree that almost every question on these pairs is answered by the span.
- **The model's real weaknesses are elsewhere:**
  - naturalness, where the judge is lenient;
  - vagueness ("What is the name of the French fashion magazine?");
  - misreadings that keep the right answer ("leader of the Spectre *meeting*");
  - above all, *coverage*: facts that were never asked about.
- **Coverage needs a reference.** No per-question method, automatic or LLM, can see a missing question. Judging exhaustiveness needs a gold set, or a person reading the text.

---

## 8. Summary and conclusions

### The process
We annotated 20 pairs by hand (45 questions). We then generated questions for all 100 pairs with a ~3B-active open model, using a "list the facts, then one question per fact" prompt; it beat zero-shot, few-shot and self-refine variants. We evaluated the output five ways: statistics, ROUGE against our gold set, LLM validation (answering with and without the text), an LLM judge, and manual evaluation.

On one L40S, the compute was modest (rough wall-clock times from our terminal sessions; not logged in the repository):

| step | time |
|---|---|
| generating all four variants for 100 pairs | about 100 s |
| validation | about 40 s |
| judging | about 40 s |

Manual annotation and evaluation took far longer (_TODO: hours_).

### How the methods relate (`part8/correlations.md`, Spearman ρ over the 20 gold pairs)

| signal | distinct values | ρ vs. human coverage | ρ vs. human "good" rate |
|---|---|---|---|
| ROUGE-2 F | 18 | 0.38 | 0.25 |
| ROUGE-L F | 18 | 0.50 | 0.41 |
| ROUGE-W F | 19 | 0.50 | 0.39 |
| set-matched ROUGE-L recall | 19 | 0.51 | 0.34 |
| set-matched ROUGE-L F | 19 | 0.47 | 0.38 |
| validation, no text → span | 5 | 0.06 | −0.20 |
| judge, mean fluency | 2 | 0.61 | 0.61 |
| validation with text, judge CONSISTENT | 1 (constant) | — | — |
| human coverage vs. human good rate | 4 | — | 0.68 |

- **ROUGE relates moderately to set quality.** It is the only signal that varies across all 20 pairs. Its correlation with human coverage is ρ ≈ 0.5, but it cannot tell "missing facts" from "different wording" (§4). The three ROUGE variants mostly agree (ρ = 0.75 to 0.995), and ROUGE-L and ROUGE-W are nearly interchangeable.
- **Validation and the judge's answerability labels correlate with nothing here, because they are constant.** Both say "all fine" on the 20 gold pairs. On all 100 pairs they agree with each other (κ = 0.75), and their few disagreements are the borderline questions. They measure *correctness*, which is rarely the problem for this model.
- **No-text answerability is a separate dimension.** It is unrelated to human judgments of quality (ρ ≈ 0), and it measures whether a question needs the text at all.
- **Some correlations are unreliable.** The judge's fluency correlation (0.61) rests on 2 distinct values, i.e. a single pair. The no-text rate takes 5 values and the human columns 3–4, so those correlations rest on a handful of pairs too. Nothing here has n large enough for significance tests to mean much.

### Strengths, weaknesses and challenges
- **The prompt mattered most.** Zero-shot produced 1.8× more questions, mostly paraphrases. Asking for an explicit list of facts made the sets compact and correct.
- **Typical model errors:**
  - wrong-target questions (ids 72, 85);
  - over-specific questions that copy the context;
  - enumeration explosions (10 questions for a list of 10 items);
  - surviving paraphrase pairs;
  - missed inference questions.
- **Practical problems with a small model:**
  - Reasoning leaked as plain text even with thinking off, which broke naive answer parsing.
  - Some replies came as JSON.
  - Output was not deterministic even at temperature 0, because of batching.
  - Judgments depended on the order of reason and label.
- **Building the evaluator was a challenge in itself.** Our first answer-matching rule was too lenient. Only a review of the outputs showed it accepting wrong answers.

### Using the same LLM to evaluate its own outputs

**What it can measure.** Properties that need no knowledge beyond the text, mainly "does the text answer this question with X". When the model *performs* the task (validation) or reasons before labelling (the judge), this check is cheap and fast, and it agreed with us on almost every question. It is a good *filter*: validation flagged 5 of 246 questions, and 4 of them are clearly bad (id 44's is correct but unspecific).

**What it measures badly or not at all:**
- **Shared blind spots and self-preference (likely, not tested with another model).** A model judging its own text may be the model most likely to find it natural. Its fluency scores were far more lenient than ours: κ = 0.21, and it never rated lower than we did.
- **Anchoring (hypothesis, untested).** Showing the judge the span may push it towards CONSISTENT.
- **Sensitivity to format.** Reversing the order of reason and label flipped labels.
- **Run-to-run noise.** Results are not bit-exact across runs, even at temperature 0.
- **Set-level properties.** Exhaustiveness and paraphrase redundancy are invisible to any per-question check.

**When it is a good idea:**
- as a QA or filter step over large outputs;
- when the evaluator is a different or stronger model than the generator;
- when it is calibrated against a human-labelled sample like our 20 pairs, and the task is checkable from the input.

**When it is not:**
- as the only evaluation of the same model;
- for subtle qualities (naturalness, vagueness, usefulness);
- for anything that needs a reference set (coverage).

**Can it replace human evaluation?** For coarse correctness on a large set, mostly yes, provided it is calibrated on a human sample. For quality and completeness, no. In our study, the 4 questions we rejected on the 20 gold pairs (vague, contorted, or misreading the text) were all accepted by validation and all labelled CONSISTENT by the judge, which gave only one of them a fluency below 3.

---

## Appendix: the judge prompt (`part6/judge.py`)

```text
You are evaluating an automatically generated reading-comprehension question.

Text:
{context}

Intended answer (a span of the text): {answer_span}
Question: {question}

Judge two things.
1. fluency: is the question grammatical and fluent?
   3 = grammatical, fluent and natural; 2 = understandable but awkward or with a minor error; 1 = ungrammatical or unclear.
2. answerability: is the question answerable from the text, and if so, is the answer according to the text the intended answer?
   CONSISTENT = answerable, and the answer according to the text is the intended answer
   PARTIAL = the answer overlaps the intended answer but is clearly broader or narrower, or the question is ambiguous between it and something else
   DIFFERENT = answerable from the text, but the answer is something else
   UNANSWERABLE = the text does not answer the question

Reply ONLY with JSON, writing the reason FIRST:
{"reason": "<one or two short sentences>", "fluency": <1|2|3>, "answerability": "<CONSISTENT|PARTIAL|DIFFERENT|UNANSWERABLE>"}
```
