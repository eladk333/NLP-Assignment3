"""Part 7: manual evaluation of the generated questions for the 20 gold pairs.

  python part7/manual_eval.py init       -> part7/manual_eval.json  (worksheet; fill in by hand)
  python part7/manual_eval.py summarize  -> part7/summary.md, part7/manual_vs_llm.png

Scales (same as the LLM judge for 1-2, so they can be compared directly):
  fluency 3/2/1; answerability CONSISTENT/PARTIAL/DIFFERENT/UNANSWERABLE;
  good: 1 = a question we would keep in the gold set as is, 0 = not;
  set level: coverage = how many gold facts the generated set covers (gold_covered / n_gold),
  extra_valid = good generated questions missing from our gold set, paraphrase_dups = redundant generated questions.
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
    val = {(o["pair_id"], o["q_index"]): o for o in load_jsonl(ROOT / "part5/validation_outputs.jsonl")}
    key = lambda q: (q["pair_id"], q["q_index"])
    agree_flu = mean(judge[key(q)]["fluency"] == q["fluency"] for q in qs)
    agree_ans = mean(judge[key(q)]["answerability"] == q["answerability"] for q in qs)
    agree_bin_j = mean((judge[key(q)]["answerability"] == "CONSISTENT") == (q["answerability"] == "CONSISTENT") for q in qs)
    agree_bin_v = mean(val[key(q)]["with_text"]["matches_span"] == (q["answerability"] == "CONSISTENT") for q in qs)
    md += ["## Agreement of human judgments with the automatic ones (same questions)\n",
           "| comparison | agreement |", "|---|---|",
           f"| fluency, human vs LLM judge (exact 3/2/1) | {agree_flu:.1%} |",
           f"| answerability, human vs LLM judge (4 classes) | {agree_ans:.1%} |",
           f"| CONSISTENT vs not, human vs LLM judge | {agree_bin_j:.1%} |",
           f"| CONSISTENT vs not, human vs Part 5 validation | {agree_bin_v:.1%} |", "",
           "Confusion (rows: human, cols: LLM judge):", "", "| human \\ judge | " + " | ".join(CATS) + " |",
           "|---" * (len(CATS) + 1) + "|"]
    for h in CATS:
        md.append(f"| {h} | " + " | ".join(str(sum(q['answerability'] == h and judge[key(q)]['answerability'] == j for q in qs))
                                         for j in CATS) + " |")
    (HERE / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    fig, ax = plt.subplots(figsize=(7, 4))
    hc, jc = an, Counter(judge[key(q)]["answerability"] for q in qs)
    ax.bar([i - 0.2 for i in range(4)], [hc[k] / n for k in CATS], 0.4, label="human (draft)")
    ax.bar([i + 0.2 for i in range(4)], [jc[k] / n for k in CATS], 0.4, label="LLM judge")
    ax.set_xticks(range(4), CATS, fontsize=8)
    ax.set(ylabel="fraction of questions", ylim=(0, 1), title="Answerability on the 20 gold pairs: human vs LLM judge")
    ax.legend()
    fig.tight_layout()
    fig.savefig(HERE / "manual_vs_llm.png", dpi=150)


if __name__ == "__main__":
    {"init": init, "summarize": summarize}[sys.argv[1]]()
