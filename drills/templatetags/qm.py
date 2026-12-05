from django import template

register = template.Library()


@register.filter
def secs(ms):
    """1234 → '1.2s'"""
    try:
        return f"{int(ms) / 1000:.1f}s"
    except (TypeError, ValueError):
        return "—"


@register.filter
def signed(value):
    """4.2 → '+4.2', -1 → '−1'"""
    if value is None:
        return ""
    return f"+{value}" if value >= 0 else f"−{abs(value)}"


@register.filter
def absval(value):
    try:
        return abs(value)
    except TypeError:
        return value
