"""
Practice modes. Each mode says how to clean its settings, how to build its question list,
how answers are entered, and how it's labelled. Views and the browser runner are generic.

Input styles
- auto:  type the answer, it moves on as soon as it's right (Enter skips). Drills.
- enter: type and press Enter; wrong answers count; no feedback until the end. Tests.
- mcq:   pick option 1–4; no feedback until the end. Tests.
- solve: worked problems, untimed; check → see the solution → next. Hints available.
- mm:    the market-making game (server-driven rounds).
"""
import random
from dataclasses import dataclass, field

from django.utils import timezone

from . import skills as skillreg
from .generators import make_for_skill
from .generators.arithmetic import OPS, PRESETS
from .generators.mcq import to_mcq

DRILL_DURATIONS = (60, 120, 180)
FDP_CATS = ("fractions", "decimals", "percentages", "finance")
SYM = {"add": "+", "sub": "−", "mul": "×", "div": "÷"}


def _duration(data, default=120):
    try:
        d = int(data.get("duration", default))
    except (TypeError, ValueError):
        d = default
    return d if d in DRILL_DURATIONS else default


@dataclass
class Mode:
    key: str
    name: str
    kind: str              # Drill / Test / Daily
    style: str             # auto / enter / mcq
    blurb: str
    inputmode: str = "numeric"
    fixed: dict = field(default_factory=dict)

    # overridden per mode below
    def clean(self, data, user=None):
        return {"duration": _duration(data)}

    def tags(self, config):
        return []

    def build(self, config, rng):
        tags = self.tags(config)
        return [make_for_skill(rng.choice(tags), rng) for _ in range(300)]

    def variant(self, config):
        return f"{self.key}:{config.get('duration')}"

    def label(self, config):
        return self.name

    def count(self, config):
        return config.get("count")

    def negative(self, config):
        return bool(config.get("negative"))

    def meta(self, config, rng):
        return {}


class Sprint(Mode):
    def clean(self, data, user=None):
        ops = [o for o in (data.getlist("ops") if hasattr(data, "getlist") else data.get("ops", [])) if o in OPS] or list(OPS)
        preset = data.get("preset") if data.get("preset") in PRESETS else "standard"
        return {"ops": ops, "preset": preset, "duration": _duration(data)}

    def build(self, config, rng):
        from .generators.arithmetic import make_question
        return [make_question(rng.choice(config["ops"]), config["preset"], rng) for _ in range(300)]

    def variant(self, config):
        return f"sprint:{','.join(config['ops'])}:{config['preset']}:{config['duration']}"

    def label(self, config):
        return f"Speed Sprint · {' '.join(SYM[o] for o in config.get('ops', []) if o in SYM)} · {config.get('preset', 'standard')}"


class FDP(Mode):
    def clean(self, data, user=None):
        cats = [c for c in (data.getlist("cats") if hasattr(data, "getlist") else data.get("cats", [])) if c in FDP_CATS] or list(FDP_CATS)
        return {"cats": cats, "duration": _duration(data)}

    def tags(self, config):
        return skillreg.in_categories(config["cats"])

    def variant(self, config):
        return f"fdp:{','.join(sorted(config['cats']))}:{config['duration']}"

    def label(self, config):
        names = {"fractions": "½", "decimals": "0.1", "percentages": "%", "finance": "bp"}
        return f"Fractions & % · {' '.join(names[c] for c in config.get('cats', []) if c in names)}"


class Estimate(Mode):
    def tags(self, config):
        return skillreg.in_categories(["estimation"])

    def label(self, config):
        return "Estimation · ±5%"


class Test80(Mode):
    MIX = {
        "add.2d": 4, "add.3d": 5, "sub.2d": 3, "sub.3d": 5, "mul.tables": 5, "mul.2dx2d": 7, "div.tables": 3, "div.2d": 2,
        "dec.mul": 6, "dec.div": 6, "pct.of": 8, "pct.change": 4, "pct.convert": 4,
        "frac.add": 8, "frac.to_dec": 6, "fin.bps": 4,
    }

    def clean(self, data, user=None):
        neg = data.get("negative", "on") in ("on", "1", "true", True)
        return {"duration": 480, "count": 80, "negative": neg}

    def build(self, config, rng):
        tags = [t for t, n in self.MIX.items() for _ in range(n)]
        rng.shuffle(tags)
        return [to_mcq(make_for_skill(t, rng), rng) for t in tags]

    def variant(self, config):
        return f"test80:{'neg' if config.get('negative') else 'pos'}"

    def label(self, config):
        return "80-in-8" + (" · negative marking" if config.get("negative") else "")


