"""Part 6: LLM-as-a-judge on every generated question (all 100 pairs).

Scales (categorical, so they're easy to compare with human judgments):
  fluency:       3 = grammatical and fluent, 2 = understandable but awkward / minor error, 1 = ungrammatical or unclear
  answerability: CONSISTENT   = answerable from the text, answer is the intended span
                 PARTIAL      = answer overlaps the span but is clearly broader/narrower, or the question is ambiguous
                 DIFFERENT    = answerable from the text, but the answer is something else
                 UNANSWERABLE = the text does not answer it
Then cross-tabulates the judge's answerability against Part 5's with-text validation.
Writes part6/llm_judge_outputs.jsonl, part6/summary.md, part6/judge.png.
"""
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import chat, load_jsonl, parse_json, pmap, write_jsonl  # noqa: E402

HERE = Path(__file__).parent
PROMPT = """You are evaluating an automatically generated reading-comprehension question.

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
{{"reason": "<one or two short sentences>", "fluency": <1|2|3>, "answerability": "<CONSISTENT|PARTIAL|DIFFERENT|UNANSWERABLE>"}}"""
CATS = ["CONSISTENT", "PARTIAL", "DIFFERENT", "UNANSWERABLE"]

gen = load_jsonl(ROOT / "part2/generations.jsonl")
gold_ids = {g["id"] for g in load_jsonl(ROOT / "part1/annotations.jsonl")}
items = [(r, i, q) for r in gen for i, q in enumerate(r["questions"])]


def kappa(a, b):
    """Cohen's kappa for two equal-length label lists (nan if chance agreement is 1)."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def judge(item):
    r, i, q = item
    raw = chat(PROMPT.format(context=r["context"], answer_span=r["answer_span"], question=q), max_tokens=200)
    try:
        j = parse_json(raw)
        flu, ans, why = int(j["fluency"]), str(j["answerability"]).upper(), j.get("reason", "")
        assert flu in (1, 2, 3) and ans in CATS
    except Exception:
        flu, ans, why = None, None, "PARSE_ERROR"
    return dict(pair_id=r["id"], q_index=i, in_gold_subset=r["id"] in gold_ids, answer_span=r["answer_span"], question=q,
                fluency=flu, answerability=ans, reason=why, raw=raw)


if __name__ == "__main__":
    if "--resummarize" in sys.argv:  # recompute tables/plots from the saved judge outputs (no LLM calls)
        out = load_jsonl(HERE / "llm_judge_outputs.jsonl")
    else:
        out = pmap(judge, items)
        write_jsonl(HERE / "llm_judge_outputs.jsonl", out)
    val = {(v["pair_id"], v["q_index"]): v["with_text"]["vs_span"]["match"]
           for v in load_jsonl(ROOT / "part5/validation_outputs.jsonl")}
    subsets = {"all 100 pairs": out, "20 gold pairs": [o for o in out if o["in_gold_subset"]]}

    md = []
    for name, rows in subsets.items():
        n = len(rows)
        fl, an = Counter(o["fluency"] for o in rows), Counter(o["answerability"] for o in rows)
        md += [f"## {name} ({n} questions, {sum(o['fluency'] is None for o in rows)} parse errors)\n",
               "| fluency | count | % |", "|---|---|---|"]
        md += [f"| {k} | {fl[k]} | {fl[k] / n:.1%} |" for k in (3, 2, 1)]
        md += ["", "| answerability | count | % |", "|---|---|---|"]
        md += [f"| {k} | {an[k]} | {an[k] / n:.1%} |" for k in CATS]
        # agreement with Part 5 (validation: does the with-text answer match the span?)
        md += ["", "Judge answerability vs. Part 5 validation (with text):", "",
               "| judge \\ validation | span recovered | not recovered |", "|---|---|---|"]
        for k in CATS:
            md.append(f"| {k} | {sum(o['answerability'] == k and val[(o['pair_id'], o['q_index'])] for o in rows)} "
                      f"| {sum(o['answerability'] == k and not val[(o['pair_id'], o['q_index'])] for o in rows)} |")
        jb = [o["answerability"] == "CONSISTENT" for o in rows]
        vb = [val[(o["pair_id"], o["q_index"])] for o in rows]
        agree = sum(a == b for a, b in zip(jb, vb)) / n
        base = sum(vb) / n  # agreement of a judge that always says CONSISTENT
        md += ["", f"Binary agreement (CONSISTENT ⇔ span recovered): **{agree:.1%}**; "
                   f"always-CONSISTENT baseline: {base:.1%}; Cohen's κ = {kappa(jb, vb):.2f}",
               f"Judge flags, validation passes: {sum(not a and b for a, b in zip(jb, vb))}; "
               f"validation flags, judge passes: {sum(a and not b for a, b in zip(jb, vb))}", ""]
    (HERE / "summary.md").write_text("\n".join(md))
    print("\n".join(md))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key, cats in ((axes[0], "fluency", [3, 2, 1]), (axes[1], "answerability", CATS)):
        for j, (name, rows) in enumerate(subsets.items()):
            c = Counter(o[key] for o in rows)
            ax.bar([i + (j - 0.5) * 0.4 for i in range(len(cats))], [c[k] / len(rows) for k in cats], 0.4, label=name)
        ax.set_xticks(range(len(cats)), [str(k) for k in cats], fontsize=8)
        ax.set(title=f"LLM judge: {key}", ylabel="fraction of questions", ylim=(0, 1))
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(HERE / "judge.png", dpi=150)
