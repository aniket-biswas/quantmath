"""Number helpers shared by generators: exact decimal formatting and parsing typed answers."""
from decimal import Decimal
from fractions import Fraction


def fmt(x, max_dp=4):
    """Format a number without float noise: 434.0 → '434', 0.375 → '0.375', 2400000 → '2400000'."""
    if isinstance(x, Fraction):
        x = Decimal(x.numerator) / Decimal(x.denominator)
    d = Decimal(str(round(float(x), max_dp)))
    s = format(d.normalize(), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def commas(n):
    """2400000 → '2,400,000' for prompts (answers are always typed without commas)."""
    return f"{n:,}" if isinstance(n, int) else fmt(n)


def frac_str(f):
    f = Fraction(f)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def parse_num(s):
    """Parse a typed answer: '1,200', '0.375', '.5', '-20', '3/8', '12.5%'. Returns float or None."""
    if s is None:
        return None
    s = str(s).strip().replace(",", "").replace(" ", "").replace("−", "-").rstrip("%")
    if not s:
        return None
    try:
        if "/" in s:
            n, d = s.split("/", 1)
            return float(Fraction(int(n), int(d)))
        return float(s)
    except (ValueError, ZeroDivisionError):
        return None
