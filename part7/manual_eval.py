"""Part 7: manual evaluation of the generated questions for the 20 gold pairs.

  python part7/manual_eval.py init       -> part7/manual_eval.json  (worksheet; fill in by hand)
  python part7/manual_eval.py summarize  -> part7/summary.md, part7/manual_vs_llm.png

Scales (same as the LLM judge for 1-2, so they can be compared directly):
  fluency 3/2/1; answerability CONSISTENT/PARTIAL/DIFFERENT/UNANSWERABLE;
  good: 1 = we would keep it in a gold set (at most a light wording edit), 0 = not (wrong/garbled meaning, too vague,
        or contorted enough to need rewriting);
  set level: gold_covered = how many of our gold questions' facts the generated set asks about. Coverage rule: only
  CONSISTENT generated questions count, and a question that bundles several facts covers each of them.
  extra_valid = good generated questions whose fact is missing from our gold set; paraphrase_dups = redundant questions.
"""
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import load_jsonl  # noqa: E402

HERE = Path(__file__).parent
SHEET = HERE / "manual_eval.json"
CATS = ["CONSISTENT", "PARTIAL", "DIFFERENT", "UNANSWERABLE"]


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def init():
    gen = {r["id"]: r for r in load_jsonl(ROOT / "part2/generations.jsonl")}
    sheet = [dict(id=g["id"], answer_span=g["answer_span"], context=g["context"], gold=g["questions"],
                  generated=[dict(question=q, fluency=None, answerability=None, good=None, note="")
                             for q in gen[g["id"]]["questions"]],
                  set_eval=dict(gold_covered=None, n_gold=len(g["questions"]), extra_valid=None,
                                paraphrase_dups=None, note=""))
             for g in load_jsonl(ROOT / "part1/annotations.jsonl")]
    if SHEET.exists():
        sys.exit(f"{SHEET} exists, not overwriting")
    SHEET.write_text(json.dumps(sheet, indent=1, ensure_ascii=False))
    print("wrote", SHEET)


