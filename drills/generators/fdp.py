"""
Fractions, decimals, percentages and basis points.

Every function takes a random.Random and returns a question dict:
  prompt, answer (number), answer_str, tol (absolute tolerance), skill, op, trick
"""
from decimal import Decimal
from fractions import Fraction
from math import gcd

from .numfmt import commas, fmt


def _q(prompt, answer, skill, trick, tol=0.0, op="fdp"):
    return {"op": op, "prompt": prompt, "answer": float(answer), "answer_str": fmt(answer),
            "tol": tol, "skill": skill, "trick": trick}


# ---------------------------------------------------------------- fractions

TERMINATING = (2, 4, 5, 8, 16, 20, 25, 40)
REPEATING = (3, 6, 7, 9, 11, 12)


def _frac_trick(n, d):
    if d == 8:
        return f"1/8 = 0.125, so {n}/8 = {n} × 0.125"
    if d == 16:
        return f"1/16 = 0.0625, so {n}/16 = {n} × 0.0625"
    if d == 7:
        return f"1/7 = 0.142857…, so {n}/7 = {n} × 0.142857"
    if d == 9:
        return f"n/9 repeats n: {n}/9 = 0.{n}{n}{n}…"
    if d == 11:
        return f"n/11 repeats 9 × n: {n}/11 = 0.{9 * n:02d}{9 * n:02d}…"
    if d in (3, 6, 12):
        return f"anchor on thirds: 1/3 = 0.333…, 1/6 = 0.1666…, 1/12 = 0.08333…"
    if d in (2, 4, 5):
        return f"1/{d} = {fmt(Fraction(1, d))}, × {n}"
    if d in (20, 25, 40):
        k = 100 // d if d in (20, 25) else None
        return f"scale to /100: × {k} top and bottom" if k else f"1/40 = 0.025, so {n}/40 = {n} × 0.025"
    return f"{n} ÷ {d}"


def frac_to_dec(rng):
    d = rng.choice(TERMINATING + REPEATING)
    n = rng.randint(1, d - 1)
    while gcd(n, d) != 1:
        n = rng.randint(1, d - 1)
    value = Fraction(n, d)
    if d in REPEATING:
        return _q(f"{n}/{d} → decimal (3 dp)", round(float(value), 3), "frac.to_dec", _frac_trick(n, d), tol=0.0006)
    return _q(f"{n}/{d} → decimal", value, "frac.to_dec", _frac_trick(n, d))


def frac_add(rng):
    """a/b ± c/d as a simplified fraction (used as multiple choice in 80-in-8)."""
    b, d = rng.choice((2, 3, 4, 5, 6, 8, 10, 12)), rng.choice((2, 3, 4, 5, 6, 8, 10, 12))
    a, c = rng.randint(1, b - 1), rng.randint(1, d - 1)
    op = rng.choice(("+", "+", "×"))
    x, y = Fraction(a, b), Fraction(c, d)
    res = x + y if op == "+" else x * y
    lcm = b * d // gcd(b, d)
    trick = (f"common denominator {lcm}: {a * lcm // b}/{lcm} + {c * lcm // d}/{lcm}" if op == "+"
             else f"multiply tops and bottoms: {a * c}/{b * d}, then simplify")
    return {"op": "frac", "prompt": f"{a}/{b} {op} {c}/{d}", "answer": float(res), "fraction": [res.numerator, res.denominator],
            "answer_str": str(res.numerator) if res.denominator == 1 else f"{res.numerator}/{res.denominator}",
            "tol": 1e-9, "skill": "frac.add", "trick": trick, "parts": [a, b, c, d, op]}


# ---------------------------------------------------------------- percentages

def pct_of(rng):
    for _ in range(200):
        p = rng.choice((5, 10, 12.5, 15, 20, 25, 30, 35, 40, 45, 60, 75, 80, 120, 150))
        y = rng.choice((rng.randint(4, 99) * 10, rng.randint(2, 40) * 50, rng.randint(11, 99) * 4))
        val = Decimal(str(p)) * y / 100
        if val == val.quantize(Decimal("0.1")):
            break
    if p in (5, 10, 15, 20, 30, 40, 60, 80):
        tens = Decimal(y) / 10
        trick = f"10% = {fmt(tens)}, so {fmt(p)}% = {fmt(tens)} × {fmt(Decimal(str(p)) / 10)}"
    elif p in (12.5, 25, 75):
        frac = {12.5: "1/8", 25: "1/4", 75: "3/4"}[p]
        trick = f"{fmt(p)}% = {frac}: {y} × {frac}"
    else:
        trick = f"{fmt(p)}% of {y} = {y}% of {fmt(p)}, or 1% = {fmt(Decimal(y) / 100)} then × {fmt(p)}"
    return _q(f"{fmt(p)}% of {commas(y)}", val, "pct.of", trick)


