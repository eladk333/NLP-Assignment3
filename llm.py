"""Tiny client for the local vLLM server (OpenAI-compatible) serving Qwen4-35B-A3B-FP8.

Thinking is disabled (the assignment asks for low/no reasoning effort); temperature 0.
"""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = "http://localhost:8123/v1/chat/completions"
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
ROOT = Path(__file__).parent


def chat(prompt, system=None, max_tokens=1024, temperature=0.0):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = {
        "model": MODEL, "messages": msgs, "max_tokens": max_tokens, "temperature": temperature,
        # Qwen4 defaults to "Reasoning effort is set to high" when unset; force it off for every call.
        "chat_template_kwargs": {"enable_thinking": False, "reasoning_effort": "off"},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def pmap(fn, items, workers=32):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


def load_jsonl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def write_jsonl(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_data():
    """The 100 pairs, with id = 0-based line number (same ids as part1)."""
    return [dict(id=i, **d) for i, d in enumerate(load_jsonl(ROOT / "assignment/data.jsonl"))]


QA_SYSTEM = "You are a precise reading-comprehension assistant."
QA_WITH_TEXT = """Answer the question using ONLY the text below.
Reply with the shortest span copied from the text that answers the question (a few words, no full sentence).
If the text does not answer the question, reply exactly: UNANSWERABLE

Text:
{context}

Question: {question}
Answer:"""
QA_NO_TEXT = """Answer the question from your own knowledge.
Reply with a short answer only (a few words, no full sentence). Do not explain or show your reasoning.
If you cannot know the answer, reply exactly: UNKNOWN

Question: {question}
Answer:"""


def qa(template, **kw):
    """Run a QA prompt and return just the answer. Even with thinking off, Qwen4 sometimes writes a plain-text
    'Thinking Process:' preamble on the no-text prompt; give it room and keep only the final line in that case."""
    a = chat(template.format(**kw), system=QA_SYSTEM, max_tokens=200)
    if "\n" in a or len(a.split()) > 15:
        lines = [l.strip(" *") for l in a.splitlines() if l.strip(" *")]
        final = [l for l in lines if l.lower().startswith(("final answer", "answer:"))]
        a = final[-1].split(":", 1)[1].strip(" *") if final else lines[-1]
    return a


if __name__ == "__main__":
    # self-check for qa()'s answer extraction, with chat() stubbed out
    for reply, want in [("Paris", "Paris"), ("Thinking Process:\nblah blah\n**Final Answer:** Coldplay", "Coldplay"),
                        ("Thinking Process:\n1. it is a band\n2. so\nUNKNOWN", "UNKNOWN")]:
        chat = lambda *a, _r=reply, **k: _r  # noqa: E731
        assert qa(QA_NO_TEXT, question="q") == want, (reply, qa(QA_NO_TEXT, question="q"))
    print("ok")
EQUIV = """Two short answers to the same question are given. Do they refer to the same thing
(same entity / value / event; differences in wording, articles, abbreviation or extra qualifiers are fine)?

Question: {question}
Answer A: {a}
Answer B: {b}

Reply with exactly one word: YES or NO."""


def norm(s):
    import re, string
    s = s.lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(w for w in s.split() if w not in {"a", "an", "the"})


def string_match(pred, gold):
    p, g = norm(pred), norm(gold)
    return bool(p) and (p == g or g in p or p in g)


def answer_matches(question, pred, gold):
    """Our 'equivalent answer' rule: normalized string match (equal / containment), else ask the LLM.
    Returns (match: bool, how: 'string'|'llm'|'none')."""
    if pred.strip().upper().startswith(("UNANSWERABLE", "UNKNOWN")):
        return False, "none"
    if string_match(pred, gold):
        return True, "string"
    ok = chat(EQUIV.format(question=question, a=pred, b=gold), max_tokens=4).upper().startswith("YES")
    return ok, "llm" if ok else "none"


def parse_json(text):
    """Pull the first JSON object/array out of a model reply (tolerates ```json fences)."""
    s = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    start = min([i for i in (s.find("{"), s.find("[")) if i >= 0], default=0)
    return json.JSONDecoder().raw_decode(s[start:])[0]
