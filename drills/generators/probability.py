"""
Parametric probability & expected-value problems, each with a hint and a worked solution.

Answers are exact Fractions where possible. Users may type a fraction (5/36) or a decimal;
non-integer answers accept ±0.5% (so 3 decimal places is always enough).
"""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb, factorial

from .numfmt import fmt, frac_str


def tol_for(value):
    v = float(value)
    return 0 if v.is_integer() else max(abs(v) * 0.005, 5e-5)


def solve_q(prompt, value, skill, hint, solution, tier, tol=None, op="prob"):
    v = float(value)
    if isinstance(value, Fraction) and value.denominator != 1:
        shown = f"{frac_str(value)} ≈ {v:.4f}".rstrip("0").rstrip(".")
    else:
        shown = fmt(v)
    return {"op": op, "prompt": prompt, "answer": v, "answer_str": shown,
            "tol": tol_for(v) if tol is None else tol, "skill": skill, "trick": hint[:160],
            "hint": hint, "solution": solution, "tier": tier, "scoring": "abs"}


def _pct(x):
    return f"{x:g}%"


# ---------------------------------------------------------------- dice & coins

def dice_sum(rng):
    s = rng.randint(2, 12)
    n = 6 - abs(s - 7)
    pairs = [(a, b) for a in range(1, 7) for b in range(1, 7) if a + b == s]
    return solve_q(
        f"Two fair dice are rolled. What is the probability their sum is {s}?",
        Fraction(n, 36), "prob.dice", "36 equally likely ordered pairs: count the ones that work.",
        f"Pairs adding to {s}: {', '.join(f'({a},{b})' for a, b in pairs)}, that's {n} of 36 → {frac_str(Fraction(n, 36))}.", 1)


def dice_at_least_one(rng):
    n, face = rng.randint(2, 5), rng.randint(1, 6)
    p = 1 - Fraction(5, 6) ** n
    return solve_q(
        f"You roll a fair die {n} times. What is the probability of at least one {face}?",
        p, "prob.dice", "Use the complement: P(at least one) = 1 − P(none).",
        f"P(no {face} in one roll) = 5/6, so P(none in {n}) = (5/6)^{n} = {frac_str(Fraction(5, 6) ** n)}. "
        f"Answer = 1 − that = {frac_str(p)} ≈ {float(p):.4f}.", 1)


def coins_exact(rng):
    n = rng.randint(4, 8)
    k = rng.randint(1, n - 1)
    p = Fraction(comb(n, k), 2 ** n)
    return solve_q(
        f"A fair coin is flipped {n} times. What is the probability of exactly {k} heads?",
        p, "prob.coins", "Count the arrangements: C(n, k), out of 2^n equally likely sequences.",
        f"C({n},{k}) = {comb(n, k)} sequences have {k} heads, out of 2^{n} = {2 ** n}. "
        f"Probability {comb(n, k)}/{2 ** n}" + (f" = {frac_str(p)}" if p.denominator != 2 ** n else "") + f" ≈ {float(p):.4f}.", 1)


# ---------------------------------------------------------------- cards

CARD_TEMPLATES = [
    ("Two cards are drawn from a shuffled 52-card deck. Probability they are the same suit?",
     Fraction(12, 51), "The first card can be anything; what fraction of the remaining 51 match its suit?",
     "After the first card, 12 of the remaining 51 cards share its suit: 12/51 = 4/17."),
    ("Two cards are drawn from a shuffled deck. Probability both are red?",
     Fraction(26, 52) * Fraction(25, 51), "Multiply: P(first red) × P(second red | first red).",
     "26/52 × 25/51 = 650/2652 = 25/102."),
    ("Two cards are drawn in order. Probability the first is an ace and the second a king?",
     Fraction(4, 52) * Fraction(4, 51), "Order matters here: 4/52 for the ace, then 4 kings among 51.",
     "4/52 × 4/51 = 16/2652 = 4/663."),
    ("Two cards are drawn from a shuffled deck. Probability of at least one ace?",
     1 - Fraction(48, 52) * Fraction(47, 51), "Complement: 1 − P(no aces).",
     "P(no ace) = 48/52 × 47/51 = 2256/2652. 1 − that = 396/2652 = 33/221."),
    ("Five cards are dealt. Probability all five are hearts?",
     Fraction(comb(13, 5), comb(52, 5)), "Count hands: C(13,5) all-heart hands out of C(52,5).",
     "C(13,5) = 1287, C(52,5) = 2,598,960. 1287/2598960 = 33/66640."),
]


