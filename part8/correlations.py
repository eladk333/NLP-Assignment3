"""Part 8: how do the evaluation signals relate? Spearman correlations over the 20 gold pairs (one value per pair).

Signals per pair: ROUGE (Part 4), validation rates (Part 5), LLM-judge rates (Part 6), human (draft) labels (Part 7).
Writes part8/correlations.md. Many signals are nearly constant over these 20 pairs; the table reports how many distinct
values each takes, since a correlation driven by 1-3 pairs means little.
"""
import json
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from llm import load_jsonl  # noqa: E402


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2  # average rank for ties
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = mean(ra), mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return float("nan") if den == 0 else num / den


if __name__ == "__main__":
    assert abs(spearman([1, 2, 3], [10, 20, 30]) - 1) < 1e-9 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-9

    rouge = {s["id"]: s for s in load_jsonl(ROOT / "part4/rouge_scores.jsonl")}
    sheet = {p["id"]: p for p in json.loads((ROOT / "part7/manual_eval.json").read_text())}
    by_pair = lambda rows: {k: [o for o in rows if o["pair_id"] == k] for k in sheet}  # noqa: E731
    val = by_pair(load_jsonl(ROOT / "part5/validation_outputs.jsonl"))
    jud = by_pair(load_jsonl(ROOT / "part6/llm_judge_outputs.jsonl"))
    ids = sorted(sheet)
    sig = {
        "ROUGE-2 F": [rouge[i]["R2"]["f"] for i in ids],
        "ROUGE-L F": [rouge[i]["RL"]["f"] for i in ids],
        "ROUGE-W F": [rouge[i]["RW"]["f"] for i in ids],
        "set-matched ROUGE-L F": [rouge[i]["matched_RL"]["f"] for i in ids],
        "set-matched ROUGE-L recall": [rouge[i]["matched_RL"]["r"] for i in ids],
        "validation: with text → span": [mean(o["with_text"]["vs_span"]["match"] for o in val[i]) for i in ids],
        "validation: no text → span": [mean(o["no_text"]["vs_span"]["match"] for o in val[i]) for i in ids],
        "judge: mean fluency": [mean(o["fluency"] for o in jud[i]) for i in ids],
        "judge: CONSISTENT rate": [mean(o["answerability"] == "CONSISTENT" for o in jud[i]) for i in ids],
        "human: mean fluency": [mean(q["fluency"] for q in sheet[i]["generated"]) for i in ids],
        "human: good rate": [mean(q["good"] for q in sheet[i]["generated"]) for i in ids],
        "human: gold-fact coverage": [sheet[i]["set_eval"]["gold_covered"] / sheet[i]["set_eval"]["n_gold"] for i in ids],
    }
    targets = ["human: gold-fact coverage", "human: good rate", "human: mean fluency"]
    md = ["Spearman ρ over the 20 gold pairs (one value per pair). `distinct` = number of different values the signal takes;",
          "with few distinct values (or a constant), ρ rests on a handful of pairs or is undefined (nan).", "",
          "| signal | distinct | " + " | ".join(f"ρ vs {t}" for t in targets) + " |", "|---" * (len(targets) + 2) + "|"]
    for k, v in sig.items():
        md.append(f"| {k} | {len(set(round(x, 6) for x in v))} | " + " | ".join(
            "—" if k == t else f"{spearman(v, sig[t]):.2f}" for t in targets) + " |")
    md += ["", "ROUGE variants against each other:", "", "| | ROUGE-2 F | ROUGE-L F | ROUGE-W F |", "|---|---|---|---|"]
    for a in ("ROUGE-2 F", "ROUGE-L F", "ROUGE-W F"):
        md.append(f"| {a} | " + " | ".join(f"{spearman(sig[a], sig[b]):.2f}" for b in ("ROUGE-2 F", "ROUGE-L F", "ROUGE-W F")) + " |")
    (Path(__file__).parent / "correlations.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
