"""
Trading maths: odds, Kelly sizing, average price and P&L, option payoffs, put–call parity, bet EV.
Used by the Trading maths drill (auto-advance, typed answers).
"""
from decimal import Decimal
from fractions import Fraction

from .numfmt import fmt


def _q(prompt, answer, skill, trick, tol=0.0):
    return {"op": "trade", "prompt": prompt, "answer": float(answer), "answer_str": fmt(answer),
            "tol": tol, "skill": skill, "trick": trick}


def odds(rng):
    if rng.random() < 0.5:
        a = rng.choice((1, 2, 3, 4, 5, 9, 19))
        p = Fraction(1, a + 1)
        return _q(f"Odds of {a} to 1 against → probability?", p, "fin.odds",
                  f"a to 1 against means 1 win in a + 1: 1/{a + 1}", tol=max(float(p) * 0.01, 0.0005))
    p = rng.choice((Fraction(1, 5), Fraction(1, 4), Fraction(1, 10), Fraction(1, 3), Fraction(2, 5), Fraction(1, 20)))
    against = (1 - p) / p
    return _q(f"Probability {fmt(float(p))} → odds against (x to 1). x?", against, "fin.odds",
              f"(1 − p) ÷ p = {fmt(float(1 - p))} ÷ {fmt(float(p))}", tol=0.01)


def kelly(rng):
    for _ in range(100):
        b = rng.choice((1, 1, 2, 3))
        p = Fraction(rng.choice((55, 60, 65, 40, 45, 50, 35)), 100)
        f = (b * p - (1 - p)) / b
        if f > 0:
            break
    pct = float(f) * 100
    payoff = "an even-money bet" if b == 1 else f"a bet paying {b} to 1"
    return _q(f"Kelly stake for {payoff} with win probability {fmt(float(p))}? (% of bankroll)", round(pct, 2), "fin.kelly",
              f"f* = (b·p − q) / b = ({b} × {fmt(float(p))} − {fmt(float(1 - p))}) / {b}", tol=0.6)


def avg_price(rng):
    q1, q2 = rng.choice((100, 200, 300, 400, 500)), rng.choice((100, 200, 300, 500))
    p1 = Decimal(rng.randint(2000, 8000)) / 100
    p2 = p1 + Decimal(rng.choice((-1, 1))) * Decimal(rng.randint(10, 150)) / 100
    avg = (q1 * p1 + q2 * p2) / (q1 + q2)
    avg = avg.quantize(Decimal("0.001"))
    return _q(f"Buy {q1} @ {fmt(p1)} and {q2} @ {fmt(p2)}. Average price?", avg, "fin.pnl",
              f"weighted: {fmt(p1)} + ({fmt(p2 - p1)} × {q2}/{q1 + q2})", tol=0.0051)


def pnl(rng):
    qty = rng.choice((100, 200, 250, 400, 500, 1000))
    entry = Decimal(rng.randint(1000, 9000)) / 100
    move = Decimal(rng.randint(-150, 150)) / 100 or Decimal("0.25")
    side = rng.choice(("Bought", "Sold short"))
    exit_ = entry + move
    profit = qty * move if side == "Bought" else -qty * move
    return _q(f"{side} {qty} @ {fmt(entry)}, closed @ {fmt(exit_)}. P&L?", profit, "fin.pnl",
              f"{'(exit − entry)' if side == 'Bought' else '(entry − exit)'} × qty = {fmt(move if side == 'Bought' else -move)} × {qty}")


def option_payoff(rng):
    k = rng.choice((50, 80, 100, 120, 150))
    s = k + rng.randint(-25, 25)
    kind = rng.choice(("call", "put"))
    side = rng.choice(("Long", "Short"))
    prem = rng.choice((0, 0, 2, 3, 5))
    intrinsic = max(0, s - k) if kind == "call" else max(0, k - s)
    value = intrinsic - prem if side == "Long" else prem - intrinsic
    paid = f", premium {prem}" if prem else ""
    ask = "P&L at expiry" if prem else "Payoff at expiry"
    trick = f"{kind} intrinsic = max(0, {'S − K' if kind == 'call' else 'K − S'}) = {intrinsic}"
    if prem:
        trick += f"; {'minus' if side == 'Long' else 'plus'} premium"
    return _q(f"{side} {kind}, K = {k}{paid}, stock at expiry {s}. {ask}?", value, "fin.options", trick)


def parity(rng):
    k = rng.choice((50, 80, 100, 120))
    s = k + rng.randint(-10, 10)
    c = rng.randint(max(1, s - k + 1), max(2, s - k + 12)) if s > k else rng.randint(1, 8)
    p = c - s + k
    if p <= 0:
        c += 1 - p
        p = 1
    if rng.random() < 0.5:
        return _q(f"Zero rates: call = {c}, strike {k}, stock {s}. Put price?", p, "fin.options",
                  f"put–call parity C − P = S − K → P = C − S + K = {c} − {s} + {k}")
    return _q(f"Zero rates: put = {p}, strike {k}, stock {s}. Call price?", c, "fin.options",
              f"C = P + S − K = {p} + {s} − {k}")


def straddle(rng):
    k, cost = rng.choice((50, 80, 100, 150)), rng.choice((4, 6, 7, 10, 12))
    upper = rng.random() < 0.5
    return _q(f"A straddle at K = {k} costs {cost}. {'Upper' if upper else 'Lower'} breakeven?",
              k + cost if upper else k - cost, "fin.options", f"K {'+' if upper else '−'} total premium")


def bet_ev(rng):
    win, lose = rng.choice((20, 30, 40, 50, 90)), rng.choice((4, 5, 8, 10, 15))
    p = Fraction(rng.choice((1, 1, 2)), rng.choice((4, 5, 10)))
    ev = p * win - (1 - p) * lose
    return _q(f"Win {win} with probability {fmt(float(p))}, otherwise lose {lose}. EV?", ev, "fin.ev",
              f"{fmt(float(p))} × {win} − {fmt(float(1 - p))} × {lose}", tol=0.01)
