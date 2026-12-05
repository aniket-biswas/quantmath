"""
Number sequences: find the next term. Each rule is its own skill so analytics can show
which pattern types you miss. The trick states the rule.
"""
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103]


def _q(terms, nxt, skill, rule):
    return {"op": "seq", "prompt": ", ".join(str(t) for t in terms) + ", ?", "answer": nxt,
            "answer_str": str(nxt), "tol": 0, "skill": skill, "trick": rule}


def seq_arith(rng):
    a, d = rng.randint(2, 90), rng.choice([i for i in range(-15, 26) if i not in (0, 1, -1)])
    if d < 0:
        a += 6 * abs(d)
    t = [a + i * d for i in range(6)]
    return _q(t[:5], t[5], "seq.arith", f"add {d} each time" if d > 0 else f"subtract {-d} each time")


def seq_geom(rng):
    r = rng.choice((2, 3, 4, 5))
    a = rng.randint(1, 9 if r <= 3 else 4)
    t = [a * r ** i for i in range(5)]
    if rng.random() < 0.3:  # halving version
        t = t[::-1]
        return _q(t[:4], t[4], "seq.geom", f"divide by {r} each time")
    return _q(t[:4], t[4], "seq.geom", f"multiply by {r} each time")


def seq_quad(rng):
    a, d, s = rng.randint(1, 20), rng.randint(1, 9), rng.randint(1, 5)
    t = [a]
    for i in range(5):
        t.append(t[-1] + d + s * i)
    diffs = [t[i + 1] - t[i] for i in range(4)]
    return _q(t[:5], t[5], "seq.quad", f"differences {', '.join(map(str, diffs))} grow by {s}")


def seq_interleave(rng):
    a, d1 = rng.randint(1, 30), rng.choice((2, 3, 4, 5, 7, 10))
    b, d2 = rng.randint(30, 90), rng.choice((-3, -2, -1, 1, 5, 6))
    x = [a + i * d1 for i in range(4)]
    y = [b + i * d2 for i in range(3)]
    t = [x[0], y[0], x[1], y[1], x[2], y[2], x[3]]
    return _q(t[:6], t[6], "seq.interleave",
              f"two sequences alternate: odd terms {'+' if d1 > 0 else ''}{d1}, even terms {'+' if d2 > 0 else ''}{d2}")


def seq_fib(rng):
    a, b = rng.randint(1, 9), rng.randint(1, 12)
    t = [a, b]
    for _ in range(5):
        t.append(t[-1] + t[-2])
    return _q(t[:6], t[6], "seq.fib", "each term = sum of the previous two")


def seq_recur(rng):
    k, c = rng.choice((2, 2, 3)), rng.choice((-2, -1, 1, 2, 3))
    a = rng.randint(1, 6)
    t = [a]
    for _ in range(5):
        t.append(t[-1] * k + c)
    return _q(t[:5], t[5], "seq.recur", f"× {k} then {'+' if c > 0 else '−'} {abs(c)}")


def seq_powers(rng):
    kind = rng.choice(("sq", "sq+", "cube", "prime"))
    s = rng.randint(1, 9)
    if kind == "sq":
        t = [(s + i) ** 2 for i in range(6)]
        rule = "consecutive squares"
    elif kind == "sq+":
        c = rng.choice((-1, 1, 2, 3))
        t = [(s + i) ** 2 + c for i in range(6)]
        rule = f"squares {'+' if c > 0 else '−'} {abs(c)}"
    elif kind == "cube":
        s = rng.randint(1, 5)
        t = [(s + i) ** 3 for i in range(6)]
        rule = "consecutive cubes"
    else:
        i = rng.randint(0, len(PRIMES) - 7)
        t = PRIMES[i:i + 6]
        rule = "consecutive primes"
    return _q(t[:5], t[5], "seq.powers", rule)
