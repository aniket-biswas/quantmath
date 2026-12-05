"""Server-side answer checking. The browser's verdict is never trusted."""
import math

from .errors import classify
from .generators.numfmt import parse_num


def is_correct(given, q):
    given = (given or "").strip()
    if q.get("options"):
        return given == q["answer_str"]
    v = parse_num(given)
    if v is None:
        return False
    if q.get("scoring") == "log":  # Fermi: within a factor of q["factor"]
        return v > 0 and abs(math.log10(v / float(q["answer"]))) <= math.log10(q.get("factor", 3)) + 1e-12
    return abs(v - float(q["answer"])) <= float(q.get("tol", 0)) + 1e-9


def error_for(given, q):
    """Label a wrong answer. Multiple choice uses the label of the distractor that was picked."""
    given = (given or "").strip()
    if not given:
        return "skipped"
    if q.get("options"):
        try:
            return q["option_errors"][q["options"].index(given)] or "other"
        except (ValueError, IndexError, KeyError):
            return "other"
    op = q.get("op")
    if op in ("add", "sub", "mul", "div"):
        return classify(given, q["answer"], op, q.get("a"), q.get("b"))
    if op == "est":
        return "estimate_off"
    if op == "seq":
        return "rule"
    if op == "fermi":
        return "off_magnitude"
    v, a = parse_num(given), float(q["answer"])
    if v is None:
        return "other"
    if a and any(abs(v * k - a) < 1e-6 or abs(v - a * k) < 1e-6 for k in (10, 100)):
        return "place_value"
    if a and abs(v + a) < 1e-9:
        return "sign"
    if abs(v - a) <= max(abs(a) * 0.02, 0.011):
        return "off_by_small"
    return "wrong_answer" if op in ("prob", "puzzle") else "other"
