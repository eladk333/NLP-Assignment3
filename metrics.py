"""ROUGE over question sets (Part 4), also used to compare prompt variants in Part 2.

rouge-score ships ROUGE-N and ROUGE-L but no ROUGE-W, so ROUGE-W (weighted LCS, Lin 2004,
f(k)=k**1.2) is implemented here on top of rouge-score's own tokenizer.
"""
from rouge_score import rouge_scorer, tokenizers

_scorer = rouge_scorer.RougeScorer(["rouge2", "rougeL"])
_tok = tokenizers.DefaultTokenizer(use_stemmer=False)
ALPHA = 1.2


def linearize(questions):
    """Spec: sort alphabetically, wrap each in <BOQ> ... <EOQ>, join with newlines."""
    return "\n".join(f"<BOQ> {q} <EOQ>" for q in sorted(questions))


def _wlcs(x, y):
    # c = weighted LCS score, w = length of the consecutive run ending at (i, j)
    n = len(y)
    c = [[0.0] * (n + 1) for _ in range(len(x) + 1)]
    w = [[0] * (n + 1) for _ in range(len(x) + 1)]
    for i in range(1, len(x) + 1):
        for j in range(1, n + 1):
            if x[i - 1] == y[j - 1]:
                k = w[i - 1][j - 1]
                c[i][j] = c[i - 1][j - 1] + (k + 1) ** ALPHA - k ** ALPHA
                w[i][j] = k + 1
            elif c[i - 1][j] > c[i][j - 1]:
                c[i][j] = c[i - 1][j]
            else:
                c[i][j] = c[i][j - 1]
    return c[-1][-1]


def rouge_w(gold_text, pred_text):
    g, p = _tok.tokenize(gold_text), _tok.tokenize(pred_text)
    if not g or not p:
        return dict(p=0.0, r=0.0, f=0.0)
    s = _wlcs(g, p)
    r = (s / len(g) ** ALPHA) ** (1 / ALPHA)
    pr = (s / len(p) ** ALPHA) ** (1 / ALPHA)
    return dict(p=pr, r=r, f=0.0 if r + pr == 0 else 2 * r * pr / (r + pr))


def rouge_text(gold_text, pred_text):
    s = _scorer.score(gold_text, pred_text)
    out = {m: dict(p=s[k].precision, r=s[k].recall, f=s[k].fmeasure) for m, k in (("R2", "rouge2"), ("RL", "rougeL"))}
    out["RW"] = rouge_w(gold_text, pred_text)
    return out


def rouge_sets(gold_qs, pred_qs):
    return rouge_text(linearize(gold_qs), linearize(pred_qs))


def rouge_matched(gold_qs, pred_qs, metric="rougeL"):
    """Alternative (set-aware) ROUGE: score each question against its best counterpart.
    Recall = mean over gold of best F vs any prediction; precision = mean over preds of best F vs any gold."""
    sc = rouge_scorer.RougeScorer([metric])
    if not gold_qs or not pred_qs:
        return dict(p=0.0, r=0.0, f=0.0)
    m = [[sc.score(g, p)[metric].fmeasure for p in pred_qs] for g in gold_qs]
    r = sum(max(row) for row in m) / len(gold_qs)
    pr = sum(max(col) for col in zip(*m)) / len(pred_qs)
    return dict(p=pr, r=r, f=0.0 if r + pr == 0 else 2 * r * pr / (r + pr))


if __name__ == "__main__":
    # self-checks
    a = linearize(["what is b?", "what is a?"])
    assert a.splitlines()[0] == "<BOQ> what is a? <EOQ>"
    print("tokens:", _tok.tokenize(a))
    same = rouge_sets(["who wrote it?"], ["who wrote it?"])
    assert all(abs(same[m]["f"] - 1) < 1e-9 for m in same), same
    # weighted LCS prefers consecutive matches: one 4-run beats four separated matches
    assert rouge_w("a b c d", "a b c d x x x x")["r"] > rouge_w("a b c d", "a x b x c x d x")["r"]
    assert rouge_matched(["q one", "q two"], ["q two", "q one"])["f"] == 1.0
    # Lin (2004) worked example with f(k)=k^2: X=ABCDEFG, Y1=ABCDHIK (one 4-run), Y2=AHBKCID (four 1-runs)
    ALPHA, saved = 2, ALPHA
    X, Y1, Y2 = list("abcdefg"), list("abcdhik"), list("ahbkcid")
    assert _wlcs(X, Y1) == 16 and _wlcs(X, Y2) == 4
    # with f(k)=k the weighted LCS is the plain LCS, so ROUGE-W equals rouge-score's ROUGE-L
    ALPHA = 1
    g, pq = linearize(["Who was the Duchess's lover?"]), linearize(["Who was rumoured to be the Duchess's lover?"])
    assert abs(rouge_w(g, pq)["f"] - _scorer.score(g, pq)["rougeL"].fmeasure) < 1e-9
    ALPHA = saved
    print("ok", rouge_sets(["Who was the Duchess's lover?"], ["Who was rumoured to be the Duchess's lover?"]))
