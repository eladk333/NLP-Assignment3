"""Part 5: LLM validation of the generated questions (all 100 pairs).

For every generated question:
  1. with_text: the model answers from the text (QA_WITH_TEXT prompt, llm.py).
  2. no_text:   the model answers from its own knowledge (QA_NO_TEXT prompt).
Each answer is compared with the original span, and the no-text answer also with the with-text answer,
using llm.answer_matches: normalized string match (equal/containment), else an LLM yes/no equivalence call.
Writes part5/validation_outputs.jsonl (one line per question), part5/summary.md, part5/validation.png.
"""
import sys
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import QA_NO_TEXT, QA_WITH_TEXT, answer_matches, load_jsonl, pmap, qa, write_jsonl  # noqa: E402

HERE = Path(__file__).parent
gen = load_jsonl(ROOT / "part2/generations.jsonl")
gold_ids = {g["id"] for g in load_jsonl(ROOT / "part1/annotations.jsonl")}
items = [(r, i, q) for r in gen for i, q in enumerate(r["questions"])]


def validate(item):
    r, i, q = item
    a_txt = qa(QA_WITH_TEXT, context=r["context"], question=q)
    a_no = qa(QA_NO_TEXT, question=q)
    m_txt, how_txt = answer_matches(q, a_txt, r["answer_span"])
    m_no, how_no = answer_matches(q, a_no, r["answer_span"])
    m_same, how_same = answer_matches(q, a_no, a_txt)
    return dict(pair_id=r["id"], q_index=i, in_gold_subset=r["id"] in gold_ids, answer_span=r["answer_span"], question=q,
                with_text=dict(answer=a_txt, matches_span=m_txt, match_type=how_txt),
                no_text=dict(answer=a_no, matches_span=m_no, match_type=how_no,
                             matches_with_text_answer=m_same, match_type_vs_with_text=how_same))


if __name__ == "__main__":
    out = pmap(validate, items)
    write_jsonl(HERE / "validation_outputs.jsonl", out)
    by_pair = {}
    for o in out:
        by_pair.setdefault(o["pair_id"], []).append(o)

    def summ(rows):
        pairs = {}
        for o in rows:
            pairs.setdefault(o["pair_id"], []).append(o)
        return {
            "questions": len(rows),
            "with text → span": mean(o["with_text"]["matches_span"] for o in rows),
            "  of which via string match": mean(o["with_text"]["match_type"] == "string" for o in rows),
            "with text → UNANSWERABLE": mean(o["with_text"]["answer"].upper().startswith("UNANSWERABLE") for o in rows),
            "no text → span": mean(o["no_text"]["matches_span"] for o in rows),
            "no text → same as with-text answer": mean(o["no_text"]["matches_with_text_answer"] for o in rows),
            "no text → UNKNOWN": mean(o["no_text"]["answer"].upper().startswith("UNKNOWN") for o in rows),
            "pairs with ALL questions valid (with text)": mean(all(o["with_text"]["matches_span"] for o in p) for p in pairs.values()),
            "pairs with ≥1 valid question (with text)": mean(any(o["with_text"]["matches_span"] for o in p) for p in pairs.values()),
        }

    s_all, s_20 = summ(out), summ([o for o in out if o["in_gold_subset"]])
    fmt = lambda v: f"{v:.1%}"
    md = ["| measure | all 100 pairs | 20 gold pairs |", "|---|---|---|"]
    md += [f"| {k} | {s_all[k] if k == 'questions' else fmt(s_all[k])} | {s_20[k] if k == 'questions' else fmt(s_20[k])} |" for k in s_all]
    (HERE / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    keys = ["with text → span", "no text → span", "no text → same as with-text answer"]
    fig, ax = plt.subplots(figsize=(7, 4))
    x = range(len(keys))
    ax.bar([i - 0.2 for i in x], [s_all[k] for k in keys], 0.4, label="all 100 pairs")
    ax.bar([i + 0.2 for i in x], [s_20[k] for k in keys], 0.4, label="20 gold pairs")
    ax.set_xticks(list(x), keys, fontsize=8)
    ax.set(ylabel="fraction of questions", ylim=(0, 1), title="LLM validation of generated questions")
    ax.legend()
    fig.tight_layout()
    fig.savefig(HERE / "validation.png", dpi=150)