def cards(rng):
    prompt, p, hint, sol = rng.choice(CARD_TEMPLATES)
    return solve_q(prompt, p, "prob.cards", hint, sol, 1 if p > Fraction(1, 100) else 2)


# ---------------------------------------------------------------- combinatorics

WORDS = ["LEVEL", "BANANA", "COFFEE", "STATS", "MOMMY", "TOFFEE", "LETTER", "PEPPER"]


def combinatorics(rng):
    kind = rng.choice(("choose", "roles", "word"))
    if kind == "choose":
        n, k = rng.randint(6, 12), rng.randint(2, 4)
        return solve_q(f"How many ways can you choose a group of {k} from {n} people?", comb(n, k), "prob.combo",
                       "Order doesn't matter: use C(n, k) = n! / (k!(n−k)!).",
                       f"C({n},{k}) = {comb(n, k)}.", 1)
    if kind == "roles":
        n, k = rng.randint(6, 12), 3
        ways = n * (n - 1) * (n - 2)
        return solve_q(f"From {n} people, how many ways to pick a president, a treasurer and a secretary (all different)?",
                       ways, "prob.combo", "Order matters: n × (n−1) × (n−2).", f"{n} × {n - 1} × {n - 2} = {ways}.", 1)
    w = rng.choice(WORDS)
    counts = Counter(w)
    denom = 1
    for c in counts.values():
        denom *= factorial(c)
    ways = factorial(len(w)) // denom
    reps = " × ".join(f"{c}! ({ch})" for ch, c in counts.items() if c > 1)
    return solve_q(f"How many distinct arrangements of the letters of {w}?", ways, "prob.combo",
                   "n! divided by k! for each letter repeated k times.",
                   f"{len(w)}! = {factorial(len(w))}, divided by {reps} = {ways}.", 2)


# ---------------------------------------------------------------- conditional & Bayes

def conditional(rng):
    t = rng.randint(7, 10)
    rolls = [(a, b) for a, b in product(range(1, 7), repeat=2) if a + b >= t]
    doubles = [r for r in rolls if r[0] == r[1]]
    p = Fraction(len(doubles), len(rolls))
    return solve_q(
        f"Two dice are rolled and you're told the sum is at least {t}. Probability it's a double?",
        p, "prob.conditional", "Shrink the sample space to the outcomes you were told about, then count.",
        f"{len(rolls)} ordered pairs have sum ≥ {t}; of these the doubles are "
        f"{', '.join(f'({a},{b})' for a, b in doubles)} → {len(doubles)}/{len(rolls)} = {frac_str(p)}.", 2)


def bayes(rng):
    prev = rng.choice((1, 2, 5, 10))
    sens = rng.choice((90, 95, 99))
    fp = rng.choice((2, 5, 10))
    tp = prev * sens / 100            # out of 100 people
    fpos = (100 - prev) * fp / 100
    p = tp / (tp + fpos)
    n = 10_000
    return solve_q(
        f"A condition affects {prev}% of people. A test detects {sens}% of real cases and wrongly flags {fp}% of healthy people. "
        f"A random person tests positive. Probability they have the condition? (decimal)",
        round(p, 4), "prob.bayes", "Use counts: imagine 10,000 people and count true and false positives.",
        f"Of {n:,} people, {int(n * prev / 100):,} have it and {fmt(n * tp / 100)} of them test positive. "
        f"Of the {int(n * (100 - prev) / 100):,} healthy, {fmt(n * fpos / 100)} test positive. "
        f"P = {fmt(n * tp / 100)} / ({fmt(n * tp / 100)} + {fmt(n * fpos / 100)}) ≈ {p:.4f}.", 2, tol=0.003)


# ---------------------------------------------------------------- expected value

