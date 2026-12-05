"""
Error classifier.

Compares a wrong answer with the right one and guesses *why* it was wrong.
These labels feed the concept-gap analysis (e.g. many 'carry' errors → practise carrying).
"""

LABELS = {
    "skipped": "Skipped",
    "place_value": "Place-value slip (×10 off)",
    "carry": "Carry / borrow error",
    "transposition": "Digits swapped",
    "dropped_digit": "Dropped a digit",
    "wrong_op": "Used the wrong operation",
    "off_by_small": "Small slip (off by 1–2)",
    "fraction_rule": "Fraction rule slip",
    "estimate_off": "Estimate outside ±5%",
    "rule": "Wrong pattern",
    "sign": "Wrong sign",
    "off_magnitude": "Out by more than ×3",
    "wrong_answer": "Wrong answer",
    "off_center": "Fair value outside your market",
    "other": "Other",
}


# what to do about each error type, and the technique card that fixes it
FIXES = {
    "place_value": ("Estimate the size before you type, so a ×10 slip looks wrong straight away.", "sanity-checks"),
    "carry": ("Add left to right with a running total, so carries are never held separately.", "left-to-right"),
    "transposition": ("Say the answer silently before typing it. Swapped digits are a typing slip, not a maths one.", "sanity-checks"),
    "dropped_digit": ("Check the number of digits: 3-digit × 2-digit gives 4 or 5 digits.", "sanity-checks"),
    "wrong_op": ("Read the sign before the numbers. Speed comes from rhythm, not from skipping the operator.", ""),
    "off_by_small": ("Check the last digit before committing. It catches most off-by-one slips.", "sanity-checks"),
    "fraction_rule": ("Never add tops and bottoms: find a common denominator first.", "fraction-anchors"),
    "estimate_off": ("Round to 2 significant figures, not 1, and correct for the rounding direction.", "estimation"),
    "rule": ("Run the checklist in order: differences, ratios, second differences, alternating terms, squares/primes.", "sequence-playbook"),
    "sign": ("A fall is a negative change. Say 'up' or 'down' before computing.", "percent-tricks"),
    "off_magnitude": ("Write the chain of estimates out and check each link's power of 10.", "fermi-method"),
    "wrong_answer": ("Re-read the question, then pick a tool: count, complement, condition or expected value.", "probability-toolkit"),
    "off_center": ("Work out fair value before quoting, then put it in the middle of your bid and ask.", "market-making"),
}


def classify(given, answer, op=None, a=None, b=None):
    given = (given or "").strip()
    if not given:
        return "skipped"
    try:
        g = int(given)
    except ValueError:
        return "other"
    ans = int(answer)
    if g == ans:
        return ""
    if ans and (g * 10 == ans or g == ans * 10 or g * 100 == ans or g == ans * 100):
        return "place_value"
    if a is not None and b is not None:
        alt = {"add": a * b, "mul": a + b, "sub": a + b, "div": a - b}.get(op)
        if alt is not None and g == alt:
            return "wrong_op"
    diff = abs(g - ans)
    if diff in (10, 100, 1000):
        return "carry"
    if len(str(g)) == len(str(ans)) and sorted(str(g)) == sorted(str(ans)):
        return "transposition"
    sa = str(ans)
    if len(str(g)) == len(sa) - 1 and any(sa[:i] + sa[i + 1:] == str(g) for i in range(len(sa))):
        return "dropped_digit"
    if diff <= 2:
        return "off_by_small"
    return "other"
