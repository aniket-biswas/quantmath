"""
Mental-math shortcuts.

`shortcut(op, a, b)` returns a one-line trick for a specific question, so the review
list can show *how* to do it faster, not just the answer. Every number in the string
is computed, so the tricks are always arithmetically correct.
"""


def _round10(n):
    """Nearest multiple of 10 and the signed distance to it."""
    r = round(n / 10) * 10
    return r, n - r


def _add(a, b):
    big, small = max(a, b), min(a, b)
    up = (small // 10 + 1) * 10
    if small % 10 >= 7:
        return f"round and fix: {big} + {up} − {up - small} = {big + up} − {up - small}"
    if small >= 10:
        t, u = small - small % 10, small % 10
        return f"split: {big} + {t} = {big + t}, then + {u}"
    return ""


def _sub(a, b):
    up = (b // 10 + 1) * 10
    if b % 10 >= 7:
        return f"round and fix: {a} − {up} + {up - b} = {a - up} + {up - b}"
    if b >= 10:
        t, u = b - b % 10, b % 10
        return f"split: {a} − {t} = {a - t}, then − {u}"
    return ""


def _mul(a, b):
    x, y = min(a, b), max(a, b)
    # squares ending in 5: 65² → 6×7 = 42, append 25
    if x == y and x % 10 == 5 and x < 100:
        n = x // 10
        return f"ends in 5: {n} × {n + 1} = {n * (n + 1)}, append 25"
    # same tens digit, units add to 10: 63 × 67 → 6×7 | 3×7
    if 10 <= x < 100 and 10 <= y < 100 and x // 10 == y // 10 and x % 10 + y % 10 == 10:
        t = x // 10
        return f"same tens, units sum to 10: {t} × {t + 1} = {t * (t + 1)} | {x % 10} × {y % 10} = {x % 10 * (y % 10):02d}"
    other = {x: y, y: x}
    for k, label in ((25, "× 100 ÷ 4"), (5, "× 10 ÷ 2")):
        if k in (x, y):
            o = other[k]
            m = 100 if k == 25 else 10
            d = 4 if k == 25 else 2
            return f"{o} {label}: {o * m} ÷ {d}"
    if 11 in (x, y) and 10 <= other[11] < 100:
        o = other[11]
        return f"× 11: {o} × 10 + {o} = {o * 10} + {o}"
    if 9 in (x, y):
        o = other[9]
        return f"× 9: {o} × 10 − {o} = {o * 10} − {o}"
    # round the operand that is closest to a multiple of 10
    for n in sorted((x, y), key=lambda v: abs(_round10(v)[1])):
        r, d = _round10(n)
        if n >= 10 and 1 <= abs(d) <= 3:
            o = other[n]
            sign = "+" if d > 0 else "−"
            return f"round: ({r} {sign} {abs(d)}) × {o} = {r * o} {sign} {abs(d) * o}"
    # split the larger number into tens and units
    t, u = y - y % 10, y % 10
    if t and u:
        return f"split: {t} × {x} + {u} × {x} = {t * x} + {u * x}"
    return ""


def _div(dividend, divisor):
    q = dividend // divisor
    if divisor == 5:
        return f"÷ 5 = × 2 ÷ 10: {dividend * 2} ÷ 10"
    if divisor % 2 == 0 and divisor >= 4:
        return f"halve both: {dividend // 2} ÷ {divisor // 2}"
    if q >= 10:
        tq = q - q % 10
        part = divisor * tq
        rest = dividend - part
        if rest:
            return f"split: {dividend} = {part} + {rest} → {tq} + {rest // divisor}"
    return f"think: {divisor} × ? = {dividend}"


def shortcut(op, a, b):
    try:
        return {"add": _add, "sub": _sub, "mul": _mul, "div": _div}[op](a, b)
    except KeyError:
        return ""
