"""Part 2: compare prompt variants.

For each variant: #questions/pair, ROUGE vs our 20 gold annotations (spec linearization + set-matched
ROUGE-L), and a quick self-consistency check on all 100 pairs: the model answers every generated
question from the text and we test whether it returns the span (same rule as Part 5).
Writes part2/compare.md.
"""
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent.parent))
from llm import QA_WITH_TEXT, answer_matches, chat, load_jsonl, pmap  # noqa: E402
from metrics import rouge_matched, rouge_sets  # noqa: E402

HERE = Path(__file__).parent
gold = {g["id"]: g["questions"] for g in load_jsonl(HERE.parent / "part1/annotations.jsonl")}

lines = ["| variant | q/pair (100) | empty sets | R-2 F | R-L F | R-W F | matched R-L F | QA-with-text returns span |",
         "|---|---|---|---|---|---|---|---|"]
for path in sorted((HERE / "variants").glob("*.jsonl")):
    rows = load_jsonl(path)
    g = [r for r in rows if r["id"] in gold]
    rs = [rouge_sets(gold[r["id"]], r["questions"]) for r in g]
    items = [(r, q) for r in rows for q in r["questions"]]

    def ok(item):
        r, q = item
        a = chat(QA_WITH_TEXT.format(context=r["context"], question=q), max_tokens=40)
        return answer_matches(q, a, r["answer_span"])[0]

    valid = mean(pmap(ok, items)) if items else 0
    lines.append(f"| {path.stem} | {mean(len(r['questions']) for r in rows):.2f} | {sum(not r['questions'] for r in rows)} | "
                 + " | ".join(f"{mean(x[m]['f'] for x in rs):.3f}" for m in ("R2", "RL", "RW"))
                 + f" | {mean(rouge_matched(gold[r['id']], r['questions'])['f'] for r in g):.3f} | {valid:.1%} |")

(HERE / "compare.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
