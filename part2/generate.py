"""Part 2: question generation with Qwen4-35B-A3B-FP8 (thinking off, T=0).

Runs every prompt variant on all 100 pairs -> part2/variants/<name>.jsonl, then copies the chosen
one to part2/generations.jsonl. The SQuAD `questions` field is never shown to the model.

Usage: python part2/generate.py [variant ...]      (default: all)
       python part2/generate.py --final <variant>
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from llm import chat, load_data, parse_json, pmap, write_jsonl  # noqa: E402

HERE = Path(__file__).parent
(HERE / "variants").mkdir(exist_ok=True)

TASK = """Given a text and an answer span from it, write ALL the questions whose answer, according to the text, is exactly that span."""

RULES = """Rules:
- Comprehensive: ask one question for every semantically different fact in the text that leads to the span.
- Distinct: do NOT include paraphrases. Two questions that ask about the same fact in different words count as one; keep only the best.
- Correct: according to the text, the answer to each question must be the span itself (not a different entity, not a longer/shorter phrase).
- Each question must be grammatical, fluent and natural, and understandable to someone who has read the text.
- Do not use information that is not in the text."""

# Two worked examples written by us (the spec's own example + one invented text), never from data.jsonl.
SHOTS = """Example 1
Text: The focus on this assignment is Question Generation, an NLP task that is concerned with generating questions.
Span: Question Generation
Questions:
- What is the focus of this assignment?
- What is the name of the NLP task concerned with generating questions?

Example 2
Text: The Eiffel Tower was designed by the company of Gustave Eiffel and completed in 1889. It was built as the entrance arch for the 1889 World's Fair, and at the time it was the tallest man-made structure in the world.
Span: 1889
Questions:
- When was the Eiffel Tower completed?
- In what year was the World's Fair for which the Eiffel Tower served as the entrance arch held?"""

INPUT = "Text: {context}\nSpan: {answer_span}"

PROMPTS = {
    # 1. bare zero-shot
    "zeroshot": TASK + "\n\n" + INPUT + "\n\nWrite one question per line, nothing else.",
    # 2. detailed instructions + 2 hand-written few-shot examples
    "fewshot": TASK + "\n\n" + RULES + "\n\n" + SHOTS + "\n\nNow your turn.\n" + INPUT
    + "\nQuestions (one per line, starting with '- ', nothing else):",
    # 3. instructions + examples + explicit plan: first list every fact that links the span to the text,
    #    then one question per fact, then self-check (answer + paraphrase removal), all in a JSON reply.
    "facts": TASK + "\n\n" + RULES + "\n\n" + SHOTS + """

Work in three steps and reply ONLY with a JSON object:
1. "facts": list every distinct statement in the text in which the span plays a role (quote or closely paraphrase it).
2. "candidates": for each fact, one question whose answer is the span.
3. "questions": the final list: drop any candidate whose answer according to the text is not exactly the span,
   and merge candidates that are paraphrases of each other (keep one).

Now your turn.
""" + INPUT + "\nJSON:",
}


# 4. self-refine: a second call reviews the few-shot output (needs variants/fewshot.jsonl first).
REFINE = TASK + "\n\n" + RULES + """

Below is a draft list of questions for this text and span. Review it:
- remove a question if, according to the text, its answer is not exactly the span;
- merge questions that are paraphrases of each other (keep the most natural one);
- fix grammar or awkward wording;
- add questions for any fact involving the span that the draft missed.

""" + INPUT + """
Draft questions:
{draft}

Reply with the final list only, one question per line, starting with '- '."""


def parse(name, reply):
    if name == "facts":
        try:
            return [q.strip() for q in parse_json(reply)["questions"] if q.strip()]
        except Exception as e:
            print(f"warning: unparseable JSON reply ({e}); pair gets no questions", file=sys.stderr)
            return []
    out = []
    for l in reply.splitlines():
        l = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip().strip("*_\"'").strip()  # list markers, bold, quotes
        if l.endswith("?"):
            out.append(l)
    return out


def run(name):
    data = load_data()
    if name == "refine":
        import json
        drafts = {r["id"]: r["questions"] for r in map(json.loads, open(HERE / "variants/fewshot.jsonl"))}
        replies = pmap(lambda d: chat(REFINE.format(draft="\n".join(f"- {q}" for q in drafts[d["id"]]), **d),
                                      max_tokens=1500), data)
    else:
        replies = pmap(lambda d: chat(PROMPTS[name].format(**d), max_tokens=1500), data)
    rows = [dict(id=d["id"], title=d["title"], answer_span=d["answer_span"], context=d["context"],
                 questions=parse(name, r), raw=r) for d, r in zip(data, replies)]
    write_jsonl(HERE / "variants" / f"{name}.jsonl", rows)
    print(f"{name}: {sum(len(r['questions']) for r in rows)} questions, {sum(not r['questions'] for r in rows)} empty")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--final"]:
        import json
        rows = [json.loads(l) for l in open(HERE / "variants" / f"{sys.argv[2]}.jsonl")]
        write_jsonl(HERE / "generations.jsonl", [{k: v for k, v in r.items() if k != "raw"} | {"method": sys.argv[2]} for r in rows])
        print("wrote generations.jsonl from", sys.argv[2])
    else:
        for n in sys.argv[1:] or [*PROMPTS, "refine"]:
            run(n)
