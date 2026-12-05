"""
Multiple-choice wrapper: turns any numeric question into 4 options.

Wrong options are the mistakes people actually make (×10 slips, carry errors, off-by-one,
swapped digits, wrong operation, adding fractions top-and-bottom). Each wrong option keeps
its error label, so choosing it tells the analytics *which* mistake you made.
"""
from fractions import Fraction

from .numfmt import fmt, frac_str


def _numeric_candidates(q):
    v = q["answer"]
    is_int = float(v).is_integer()
    out = []
    if v:
        out += [(v * 10, "place_value"), (v / 10, "place_value")]
    mag = 10 ** max(0, len(str(int(abs(v)))) - 2) if is_int else 0.1
    out += [(v + mag, "carry"), (v - mag, "carry"), (v + 10, "carry"), (v - 10, "carry")]
    step = 1 if is_int else 0.01 if round(v, 1) != v else 0.1
    out += [(v + step, "off_by_small"), (v - step, "off_by_small"), (v + 2 * step, "off_by_small")]
    s = fmt(v)
    digits = [i for i, ch in enumerate(s) if ch.isdigit()]
    if len(digits) >= 2:
        i, j = digits[-2], digits[-1]
        swapped = s[:i] + s[j] + s[i + 1:j] + s[i] + s[j + 1:]
        if swapped != s and not swapped.lstrip("-").startswith("0") and "0" not in (s[i], s[j]):
            try:
                out.append((float(swapped), "transposition"))
            except ValueError:
                pass
    a, b, op = q.get("a"), q.get("b"), q.get("op")
    if a is not None and b is not None:
        alt = {"add": a * b, "mul": a + b, "sub": a + b, "div": a * b}.get(op)
        if alt is not None:
            out.append((alt, "wrong_op"))
    return out


def _fraction_candidates(q):
    a, b, c, d, op = q["parts"]
    true = Fraction(*q["fraction"])
    out = []
    if op == "+":
        out.append((Fraction(a + c, b + d), "fraction_rule"))
        out.append((Fraction(a * c, b * d), "wrong_op"))
    else:
        out.append((Fraction(a * d + c * b, b * d), "wrong_op"))
        out.append((Fraction(a * c, b + d), "fraction_rule"))
    out += [(true + Fraction(1, true.denominator), "off_by_small"),
            (true - Fraction(1, true.denominator), "off_by_small"),
            (Fraction(true.denominator, true.numerator) if true.numerator else true + 1, "fraction_rule")]
    return out


def to_mcq(q, rng, n=4):
    """Return a copy of q with 'options' (strings), 'option_errors' and answer_str set to the right option."""
    q = dict(q)
    if "fraction" in q:
        true = Fraction(*q["fraction"])
        cands = [(frac_str(f), err) for f, err in _fraction_candidates(q) if f > 0 and f != true]
        right = frac_str(true)
    else:
        right = fmt(q["answer"])
        cands = [(fmt(v), err) for v, err in _numeric_candidates(q) if v > 0 and abs(v - q["answer"]) > 1e-9]
    seen, wrong = {right}, []
    rng.shuffle(cands)
    # two passes: first one option per error type (variety), then fill
    for distinct in (True, False):
        for text, err in cands:
            if len(wrong) == n - 1:
                break
            if text in seen or (distinct and err in {w[1] for w in wrong}):
                continue
            seen.add(text)
            wrong.append((text, err))
    k = 1
    while len(wrong) < n - 1:  # rare fallback
        text = fmt(q["answer"] + k * 3)
        if text not in seen:
            seen.add(text)
            wrong.append((text, "other"))
        k += 1
    options = wrong + [(right, "")]
    rng.shuffle(options)
    q["options"] = [o[0] for o in options]
    q["option_errors"] = [o[1] for o in options]
    q["answer_str"] = right
    return q
