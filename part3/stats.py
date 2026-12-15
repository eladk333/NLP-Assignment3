"""Part 3: basic statistics of generated vs. gold question sets.

Length metric: words per question (whitespace tokens). Also reported for the original SQuAD questions,
as an extra reference point (they were not used anywhere else).
Writes part3/stats.md, part3/num_questions.png, part3/question_length.png.
"""
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import load_data, load_jsonl  # noqa: E402

HERE = Path(__file__).parent
gen = load_jsonl(ROOT / "part2/generations.jsonl")
gold = load_jsonl(ROOT / "part1/annotations.jsonl")
gold_ids = {g["id"] for g in gold}
sets = {
    "LLM, all 100": [r["questions"] for r in gen],
    "LLM, 20 gold pairs": [r["questions"] for r in gen if r["id"] in gold_ids],
    "Gold (ours), 20": [g["questions"] for g in gold],
    "SQuAD original, 100": [d["questions"] for d in load_data()],
}

rows = ["| set | pairs | questions | q/pair mean | median | std | min-max | words/q mean | words/q median |",
        "|---|---|---|---|---|---|---|---|---|"]
for name, ss in sets.items():
    n = [len(s) for s in ss]
    w = [len(q.split()) for s in ss for q in s]
    rows.append(f"| {name} | {len(ss)} | {sum(n)} | {mean(n):.2f} | {median(n):g} | {stdev(n):.2f} | {min(n)}-{max(n)} "
                f"| {mean(w):.2f} | {median(w):g} |")

dist = ["| #questions | " + " | ".join(sets) + " |", "|---" * (len(sets) + 1) + "|"]
counts = {k: Counter(len(s) for s in v) for k, v in sets.items()}
for k in range(0, max(max(c) for c in counts.values()) + 1):
    dist.append(f"| {k} | " + " | ".join(str(counts[s][k]) for s in sets) + " |")

(HERE / "stats.md").write_text("## Summary\n\n" + "\n".join(rows) + "\n\n## Distribution of #questions per pair\n\n"
                               + "\n".join(dist) + "\n")
print((HERE / "stats.md").read_text())

# plots: normalised (fraction of pairs) so 100- and 20-pair sets are comparable
fig, ax = plt.subplots(figsize=(8, 4))
mx = max(max(c) for c in counts.values())
x = np.arange(0, mx + 1)
wdt = 0.8 / len(sets)
for i, (name, ss) in enumerate(sets.items()):
    ax.bar(x + i * wdt - 0.4 + wdt / 2, [counts[name][k] / len(ss) for k in x], wdt, label=f"{name} (n={len(ss)} pairs)")
ax.set(xlabel="questions per pair", ylabel="fraction of pairs", title="Number of questions per text-span pair", xticks=x)
ax.legend()
fig.tight_layout()
fig.savefig(HERE / "num_questions.png", dpi=150)

fig, ax = plt.subplots(figsize=(8, 4))
lens = [[len(q.split()) for s in ss for q in s] for ss in sets.values()]
ax.boxplot(lens, tick_labels=[f"{k}\n(n={len(v)} q)" for k, v in zip(sets, lens)], showmeans=True)
ax.set_ylim(0, 35)  # ponytail: clips the one 67-word outlier (id 8), noted in the title
ax.set(ylabel="words per question", title="Question length (triangle = mean; one 67-word outlier above the axis)")
ax.tick_params(axis="x", labelsize=8)
fig.tight_layout()
fig.savefig(HERE / "question_length.png", dpi=150)