def summarize():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sheet = json.loads(SHEET.read_text())
    qs = [q | {"pair_id": p["id"], "q_index": i} for p in sheet for i, q in enumerate(p["generated"])]
    missing = [q for q in qs if None in (q["fluency"], q["answerability"], q["good"])]
    assert not missing, f"{len(missing)} questions not annotated yet"
    n = len(qs)
    fl, an = Counter(q["fluency"] for q in qs), Counter(q["answerability"] for q in qs)
    md = [f"## Question level ({n} generated questions, 20 pairs)\n", "| fluency | count | % |", "|---|---|---|"]
    md += [f"| {k} | {fl[k]} | {fl[k] / n:.1%} |" for k in (3, 2, 1)]
    md += ["", "| answerability | count | % |", "|---|---|---|"] + [f"| {k} | {an[k]} | {an[k] / n:.1%} |" for k in CATS]
    md += ["", f"Good questions: **{sum(q['good'] for q in qs)}/{n} ({mean(q['good'] for q in qs):.1%})**", ""]

    md += ["## Set level\n", "| id | span | #gold | #gen | gold covered | extra valid | paraphrase dups | note |",
           "|---|---|---|---|---|---|---|---|"]
    for p in sheet:
        s = p["set_eval"]
        md.append(f"| {p['id']} | {p['answer_span'][:25]} | {s['n_gold']} | {len(p['generated'])} | {s['gold_covered']}/{s['n_gold']} "
                  f"| {s['extra_valid']} | {s['paraphrase_dups']} | {s['note']} |")
    se = [p["set_eval"] for p in sheet]
    md += ["", f"Gold-fact coverage (micro): **{sum(s['gold_covered'] for s in se)}/{sum(s['n_gold'] for s in se)}**; "
               f"fully exhaustive sets: **{sum(s['gold_covered'] == s['n_gold'] for s in se)}/20**; "
               f"sets with paraphrase duplicates: **{sum(s['paraphrase_dups'] > 0 for s in se)}/20**; "
               f"extra valid questions not in gold: **{sum(s['extra_valid'] for s in se)}**", ""]

    # agreement with LLM judge (Part 6) and validation (Part 5)
    judge = {(o["pair_id"], o["q_index"]): o for o in load_jsonl(ROOT / "part6/llm_judge_outputs.jsonl")}
    val = {(o["pair_id"], o["q_index"]): o["with_text"]["vs_span"]["match"] for o in load_jsonl(ROOT / "part5/validation_outputs.jsonl")}
    key = lambda q: (q["pair_id"], q["q_index"])
    agree_flu = mean(judge[key(q)]["fluency"] == q["fluency"] for q in qs)
    agree_ans = mean(judge[key(q)]["answerability"] == q["answerability"] for q in qs)
    agree_bin_j = mean((judge[key(q)]["answerability"] == "CONSISTENT") == (q["answerability"] == "CONSISTENT") for q in qs)
    agree_bin_v = mean(val[key(q)] == (q["answerability"] == "CONSISTENT") for q in qs)
    hf, jf = [q["fluency"] for q in qs], [judge[key(q)]["fluency"] for q in qs]
    md += ["## Agreement of human judgments with the automatic ones (same questions)\n",
           "| comparison | agreement |", "|---|---|",
           f"| fluency, human vs LLM judge (exact 3/2/1) | {agree_flu:.1%} (Cohen's κ = {kappa(hf, jf):.2f}) |",
           f"| answerability, human vs LLM judge (4 classes) | {agree_ans:.1%} |",
           f"| CONSISTENT vs not, human vs LLM judge | {agree_bin_j:.1%} |",
           f"| CONSISTENT vs not, human vs Part 5 validation | {agree_bin_v:.1%} |", "",
           "Confusion (rows: human, cols: LLM judge):", "", "| human \\ judge | " + " | ".join(CATS) + " |",
           "|---" * (len(CATS) + 1) + "|"]
    for h in CATS:
        md.append(f"| {h} | " + " | ".join(str(sum(q['answerability'] == h and judge[key(q)]['answerability'] == j for q in qs))
                                         for j in CATS) + " |")
    md += ["", "Fluency confusion (rows: human, cols: LLM judge):", "", "| human \\ judge | 3 | 2 | 1 |", "|---|---|---|---|"]
    for h in (3, 2, 1):
        md.append(f"| {h} | " + " | ".join(str(sum(a == h and b == j for a, b in zip(hf, jf))) for j in (3, 2, 1)) + " |")
    md += ["", f"Note: only {sum(q['answerability'] != 'CONSISTENT' for q in qs)} of {n} questions are not CONSISTENT, so the "
               "answerability agreement figures mostly reflect the majority class.", "",
           "## Questions we did not mark good, or marked fluency < 3\n", "| id | q | question | fluency (human/judge) | answerability (human/judge) | good | note |",
           "|---|---|---|---|---|---|---|"]
    for q in qs:
        if not q["good"] or q["fluency"] < 3:
            j = judge[key(q)]
            md.append(f"| {q['pair_id']} | {q['q_index']} | {q['question']} | {q['fluency']}/{j['fluency']} | "
                      f"{q['answerability']}/{j['answerability']} | {q['good']} | {q['note']} |")
    (HERE / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for ax, cats, h, j, title in ((axes[0], [3, 2, 1], hf, jf, "fluency"),
                                  (axes[1], CATS, [q["answerability"] for q in qs], [judge[key(q)]["answerability"] for q in qs], "answerability")):
        for k, (lab, v) in enumerate((("human (draft)", h), ("LLM judge", j))):
            bars = ax.bar([i + (k - 0.5) * 0.4 for i in range(len(cats))], [v.count(c) for c in cats], 0.4, label=lab)
            ax.bar_label(bars, fontsize=7)
        ax.set_xticks(range(len(cats)), [str(c) for c in cats], fontsize=7)
        ax.set(title=f"{title} ({n} questions, 20 pairs)", ylabel="questions")
    axes[0].legend(fontsize=8)
    ids = [str(p["id"]) for p in sheet]
    cov = [p["set_eval"]["gold_covered"] / p["set_eval"]["n_gold"] for p in sheet]
    axes[2].bar(ids, cov, color=["tab:red" if c < 1 else "tab:green" for c in cov])
    for i, p in enumerate(sheet):
        if p["set_eval"]["paraphrase_dups"]:
            axes[2].annotate("dup", (i, cov[i]), ha="center", va="bottom", fontsize=7)
    axes[2].set(title="gold-fact coverage per pair", ylabel="gold_covered / n_gold", ylim=(0, 1.15))
    axes[2].tick_params(axis="x", labelsize=7, rotation=90)
    fig.tight_layout()
    fig.savefig(HERE / "manual_vs_llm.png", dpi=150)


if __name__ == "__main__":
    {"init": init, "summarize": summarize}[sys.argv[1]]()