class Sequences(Mode):
    def clean(self, data, user=None):
        return {"duration": 360, "count": 30}

    def build(self, config, rng):
        tags = skillreg.in_categories(["sequences"])
        order = (tags * 5)[:30]
        rng.shuffle(order)
        return [make_for_skill(t, rng) for t in order]

    def variant(self, config):
        return "sequences"

    def label(self, config):
        return "Sequences test"


class Focus(Mode):
    def clean(self, data, user=None):
        tag = data.get("skill")
        if tag not in skillreg.SKILLS:
            raise ValueError("unknown skill")
        return {"skill": tag, "duration": _duration(data)}

    def tags(self, config):
        return [config["skill"]]

    def variant(self, config):
        return f"focus:{config['skill']}:{config['duration']}"

    def label(self, config):
        s = skillreg.get(config.get("skill", ""))
        return f"Focus · {s.name if s else config.get('skill')}"


class Daily(Mode):
    def clean(self, data, user=None):
        from .recommender import daily_plan
        plan = daily_plan(user)
        return {"duration": 180, "plan": [[p["tag"], p["weight"], p["why"]] for p in plan],
                "date": timezone.localdate().isoformat()}

    def build(self, config, rng):
        tags = [p[0] for p in config["plan"]]
        weights = [p[1] for p in config["plan"]]
        return [make_for_skill(t, rng) for t in rng.choices(tags, weights=weights, k=300)]

    def variant(self, config):
        return "daily"

    def label(self, config):
        return "Daily set"


class Probability(Mode):
    def clean(self, data, user=None):
        tier = data.get("tier", "mixed")
        tier = tier if tier in ("mixed", "1", "2", "3") else "mixed"
        skill = data.get("skill") or ""
        skill = skill if skill.startswith("prob.") and skill in skillreg.SKILLS else ""
        return {"duration": 3600, "count": 10, "tier": tier, "skill": skill}

    def build(self, config, rng):
        from .generators import banks, probability
        tier = None if config["tier"] == "mixed" else int(config["tier"])
        if config.get("skill") and config["skill"] != "prob.classic":
            qs = [make_for_skill(config["skill"], rng) for _ in range(10)]
        else:
            bank = [q for q in banks.probability_items() if tier is None or q["tier"] == tier]
            rng.shuffle(bank)
            n_bank = 10 if config.get("skill") == "prob.classic" else 4
            qs = bank[:n_bank]
            tries = 0
            while len(qs) < 10 and tries < 500:
                tries += 1
                q = rng.choice(probability.GENERATORS)(rng)
                if (tier is None or q["tier"] <= tier) and q["prompt"] not in {x["prompt"] for x in qs}:
                    qs.append(q)
        qs.sort(key=lambda q: q["tier"])
        return qs

    def variant(self, config):
        return f"probability:{config['tier']}:{config.get('skill', '')}"

    def label(self, config):
        s = skillreg.get(config.get("skill") or "")
        tier = {"mixed": "mixed", "1": "tier 1", "2": "tier 2", "3": "tier 3"}.get(config.get("tier"), "")
        return f"Probability & EV · {s.name if s else tier}"


class Trading(Mode):
    def tags(self, config):
        return skillreg.in_categories(["trading"])

    def label(self, config):
        return "Trading maths"


class Fermi(Mode):
    def clean(self, data, user=None):
        return {"duration": 3600, "count": 6}

    def build(self, config, rng):
        from .generators import banks
        items = banks.fermi_items()
        rng.shuffle(items)
        return items[:6]

    def variant(self, config):
        return "fermi"

    def label(self, config):
        return "Fermi estimation"


