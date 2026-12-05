"""
Estimation questions: any answer within ±5% counts as correct.
The trick shows the 2-significant-figure rounding that gets you there.
"""
import math
from decimal import Decimal

from .numfmt import commas, fmt

TOL = 0.05


def _sig(x, n=2):
    if x == 0:
        return 0
    return round(x, -int(math.floor(math.log10(abs(x)))) + (n - 1))


def _q(prompt, answer, skill, trick):
    return {"op": "est", "prompt": f"≈ {prompt}", "answer": answer, "answer_str": fmt(_sig(answer, 3)),
            "tol": abs(answer) * TOL, "skill": skill, "trick": trick}


def est_mul(rng):
    if rng.random() < 0.5:
        a = rng.randint(1000, 9999)
        b = float(Decimal(rng.randint(11, 99)) / Decimal(rng.choice((1000, 10000, 100))))
        bs = fmt(b)
    else:
        a, b = rng.randint(120, 999), rng.randint(120, 999)
        bs = str(b)
    ra, rb = _sig(a), _sig(b)
    return _q(f"{commas(a)} × {bs}", a * b, "est.mul", f"round to 2 sig figs: {fmt(ra)} × {fmt(rb)} = {fmt(ra * rb)}")


def est_div(rng):
    a = rng.randint(1000, 99999)
    b = rng.randint(13, 97)
    while a % b == 0:
        b += 1
    ra, rb = _sig(a), _sig(b, 1) if b < 20 else _sig(b)
    return _q(f"{commas(a)} ÷ {b}", a / b, "est.div", f"round: {fmt(ra)} ÷ {fmt(rb)} ≈ {fmt(round(ra / rb, 1))}")


def est_sqrt(rng):
    n = rng.randint(150, 9999)
    while int(math.isqrt(n)) ** 2 == n:
        n += 1
    lo = math.isqrt(n)
    hi = lo + 1
    frac = (n - lo * lo) / (hi * hi - lo * lo)
    return _q(f"√{commas(n)}", math.sqrt(n), "est.sqrt",
              f"{lo}² = {lo * lo}, {hi}² = {hi * hi} → about {lo} + {frac:.1f} = {lo + frac:.1f}")
