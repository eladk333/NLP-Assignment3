# Part 1 — Manual annotation notes

Draft annotations made by Claude so the team can move on; **to be reviewed by us before submission.**

## Selection
- 20 pairs chosen at random (`random.seed(42)` over shuffled indices), keeping only one pair per context so the 20 texts are all different.
- Selected ids (0-based line numbers in `assignment/data.jsonl`):
  1, 9, 10, 15, 30, 37, 41, 42, 45, 48, 50, 55, 56, 65, 70, 73, 76, 78, 91, 92
- Annotation was done from text + span only; the SQuAD questions were stripped from the worksheet.

## Format
`annotations.jsonl`: one JSON object per line with `id`, `title`, `answer_span`, `context`, `questions` (list of strings).
The same format will be used for `generations.jsonl`.

## Guidelines followed
1. One question per *distinct fact* in the text that leads to the span; paraphrases kept only once.
2. The answer according to the text must be exactly the span (e.g. avoid "Who sang She Bangs?" type traps where another entity also fits).
3. Questions should be fluent and understandable to someone who read the text.

## Judgment calls (worth discussing in the report)
- **Paraphrase vs. different question:** e.g. id 91 — "Who is the leader of Spectre?" vs. "Whom does Bond identify at the Spectre meeting?" treated as the same fact (kept one). id 15 — publishing the Federal Register / CFR / Statutes at Large treated as *different* questions (different objects), though one could argue they are one fact.
- **Many pairs admit only one question** (ids 10, 30, 41, 42, 45, 48, 56): the span appears once in a single fact. Rewording yields only paraphrases.
- **Inference questions:** id 65 "Which birth date of Chopin is not generally accepted as correct?" requires combining two sentences; kept since the text supports it. id 56 "leading musician of his era" → Romantic era was rejected as too indirect.
- **Span form:** in id 55 the span is "her mother" and the text also names her ("Tina"); questions were phrased so the natural answer is "her mother".
- **Vague questions:** id 91 "Who was presumed dead years earlier?" is answerable from the text but would be ambiguous out of context — borderline.
- Average: 45 questions / 20 pairs = 2.25 questions per pair (range 1–4).

## Selection code
```python
import json, random
data = [json.loads(l) for l in open("assignment/data.jsonl")]
idx = list(range(len(data))); random.seed(42); random.shuffle(idx)
seen, chosen = set(), []
for i in idx:
    if data[i]["context"] not in seen:
        seen.add(data[i]["context"]); chosen.append(i)
    if len(chosen) == 20: break
print(sorted(chosen))
```

The report's section 1 ([`../REPORT.md`](../REPORT.md)) is the up-to-date write-up.