class Puzzles(Mode):
    def clean(self, data, user=None):
        tier = data.get("tier", "mixed")
        return {"duration": 3600, "count": 6, "tier": tier if tier in ("mixed", "1", "2", "3") else "mixed"}

    def build(self, config, rng):
        from .generators import banks
        items = [q for q in banks.puzzle_items() if config["tier"] == "mixed" or q["tier"] == int(config["tier"])]
        rng.shuffle(items)
        items = items[:6]
        items.sort(key=lambda q: q["tier"])
        return items

    def variant(self, config):
        return f"puzzles:{config['tier']}"

    def label(self, config):
        return "Brainteasers" + ("" if config.get("tier") == "mixed" else f" · tier {config.get('tier')}")


class MarketMaking(Mode):
    def clean(self, data, user=None):
        try:
            dice = int(data.get("dice", 3))
        except (TypeError, ValueError):
            dice = 3
        return {"duration": 1800, "dice": dice if dice in (2, 3, 4) else 3}

    def build(self, config, rng):
        return []

    def meta(self, config, rng):
        from .mm import new_game
        return new_game(rng, config["dice"])

    def count(self, config):
        return config.get("dice")

    def variant(self, config):
        return f"mm:{config['dice']}"

    def label(self, config):
        return f"Market making · sum of {config.get('dice')} dice"


MODES = {
    "sprint": Sprint("sprint", "Speed Sprint", "Drill", "auto",
                     "Zetamac-style arithmetic. Moves on the moment your answer is right."),
    "fdp": FDP("fdp", "Fractions & %", "Drill", "auto",
               "Fractions ↔ decimals, x% of y, % change, reverse %, decimals and basis points.", inputmode="text"),
    "estimate": Estimate("estimate", "Estimation", "Drill", "auto",
                         "Big products, quotients and square roots. Anything within ±5% counts.", inputmode="decimal"),
    "test80": Test80("test80", "80-in-8", "Test", "mcq",
                     "80 multiple-choice mental-math questions in 8 minutes. No feedback until the end."),
    "sequences": Sequences("sequences", "Sequences", "Test", "enter",
                           "30 find-the-next-number questions in 6 minutes. Press Enter to answer."),
    "focus": Focus("focus", "Focused drill", "Drill", "auto", "One skill, two minutes.", inputmode="text"),
    "daily": Daily("daily", "Daily set", "Daily", "auto",
                   "Three minutes built from your weak skills, skills due for review and something new.", inputmode="text"),
    "probability": Probability("probability", "Probability & EV", "Problems", "solve",
                               "10 worked problems: dice, cards, counting, conditional probability, Bayes, expected value. Hints and full solutions.",
                               inputmode="text"),
    "trading": Trading("trading", "Trading maths", "Drill", "auto",
                       "Odds, Kelly sizing, average price and P&L, option payoffs, put–call parity, bet EV.", inputmode="text"),
    "fermi": Fermi("fermi", "Fermi estimation", "Problems", "solve",
                   "6 back-of-the-envelope estimates. Within a factor of 3 of the model answer counts.", inputmode="decimal"),
    "puzzles": Puzzles("puzzles", "Brainteasers", "Problems", "solve",
                       "6 classic interview puzzles with hints and worked solutions.", inputmode="text"),
    "mm": MarketMaking("mm", "Market making", "Game", "mm",
                       "Quote a bid and ask on the sum of hidden dice. A bot trades against you; one die is revealed each round."),
}


def get(key):
    return MODES.get(key)


def client_payload(mode, questions):
    """What the browser gets. Tests never receive the answers."""
    if mode.style == "mcq":
        return [{"p": q["prompt"], "o": q["options"]} for q in questions]
    if mode.style == "enter":
        return [{"p": q["prompt"]} for q in questions]
    if mode.style == "solve":
        return [{"p": q["prompt"], "a": float(q["answer"]), "t": float(q.get("tol", 0)), "s": q.get("scoring", "abs"),
                 "f": q.get("factor", 3), "h": q.get("hint", ""), "sol": q.get("solution", ""), "as": q["answer_str"]}
                for q in questions]
    if mode.style == "mm":
        return []
    return [{"p": q["prompt"], "a": float(q["answer"]), "t": float(q.get("tol", 0))} for q in questions]


def new_seed():
    return random.SystemRandom().randrange(1, 2**53)
