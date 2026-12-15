"""Part 5: LLM validation of the generated questions (all 100 pairs).

For every generated question:
  1. with_text: the model answers from the text (llm.QA_WITH_TEXT).
  2. no_text:   the model answers from its own knowledge (llm.QA_NO_TEXT).
Each answer is compared with the original span, and the no-text answer also with the with-text answer,
using llm.answer_matches: token-level string match, else a YES/NO LLM check that sees the text.
As a baseline, the same procedure is run on OUR gold questions (part1) for the 20 annotated pairs.

Outputs:
  part5/validation_outputs.jsonl        one line per generated question (schema in part5/NOTES.md)
  part5/validation_gold_questions.jsonl same, for our part1 gold questions
  part5/summary.md, part5/validation.png
"""
import sys
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import MODEL, QA_NO_TEXT, QA_WITH_TEXT, answer_matches, load_jsonl, pmap, qa, write_jsonl  # noqa: E402

HERE = Path(__file__).parent
gen = load_jsonl(ROOT / "part2/generations.jsonl")
gold = load_jsonl(ROOT / "part1/annotations.jsonl")
gold_ids = {g["id"] for g in gold}


def validate(item):
    r, i, q = item
    t = qa(QA_WITH_TEXT, context=r["context"], question=q)
    n = qa(QA_NO_TEXT, question=q)
    t["vs_span"] = answer_matches(q, t["answer"], r["answer_span"], r["context"], t["abstained"])
    n["vs_span"] = answer_matches(q, n["answer"], r["answer_span"], r["context"], n["abstained"])
    n["vs_with_text_answer"] = answer_matches(q, n["answer"], t["answer"], r["context"], n["abstained"] or t["abstained"])
    return dict(pair_id=r["id"], q_index=i, in_gold_subset=r["id"] in gold_ids, model=MODEL,
                answer_span=r["answer_span"], question=q, with_text=t, no_text=n)


def summ(rows):
    pairs = {}
    for o in rows:
        pairs.setdefault(o["pair_id"], []).append(o)
    matched = [o for o in rows if o["with_text"]["vs_span"]["match"]]
    return {
        "questions": len(rows),
        "with text → span": mean(o["with_text"]["vs_span"]["match"] for o in rows),
        "  decided by string match (share of those matches)": mean(o["with_text"]["vs_span"]["how"] == "string" for o in matched),
        "with text → abstained (UNANSWERABLE)": mean(o["with_text"]["abstained"] for o in rows),
        "no text → span": mean(o["no_text"]["vs_span"]["match"] for o in rows),
        "no text → same as with-text answer": mean(o["no_text"]["vs_with_text_answer"]["match"] for o in rows),
        "no text → abstained (UNKNOWN etc.)": mean(o["no_text"]["abstained"] for o in rows),
        "no text → wrong guess": mean(not o["no_text"]["abstained"] and not o["no_text"]["vs_span"]["match"] for o in rows),
        "replies cut at 200 tokens (with / no text)": f'{sum(o["with_text"]["truncated"] for o in rows)} / '
                                                      f'{sum(o["no_text"]["truncated"] for o in rows)}',
        "pairs with ALL questions valid (with text)": mean(all(o["with_text"]["vs_span"]["match"] for o in p) for p in pairs.values()),
    }


if __name__ == "__main__":
    out = pmap(validate, [(r, i, q) for r in gen for i, q in enumerate(r["questions"])])
    write_jsonl(HERE / "validation_outputs.jsonl", out)
    base = pmap(validate, [(g, i, q) for g in gold for i, q in enumerate(g["questions"])])
    write_jsonl(HERE / "validation_gold_questions.jsonl", base)

    cols = {"generated, all 100 pairs": summ(out), "generated, 20 gold pairs": summ([o for o in out if o["in_gold_subset"]]),
            "OUR gold questions, 20 pairs": summ(base)}
    cell = lambda k, v: str(v) if k == "questions" or isinstance(v, str) else f"{v:.1%}"  # noqa: E731
    keys = list(next(iter(cols.values())))
    md = ["| measure | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    md += [f"| {k} | " + " | ".join(cell(k, c[k]) for c in cols.values()) + " |" for k in keys]
    (HERE / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    show = ["with text → span", "no text → span", "no text → abstained (UNKNOWN etc.)", "no text → wrong guess"]
    fig, ax = plt.subplots(figsize=(9, 4))
    w = 0.8 / len(cols)
    for j, (name, c) in enumerate(cols.items()):
        bars = ax.bar([i + (j - 1) * w for i in range(len(show))], [c[k] for k in show], w, label=f"{name} (n={c['questions']})")
        ax.bar_label(bars, [f"{c[k]:.0%}" for k in show], fontsize=7)
    ax.set_xticks(range(len(show)), show, fontsize=8)
    ax.set(ylabel="fraction of questions", ylim=(0, 1.1), title="LLM validation: answering the questions with / without the text")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(HERE / "validation.png", dpi=150)
