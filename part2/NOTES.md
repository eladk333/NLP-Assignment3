# Part 2: Automatic generation

**Output:** `generations.jsonl`, in the same schema as `part1/annotations.jsonl`, plus a `method` field.
Every variant's raw output is in `variants/*.jsonl` (the `raw` field holds the model's full reply).

## Setup
- **Model:** `Qwen/Qwen4-35B-A3B-FP8`, a MoE model with ~3B active parameters, so it is under the 40B limit.
- **Serving:** vLLM 0.35.0rc1 on one L40S. The `chat_template_kwargs` set `enable_thinking=False, reasoning_effort="off"`, so there is no reasoning. Temperature is 0. A grep of all raw replies for a plain-text "Thinking Process" preamble (see Part 5) finds none in Part 2.
- **Client:** `llm.py`. The generation prompt is built only from `context` and `answer_span`; the SQuAD `questions` are never shown to the model.

## Variants tried (`generate.py`)
| variant | idea |
|---|---|
| `zeroshot` | One-line task description, "one question per line". |
| `fewshot` | Explicit rules (comprehensive / distinct / answer must be exactly the span / fluent / text-only) plus 2 hand-written examples. One is the spec's own example; the other is an invented Eiffel Tower text, so nothing comes from `data.jsonl`. |
| `facts` | The same rules and examples, plus a 3-step plan in a JSON reply: (1) list every fact in the text involving the span, (2) one candidate question per fact, (3) final list after dropping wrong-answer candidates and merging paraphrases. |
| `refine` | Self-refine: a second call reviews the `fewshot` list. It removes wrong or paraphrased questions, fixes wording and adds missing facts. |

## Comparison (`compare.py` → `compare.md`)
| variant | q/pair (100) | R-2 F | R-L F | R-W F | set-matched R-L F | QA-with-text returns span |
|---|---|---|---|---|---|---|
| **facts** | 2.46 | **0.600** | **0.665** | **0.568** | **0.692** | **99.2%** |
| fewshot | 3.14 | 0.552 | 0.600 | 0.492 | 0.669 | 98.1% |
| refine | 2.57 | 0.588 | 0.633 | 0.531 | 0.675 | 98.4% |
| zeroshot | 4.37 | 0.427 | 0.479 | 0.385 | 0.645 | 95.9% |

- The ROUGE columns are computed against our 20 gold sets.
- The QA column is computed on all 100 pairs: the share of generated questions that the model, given the text, answers with the span.

The ROUGE columns use the same 20 pairs that Part 4 later reports on, so the chosen variant's Part 4 scores are slightly optimistic (selection on the evaluation set). The QA column uses all 100 pairs and does not depend on our gold set.

## Final method: `facts`, and why
- **Best on every measure.** It has the highest ROUGE against our gold set and the highest self-consistency. Its size (2.46 q/pair) is also the closest to our own annotation (2.25 q/pair).
- **Zero-shot over-generates.** At 4.37 q/pair, many of its questions are paraphrases of each other, e.g. 4 Coldplay questions where 2 ask the same fact. It also produces more questions whose answer isn't the span.
- **Few-shot rules help, but the model still pads.** It writes one question per surface phrasing rather than per fact.
- **Listing facts first works best.** This is a light, explicit plan, not hidden reasoning. It gives the model a unit to count ("one question per fact"), and it reduces paraphrase padding.
- **Self-refine** removed duplicates, but it sometimes *broke* a fluent question while "fixing" it. For example, id 1 became "Which British rock band did Beyoncé make an uncredited featured appearance on the track …?", with the "with" dropped. It also costs 2 calls per pair.

## Known weaknesses of the final output
- **Enumeration explosion.** Two pairs got 10 questions each: id 8 (Northwestern, a list of 10 research centres) and id 13 (New York, 10 descriptive clauses). For id 8, one question per centre is defensible but repetitive. The first question in id 8 copies the whole list, ~50 words.
- **A few wrong-target questions**, e.g. id 72: "What was the nationality or regional origin of Józef Elsner…?", whose span is "Józef Elsner". Parts 5–6 catch these.
