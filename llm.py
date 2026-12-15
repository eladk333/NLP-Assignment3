"""Tiny client for the local vLLM server (OpenAI-compatible) serving Qwen4-35B-A3B-FP8.

Thinking is disabled (the assignment asks for low/no reasoning effort); temperature 0.
"""
import json
import re
import string
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = "http://localhost:8123/v1/chat/completions"
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
ROOT = Path(__file__).parent


def chat_full(prompt, system=None, max_tokens=1024, temperature=0.0):
    """Returns (text, finish_reason); finish_reason == 'length' means the reply was cut at max_tokens."""
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = {
        "model": MODEL, "messages": msgs, "max_tokens": max_tokens, "temperature": temperature,
        # Qwen4 defaults to "Reasoning effort is set to high" when unset; force it off for every call.
        "chat_template_kwargs": {"enable_thinking": False, "reasoning_effort": "off"},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        c = json.load(r)["choices"][0]
    return c["message"]["content"].strip(), c["finish_reason"]


def chat(prompt, system=None, max_tokens=1024, temperature=0.0):
    return chat_full(prompt, system, max_tokens, temperature)[0]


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


ABSTAIN = re.compile(r"\b(UNKNOWN|UNANSWERABLE)\b|not (sure|confident|certain)|cannot (know|determine|answer|be determined)"
                     r"|not (available|known|mentioned|stated)|no (information|answer)|i don.t know", re.I)
FINAL = re.compile(r"final answer\s*(?:is|:)?\s*(.*)", re.I)


def _clean(s):
    s = re.sub(r"^\s*(?:\*+\s*)?(?:final answer|answer)\s*(?:is|:)\s*", "", s.strip(), flags=re.I)
    return s.strip(" *_\"'`.")


def extract_answer(reply):
    """The answer part of a QA reply. Even with thinking off, Qwen4 sometimes writes a plain-text
    'Thinking Process:' preamble; then we take the text after the last 'Final answer', else the last line."""
    if reply.lstrip().startswith(("{", "```")):  # the model sometimes answers as JSON: {"answer": "..."}
        try:
            d = parse_json(reply)
            if isinstance(d, dict) and len(d) == 1:
                return _clean(str(next(iter(d.values()))))
        except ValueError:
            pass
    lines = [l for l in reply.splitlines() if l.strip(" *_")]
    if not lines:
        return ""
    if len(lines) == 1:
        return _clean(lines[0])
    for i in range(len(lines) - 1, -1, -1):
        m = FINAL.search(lines[i])
        if m:
            rest = _clean(m.group(1))
            return rest or (_clean(lines[i + 1]) if i + 1 < len(lines) else "")
    return _clean(lines[-1])


def is_abstention(answer):
    return not answer or bool(ABSTAIN.search(answer))


def qa(template, **kw):
    """Run a QA prompt. Returns dict(answer, raw, truncated, abstained)."""
    raw, finish = chat_full(template.format(**kw), system=QA_SYSTEM, max_tokens=200)
    a = extract_answer(raw)
    return dict(answer=a, raw=raw, truncated=finish == "length", abstained=is_abstention(a))


EQUIV = """Decide whether a candidate answer to a question is the SAME answer as the reference answer.

Text (for context): {context}

Question: {question}
Reference answer: {gold}
Candidate answer: {pred}

Say YES only if the candidate names the same specific entity / value / event as the reference
(differences in wording, articles, abbreviation, or a few extra qualifying words are fine).
Say NO if it names a different or merely related entity, is broader or narrower in a way that changes the answer,
lists several alternatives, or is cut off / incomplete.

Reply with exactly one word: YES or NO."""


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.translate(str.maketrans(string.punctuation, " " * len(string.punctuation)))
    return [w for w in s.split() if w not in {"a", "an", "the"}]


def string_match(pred, gold, slack=1):
    """Token-level match: equal, or the gold tokens appear contiguously in the prediction and the prediction is
    at most `slack` tokens longer ('Coldplay band' matches 'Coldplay'; 'the New York metropolitan area' does not match
    'New York' and goes to the LLM check; a long multi-candidate list never matches by string)."""
    p, g = norm(pred), norm(gold)
    if not p or not g:
        return False
    if p == g:
        return True
    contains = any(p[i:i + len(g)] == g for i in range(len(p) - len(g) + 1))
    return contains and len(p) - len(g) <= slack


MAX_ANSWER_TOKENS = 15


def answer_matches(question, pred, gold, context, abstained=False):
    """Our 'equivalent answer' rule. Returns dict(match, how, judge_reply):
    how = 'abstained' | 'too_long' | 'string' | 'llm_yes' | 'llm_no'."""
    if abstained:
        return dict(match=False, how="abstained", judge_reply=None)
    if len(norm(pred)) > MAX_ANSWER_TOKENS:  # not the short answer we asked for: a hedge or a list of candidates
        return dict(match=False, how="too_long", judge_reply=None)
    if string_match(pred, gold):
        return dict(match=True, how="string", judge_reply=None)
    r = chat(EQUIV.format(context=context, question=question, gold=gold, pred=pred), max_tokens=4)
    ok = r.strip(" *.").upper().startswith("YES")
    return dict(match=ok, how="llm_yes" if ok else "llm_no", judge_reply=r)


def parse_json(text):
    """Pull the first JSON object/array out of a model reply (tolerates ```json fences)."""
    s = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    start = min([i for i in (s.find("{"), s.find("[")) if i >= 0], default=0)
    return json.JSONDecoder().raw_decode(s[start:])[0]


if __name__ == "__main__":
    # self-checks (no server needed)
    cases = [("Paris", "Paris"), ("Answer: Paris", "Paris"), ("**Final Answer:** UNKNOWN", "UNKNOWN"),
             ("Thinking Process:\nblah blah\n**Final Answer:** Coldplay", "Coldplay"),
             ("Thinking Process:\n1. it is a band\n2. so\nUNKNOWN", "UNKNOWN"),
             ("Thinking\nFinal Answer\nColdplay", "Coldplay"), ("blah\nso the final answer is Coldplay.", "Coldplay"),
             ("**Answer:**\nColdplay", "Coldplay")]
    for reply, want in cases:
        assert extract_answer(reply) == want, (reply, extract_answer(reply))
    assert extract_answer('{\n  "answer": "New York"\n}') == "New York"
    assert answer_matches("q", " ".join(["word"] * 20) + " Elsner", "Elsner", "ctx")["how"] == "too_long"
    assert is_abstention("UNKNOWN.") and is_abstention("Actually, I'm not confident enough about this")
    assert is_abstention("[Answer not available in my knowledge base]") and not is_abstention("Coldplay")
    assert string_match("the Coldplay band", "Coldplay") and string_match("Beyonce", "Beyoncé")
    assert not string_match("ninety", "nine") and not string_match("her father, Michael Jackson, Stevie Wonder and the Supremes", "Michael Jackson")
    assert not string_match("the New York metropolitan area", "New York")
    assert not string_match("Nohant was the estate of George Sand", "Nohant")
    print("ok")
