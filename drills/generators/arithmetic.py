"""
Arithmetic question generator (Speed Sprint).

Presets
- standard: Zetamac-style defaults. (2–100) + (2–100), subtraction is addition reversed,
  (2–12) × (2–100), division is multiplication reversed.
- hard: 3-digit add/sub, 2-digit × 2-digit, division by 2-digit numbers.

Each question is a plain dict so it can be stored as JSON on the session and sent to the browser.
"""
import random

from ..tricks import shortcut

OPS = ("add", "sub", "mul", "div")
SYMBOL = {"add": "+", "sub": "−", "mul": "×", "div": "÷"}
PRESETS = ("standard", "hard")


def _operands(op, preset, rng):
    if preset == "hard":
        if op in ("add", "sub"):
            a, b = rng.randint(100, 999), rng.randint(100, 999)
            skill = "add.3d" if op == "add" else "sub.3d"
        elif op == "mul":
            a, b = rng.randint(11, 99), rng.randint(11, 99)
            skill = "mul.2dx2d"
        else:
            a, b = rng.randint(11, 99), rng.randint(2, 99)  # divisor a, quotient b
            skill = "div.2d"
    else:
        if op in ("add", "sub"):
            a, b = rng.randint(2, 100), rng.randint(2, 100)
            skill = "add.2d" if op == "add" else "sub.2d"
        elif op == "mul":
            a, b = rng.randint(2, 12), rng.randint(2, 100)
            skill = "mul.tables"
        else:
            a, b = rng.randint(2, 12), rng.randint(2, 100)  # divisor a, quotient b
            skill = "div.tables"
    return a, b, skill


def make_question(op, preset, rng):
    a, b, skill = _operands(op, preset, rng)
    if op == "add":
        x, y, ans = a, b, a + b
    elif op == "sub":
        x, y, ans = a + b, b, a  # reverse of addition, never negative
    elif op == "mul":
        x, y = (a, b) if rng.random() < 0.5 else (b, a)
        ans = a * b
    else:
        x, y, ans = a * b, a, b  # dividend ÷ divisor = quotient
    return {
        "op": op,
        "a": x,
        "b": y,
        "prompt": f"{x} {SYMBOL[op]} {y}",
        "answer": ans,
        "answer_str": str(ans),
        "tol": 0,
        "skill": skill,
        "trick": shortcut(op, x, y),
    }


def generate_set(ops, preset="standard", count=300, seed=None):
    """A reproducible batch of questions: the same seed always gives the same set."""
    ops = [o for o in ops if o in OPS] or list(OPS)
    preset = preset if preset in PRESETS else "standard"
    rng = random.Random(seed)
    return [make_question(rng.choice(ops), preset, rng) for _ in range(count)]