def expected_value(rng):
    if rng.random() < 0.5:
        k, c = rng.choice((1, 2, 3, 5, 10)), rng.choice((2, 3, 5, 10, 15, 20))
        ev = Fraction(7, 2) * k - c
        return solve_q(f"You pay ${c} to roll a die and win ${k} × the number shown. Expected profit per game?",
                       ev, "prob.ev", "E[face] = 3.5. Expected winnings minus the cost.",
                       f"E[win] = {k} × 3.5 = {fmt(3.5 * k)}; minus ${c} → {fmt(float(ev))}.", 1)
    a, b = rng.choice((12, 18, 24, 30, 36, 60)), rng.choice((1, 2, 3, 5, 6))
    ev = Fraction(a, 6) - Fraction(5 * b, 6)
    return solve_q(f"Roll a die: a six wins ${a}, anything else loses ${b}. Expected value per roll?",
                   ev, "prob.ev", "Weight each outcome by its probability: 1/6 and 5/6.",
                   f"1/6 × {a} − 5/6 × {b} = {fmt(a / 6)} − {fmt(5 * b / 6)} = {frac_str(ev)} ≈ {float(ev):.3f}.", 1)


WAITING = [
    ("How many rolls of a fair die, on average, until the first 6?", 6,
     "For success probability p, the expected wait is 1/p.", "p = 1/6, so E = 6."),
    ("How many rolls, on average, until you roll a 5 or a 6?", 3,
     "Expected wait = 1/p.", "p = 2/6 = 1/3, so E = 3."),
    ("Two dice are rolled repeatedly. Expected number of rolls until a double?", 6,
     "Expected wait = 1/p.", "6 doubles out of 36 → p = 1/6 → E = 6."),
    ("Two dice are rolled repeatedly. Expected number of rolls until the sum is 12?", 36,
     "Expected wait = 1/p.", "Only (6,6): p = 1/36 → E = 36."),
    ("A biased coin lands heads 20% of the time. Expected flips until the first head?", 5,
     "Expected wait = 1/p.", "1 / 0.2 = 5."),
    ("A coin lands heads with probability 0.4. Expected flips until the first tail?", Fraction(5, 3),
     "P(tail) = 0.6. Expected wait = 1/p.", "1 / 0.6 = 5/3 ≈ 1.667."),
]


def waiting(rng):
    prompt, v, hint, sol = rng.choice(WAITING)
    return solve_q(prompt, Fraction(v), "prob.waiting", hint, sol, 2)


def linearity(rng):
    kind = rng.choice(("sixes", "birthdays", "matches", "heads_diff"))
    if kind == "sixes":
        n = rng.choice((12, 18, 30, 60, 100))
        return solve_q(f"You roll a fair die {n} times. Expected number of sixes?", Fraction(n, 6), "prob.linearity",
                       "Linearity of expectation: add up the expectation of each roll.",
                       f"Each roll contributes 1/6, so {n} × 1/6 = {fmt(n / 6)}.", 1)
    if kind == "birthdays":
        n = rng.choice((10, 20, 23, 30, 40))
        v = Fraction(comb(n, 2), 365)
        return solve_q(f"In a group of {n}, expected number of pairs of people who share a birthday (365 equally likely days)? (decimal)",
                       v, "prob.linearity", "Count pairs, then multiply by the chance a given pair matches.",
                       f"C({n},2) = {comb(n, 2)} pairs, each matching with probability 1/365 → {comb(n, 2)}/365 ≈ {float(v):.3f}.", 2)
    if kind == "matches":
        n = rng.choice((5, 10, 52, 100))
        return solve_q(f"{n} letters are put into {n} addressed envelopes at random. Expected number in the right envelope?",
                       1, "prob.linearity", "Each letter is right with probability 1/n. Add them up.",
                       f"{n} letters × 1/{n} = 1, whatever n is.", 2)
    n = rng.choice((10, 20, 50))
    return solve_q(f"A fair coin is flipped {n} times. Expected number of times a head is immediately followed by a tail?",
                   Fraction(n - 1, 4), "prob.linearity", "There are n − 1 adjacent pairs; each is HT with probability 1/4.",
                   f"{n - 1} pairs × 1/4 = {fmt((n - 1) / 4)}.", 3)


GENERATORS = [dice_sum, dice_at_least_one, coins_exact, cards, combinatorics, conditional, bayes,
              expected_value, waiting, linearity]
