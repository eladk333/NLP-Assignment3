# NLP Assignment 3 — Question Generation

Assignment spec and data: `assignment/` (copied from yoavg/nlp2026-2027/ass3).

## Layout (branch `gilad`)
**The write-up is [`REPORT.md`](REPORT.md).** Run with the vLLM server described in `llm.py` (Qwen4-35B-A3B-FP8, thinking off, T=0).

| part | run | deliverable |
|---|---|---|
| 1 | `python part1/make_annotations.py` | `part1/annotations.jsonl` |
| 2 | `python part2/generate.py && python part2/compare.py && python part2/generate.py --final facts` | `part2/generations.jsonl` |
| 3 | `python part3/stats.py` | `part3/stats.md`, plots |
| 4 | `python part4/rouge_eval.py` (ROUGE-W: `metrics.py`) | `part4/rouge_table.md` |
| 5 | `python part5/validate.py` | `part5/validation_outputs.jsonl`, `part5/validation_gold_questions.jsonl` |
| 6 | `python part6/judge.py` (`--resummarize` to rebuild tables without LLM calls) | `part6/llm_judge_outputs.jsonl` |
| 7 | `python part7/manual_eval.py summarize` (after filling `manual_eval.json`) | `part7/summary.md` |
| 8 | `python part8/correlations.py` | `part8/correlations.md` |
