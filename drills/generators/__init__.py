"""
Central dispatcher: make_for_skill(tag, rng) builds a question for any skill in skills.py.
Modes (sprint, focus drills, the daily set, tests) all build their question lists from here.
"""
from . import banks, estimate, fdp, probability, sequences, trading
from .arithmetic import make_question

ARITH = {
    "add.2d": ("add", "standard"), "add.3d": ("add", "hard"),
    "sub.2d": ("sub", "standard"), "sub.3d": ("sub", "hard"),
    "mul.tables": ("mul", "standard"), "mul.2dx2d": ("mul", "hard"),
    "div.tables": ("div", "standard"), "div.2d": ("div", "hard"),
}

BUILDERS = {
    "frac.to_dec": fdp.frac_to_dec,
    "frac.add": fdp.frac_add,
    "pct.of": fdp.pct_of,
    "pct.change": fdp.pct_change,
    "pct.reverse": fdp.pct_reverse,
    "pct.convert": fdp.pct_convert,
    "dec.mul": fdp.dec_mul,
    "dec.div": fdp.dec_div,
    "fin.bps": fdp.bps,
    "est.mul": estimate.est_mul,
    "est.div": estimate.est_div,
    "est.sqrt": estimate.est_sqrt,
    "seq.arith": sequences.seq_arith,
    "seq.geom": sequences.seq_geom,
    "seq.quad": sequences.seq_quad,
    "seq.interleave": sequences.seq_interleave,
    "seq.fib": sequences.seq_fib,
    "seq.recur": sequences.seq_recur,
    "seq.powers": sequences.seq_powers,
    "prob.dice": lambda rng: rng.choice((probability.dice_sum, probability.dice_at_least_one))(rng),
    "prob.coins": probability.coins_exact,
    "prob.cards": probability.cards,
    "prob.combo": probability.combinatorics,
    "prob.conditional": probability.conditional,
    "prob.bayes": probability.bayes,
    "prob.ev": probability.expected_value,
    "prob.waiting": probability.waiting,
    "prob.linearity": probability.linearity,
    "prob.classic": lambda rng: rng.choice(banks.probability_items()),
    "fin.odds": trading.odds,
    "fin.kelly": trading.kelly,
    "fin.pnl": lambda rng: rng.choice((trading.avg_price, trading.pnl))(rng),
    "fin.options": lambda rng: rng.choice((trading.option_payoff, trading.parity, trading.straddle))(rng),
    "fin.ev": trading.bet_ev,
    "fermi.estimate": lambda rng: rng.choice(banks.fermi_items()),
    "puzzle.logic": lambda rng: rng.choice(banks.puzzle_items()),
}


def make_for_skill(tag, rng):
    if tag in ARITH:
        op, preset = ARITH[tag]
        return make_question(op, preset, rng)
    return BUILDERS[tag](rng)


def all_tags():
    return list(ARITH) + list(BUILDERS)
