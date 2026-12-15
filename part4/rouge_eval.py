"""Part 4: ROUGE-2 / ROUGE-L / ROUGE-W of generated sets vs. our 20 gold sets.

Spec linearization (sorted, <BOQ> q <EOQ>, newline-joined). Also an alternative, set-aware variant:
each question is matched to its best counterpart (metrics.rouge_matched).
Writes part4/rouge_table.md, part4/rouge_scores.jsonl, part4/best_mid_worst.md.
"""
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import load_jsonl, write_jsonl  # noqa: E402
from metrics import linearize, rouge_matched, rouge_sets  # noqa: E402

HERE = Path(__file__).parent
gold = load_jsonl(ROOT / "part1/annotations.jsonl")
gen = {r["id"]: r for r in load_jsonl(ROOT / "part2/generations.jsonl")}
M = ("R2", "RL", "RW")

scores = []
for g in gold:
    p = gen[g["id"]]["questions"]
    s = rouge_sets(g["questions"], p)
    s["matched_RL"] = rouge_matched(g["questions"], p, "rougeL")
    s["matched_R2"] = rouge_matched(g["questions"], p, "rouge2")
    scores.append(dict(id=g["id"], answer_span=g["answer_span"], n_gold=len(g["questions"]), n_pred=len(p), **s))
write_jsonl(HERE / "rouge_scores.jsonl", scores)

hdr = "| id | span | #gold | #pred | " + " | ".join(f"{m} P | {m} R | {m} F" for m in M) + " |"
t = [hdr, "|---" * (4 + 3 * len(M)) + "|"]
for s in scores:
    t.append(f"| {s['id']} | {s['answer_span'][:30]} | {s['n_gold']} | {s['n_pred']} | "
             + " | ".join(f"{s[m]['p']:.3f} | {s[m]['r']:.3f} | {s[m]['f']:.3f}" for m in M) + " |")
t.append("| **avg** | | " + f"{mean(s['n_gold'] for s in scores):.2f} | {mean(s['n_pred'] for s in scores):.2f} | "
         + " | ".join(" | ".join(f"**{mean(s[m][k] for s in scores):.3f}**" for k in "prf") for m in M) + " |")

alt = ["| metric | P | R | F |", "|---|---|---|---|"]
for m in ("RL", "matched_RL", "R2", "matched_R2"):
    alt.append(f"| {m} | " + " | ".join(f"{mean(s[m][k] for s in scores):.3f}" for k in "prf") + " |")
(HERE / "rouge_table.md").write_text("## Per-pair ROUGE (spec linearization)\n\n" + "\n".join(t)
                                     + "\n\n## Linearized vs. set-matched ROUGE (averages)\n\n" + "\n".join(alt) + "\n")

# best / middle / worst F for each metric, with the sets themselves, for manual ranking
gold_by = {g["id"]: g for g in gold}
out = []
for m in M:
    srt = sorted(scores, key=lambda s: s[m]["f"])
    out.append(f"## {m}\n")
    for label, s in (("best", srt[-1]), ("middle", srt[len(srt) // 2]), ("worst", srt[0])):
        g = gold_by[s["id"]]
        out.append(f"### {label}: id {s['id']} (F={s[m]['f']:.3f}), span: {g['answer_span']}\n")
        out.append("Gold:\n```\n" + linearize(g["questions"]) + "\n```\nGenerated:\n```\n"
                   + linearize(gen[s['id']]["questions"]) + "\n```\n")
(HERE / "best_mid_worst.md").write_text("\n".join(out))
print((HERE / "rouge_table.md").read_text())