def pct_change(rng):
    for _ in range(200):
        a = rng.randint(4, 100) * 5
        p = rng.choice((5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80)) * rng.choice((1, 1, -1))
        b = Decimal(a) * (100 + p) / 100
        if b == int(b) and b > 0:
            b = int(b)
            break
    return _q(f"{a} → {b}: % change?", p, "pct.change",
              f"(new − old) ÷ old = {b - a} ÷ {a}; a fall is negative")


def pct_reverse(rng):
    for _ in range(200):
        o = rng.randint(2, 60) * 20
        p = rng.choice((5, 10, 20, 25, 50, 15, 40))
        up = rng.random() < 0.7
        y = Decimal(o) * (100 + (p if up else -p)) / 100
        if y == int(y):
            y = int(y)
            break
    word = "rise" if up else "fall"
    mult = fmt(Decimal(100 + (p if up else -p)) / 100)
    return _q(f"After a {p}% {word} it is {commas(y)}. Original?", o, "pct.reverse",
              f"divide by the multiplier: {y} ÷ {mult}")


def pct_convert(rng):
    kind = rng.choice(("dec", "frac"))
    if kind == "dec":
        d = Decimal(rng.choice((rng.randint(1, 99), rng.randint(101, 999), rng.randint(1, 9) * 125))) / 1000
        return _q(f"{fmt(d)} → %", d * 100, "pct.convert", "× 100: move the decimal point two places right")
    n, den = rng.choice(((1, 8), (3, 8), (5, 8), (7, 8), (1, 16), (3, 16), (1, 40), (3, 40), (1, 3), (2, 3), (1, 6), (5, 6)))
    val = Decimal(n * 100) / Decimal(den)
    if den in (3, 6):
        return _q(f"{n}/{den} → % (1 dp)", round(float(val), 1), "pct.convert", "1/3 = 33.3%, 1/6 = 16.7%", tol=0.06)
    return _q(f"{n}/{den} → %", val, "pct.convert", f"1/{den} = {fmt(Decimal(100) / den)}%, × {n}")


# ---------------------------------------------------------------- decimals

def dec_mul(rng):
    a = Decimal(rng.choice(("0.35", "0.04", "1.5", "2.5", "0.125", "0.6", "0.25", "0.08", "1.2", "0.75", "0.45", "3.5")))
    b = rng.randint(2, 80) * rng.choice((5, 8, 10, 20, 4))
    val = a * b
    places = -a.as_tuple().exponent
    return _q(f"{fmt(a)} × {commas(b)}", val, "dec.mul",
              f"{fmt(a * 10 ** places)} × {b} = {fmt(a * 10 ** places * b)}, then ÷ {10 ** places}")


def dec_div(rng):
    y = Decimal(rng.choice(("0.2", "0.25", "0.4", "0.5", "0.6", "0.8", "1.2", "1.5", "2.5", "0.3", "0.05")))
    q = rng.randint(2, 60)
    x = y * q
    places = -y.as_tuple().exponent
    k = 10 ** places
    return _q(f"{fmt(x)} ÷ {fmt(y)}", q, "dec.div", f"shift both by × {k}: {fmt(x * k)} ÷ {fmt(y * k)}")


# ---------------------------------------------------------------- basis points

def bps(rng):
    kind = rng.choice(("of", "to_bp", "from_bp"))
    if kind == "of":
        bp = rng.choice((5, 10, 15, 25, 50, 75, 125, 150, 200))
        n = rng.choice((1_000_000, 2_000_000, 2_400_000, 500_000, 4_000_000, 800_000, 10_000_000, 1_600_000))
        return _q(f"{bp} bp of {commas(n)}", Decimal(bp) * n / 10000, "fin.bps",
                  f"1 bp = 1/10,000: {commas(n)} ÷ 10,000 = {commas(n // 10000)}, × {bp}")
    if kind == "to_bp":
        p = Decimal(rng.choice(("0.25", "0.5", "1.25", "1.75", "0.05", "2.4", "0.6", "3.15", "0.125")))
        return _q(f"{fmt(p)}% in bp", p * 100, "fin.bps", "1% = 100 bp, so × 100")
    bp = rng.choice((5, 12.5, 25, 40, 75, 150, 225, 310))
    return _q(f"{fmt(bp)} bp in %", Decimal(str(bp)) / 100, "fin.bps", "100 bp = 1%, so ÷ 100")
