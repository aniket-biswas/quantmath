"""
Skill registry.

Every generated question carries exactly one skill tag from this registry.
Analytics group attempts by tag; `prereqs` forms the concept graph used to find
the *root* gap behind a weak skill (e.g. slow division usually means weak times tables).
`target_ms` is the time a strong candidate takes; mastery is measured against it.
"""
from dataclasses import dataclass, field

from django.urls import reverse


@dataclass(frozen=True)
class Skill:
    tag: str
    name: str
    category: str
    target_ms: int
    prereqs: tuple = field(default_factory=tuple)

    @property
    def drill_url(self):
        mode = SOLVE_CATEGORIES.get(self.category)
        if mode:
            return reverse("mode_setup", args=[mode]) + (f"?skill={self.tag}" if mode == "probability" else "")
        return reverse("focus", args=[self.tag])


SKILLS = {
    s.tag: s
    for s in [
        # arithmetic
        Skill("add.2d", "2-digit addition", "addition", 1500),
        Skill("add.3d", "3-digit addition", "addition", 2800, ("add.2d",)),
        Skill("sub.2d", "2-digit subtraction", "subtraction", 1800, ("add.2d",)),
        Skill("sub.3d", "3-digit subtraction", "subtraction", 3200, ("sub.2d", "add.3d")),
        Skill("mul.tables", "Times tables (2–12 × 2–100)", "multiplication", 2200, ("add.2d",)),
        Skill("mul.2dx2d", "2-digit × 2-digit", "multiplication", 5500, ("mul.tables", "add.3d")),
        Skill("div.tables", "Division by 2–12", "division", 2500, ("mul.tables",)),
        Skill("div.2d", "Division by 2-digit numbers", "division", 5500, ("div.tables", "mul.2dx2d")),
        # fractions, decimals, percentages
        Skill("frac.to_dec", "Fraction → decimal", "fractions", 2500, ("div.tables",)),
        Skill("frac.add", "Adding & multiplying fractions", "fractions", 6000, ("mul.tables",)),
        Skill("dec.mul", "Decimal multiplication", "decimals", 4500, ("mul.tables",)),
        Skill("dec.div", "Decimal division", "decimals", 4000, ("div.tables",)),
        Skill("pct.of", "x% of y", "percentages", 3500, ("mul.tables", "dec.mul")),
        Skill("pct.change", "Percentage change", "percentages", 5000, ("pct.of", "div.tables")),
        Skill("pct.reverse", "Reverse percentages", "percentages", 6000, ("pct.of", "dec.div")),
        Skill("pct.convert", "Decimal/fraction → %", "percentages", 2500, ("frac.to_dec",)),
        Skill("fin.bps", "Basis points", "finance", 3500, ("pct.convert",)),
        # estimation (±5%)
        Skill("est.mul", "Estimate products", "estimation", 6000, ("mul.2dx2d",)),
        Skill("est.div", "Estimate quotients", "estimation", 6000, ("div.2d",)),
        Skill("est.sqrt", "Estimate square roots", "estimation", 5000, ("mul.2dx2d",)),
        # sequences
        Skill("seq.arith", "Arithmetic sequences", "sequences", 6000, ("add.2d",)),
        Skill("seq.geom", "Geometric sequences", "sequences", 7000, ("mul.tables",)),
        Skill("seq.quad", "Second differences", "sequences", 12000, ("seq.arith",)),
        Skill("seq.interleave", "Interleaved sequences", "sequences", 12000, ("seq.arith",)),
        Skill("seq.fib", "Fibonacci-style", "sequences", 9000, ("add.2d",)),
        Skill("seq.recur", "×k + c rules", "sequences", 12000, ("mul.tables",)),
        Skill("seq.powers", "Squares, cubes, primes", "sequences", 9000, ("mul.tables",)),
        # probability & expected value (worked problems)
        Skill("prob.dice", "Dice probability", "probability", 45000, ("frac.add",)),
        Skill("prob.coins", "Coin flips & binomial", "probability", 45000, ("prob.combo",)),
        Skill("prob.cards", "Card probability", "probability", 60000, ("frac.add",)),
        Skill("prob.combo", "Counting & combinations", "probability", 45000, ("mul.tables",)),
        Skill("prob.conditional", "Conditional probability", "probability", 75000, ("prob.dice",)),
        Skill("prob.bayes", "Bayes' rule", "probability", 90000, ("prob.conditional", "pct.of")),
        Skill("prob.ev", "Expected value", "probability", 45000, ("frac.add",)),
        Skill("prob.waiting", "Expected waiting times", "probability", 45000, ("prob.ev",)),
        Skill("prob.linearity", "Linearity of expectation", "probability", 60000, ("prob.ev",)),
        Skill("prob.classic", "Classic interview problems", "probability", 120000, ("prob.ev", "prob.conditional")),
        # trading maths (drill)
        Skill("fin.odds", "Odds ↔ probability", "trading", 5000, ("frac.to_dec",)),
        Skill("fin.kelly", "Kelly bet sizing", "trading", 12000, ("fin.odds", "dec.mul")),
        Skill("fin.pnl", "Average price & P&L", "trading", 8000, ("dec.mul",)),
        Skill("fin.options", "Option payoffs & parity", "trading", 7000, ("add.2d",)),
        Skill("fin.ev", "Bet expected value", "trading", 8000, ("dec.mul",)),
        # other worked-problem modes
        Skill("fermi.estimate", "Fermi estimation", "fermi", 120000, ("est.mul",)),
        Skill("puzzle.logic", "Brainteasers", "brainteasers", 120000),
        Skill("mm.quote", "Market making", "market making", 30000, ("prob.ev",)),
    ]
}

# categories practised in worked-problem modes rather than timed drills
SOLVE_CATEGORIES = {"probability": "probability", "fermi": "fermi", "brainteasers": "puzzles", "market making": "mm"}

CATEGORY_LABELS = {
    "addition": ("+", "Addition"),
    "subtraction": ("−", "Subtraction"),
    "multiplication": ("×", "Multiplication"),
    "division": ("÷", "Division"),
    "fractions": ("½", "Fractions"),
    "decimals": ("0.1", "Decimals"),
    "percentages": ("%", "Percentages"),
    "finance": ("bp", "Basis points"),
    "estimation": ("≈", "Estimation"),
    "sequences": ("…", "Sequences"),
    "probability": ("P", "Probability"),
    "trading": ("$", "Trading maths"),
    "fermi": ("10ⁿ", "Fermi"),
    "brainteasers": ("?", "Brainteasers"),
    "market making": ("⇅", "Market making"),
}


def get(tag):
    return SKILLS.get(tag)


def in_categories(cats):
    return [s.tag for s in SKILLS.values() if s.category in cats]


def root_gap(tag, weak_tags):
    """Walk down the prerequisite graph: if a prerequisite of `tag` is also weak, it's the real gap."""
    skill = SKILLS.get(tag)
    if not skill:
        return tag
    for pre in skill.prereqs:
        if pre in weak_tags:
            return root_gap(pre, weak_tags)
    return tag
