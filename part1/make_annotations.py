"""Convert part1/annotations_draft.json (hand-edited) into annotations.jsonl.

Usage: python part1/make_annotations.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
draft = json.loads((HERE / "annotations_draft.json").read_text())

with open(HERE / "annotations.jsonl", "w") as f:
    for item in draft:
        qs = [q.strip() for q in item["questions"] if q.strip()]
        if not qs:
            print(f"warning: id {item['id']} has no questions yet")
        if len(set(q.lower() for q in qs)) != len(qs):
            print(f"warning: id {item['id']} has duplicate questions")
        item["questions"] = qs
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

n = sum(len(i["questions"]) for i in draft)
print(f"wrote {len(draft)} pairs, {n} questions -> {HERE / 'annotations.jsonl'}")
