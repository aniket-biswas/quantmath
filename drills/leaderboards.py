"""
Leaderboards: best valid score per user for fixed, comparable settings.

Only completed runs with no cheat flags count (DrillSession.is_valid), and only users who
leave "public profile" switched on appear.
"""
from datetime import timedelta

from django.db.models import Count, Max
from django.utils import timezone

from accounts.models import public_name_from_values

from .models import DrillSession

BOARDS = [
    ("sprint", "Speed Sprint", "standard · all ops · 120s", "sprint:add,sub,mul,div:standard:120"),
    ("sprint-hard", "Speed Sprint", "hard · all ops · 120s", "sprint:add,sub,mul,div:hard:120"),
    ("test80", "80-in-8", "negative marking", "test80:neg"),
    ("sequences", "Sequences", "30 questions · 6 min", "sequences"),
    ("fdp", "Fractions & %", "all topics · 120s", "fdp:decimals,finance,fractions,percentages:120"),
    ("estimate", "Estimation", "120s", "estimate:120"),
    ("trading", "Trading maths", "120s", "trading:120"),
    ("mm", "Market making", "sum of 3 dice · P&L", "mm:3"),
]
BY_KEY = {b[0]: b for b in BOARDS}
PERIODS = {"today": "Today", "week": "This week", "all": "All time"}


def _base(variant, period):
    qs = DrillSession.objects.filter(
        variant=variant, status=DrillSession.Status.COMPLETED, is_valid=True,
        user__is_active=True, user__public_profile=True,
    )
    now = timezone.now()
    if period == "today":
        qs = qs.filter(started_at__date=now.date())
    elif period == "week":
        qs = qs.filter(started_at__gte=now - timedelta(days=7))
    return qs


def rows(key, period="week", limit=50):
    variant = BY_KEY[key][3]
    out = list(
        _base(variant, period).values("user__username", "user__first_name", "user__last_name", "user__show_real_name")
        .annotate(best=Max("score"), runs=Count("id"))
        .order_by("-best", "user__username")[:limit]
    )
    for r in out:
        r["name"] = public_name_from_values(r["user__username"], r["user__first_name"], r["user__last_name"],
                                            r["user__show_real_name"])
    return out


def rank_of(user, key, period="week"):
    """(rank, best) for this user, or (None, None) if they have no valid run in the period."""
    variant = BY_KEY[key][3]
    qs = _base(variant, period)
    best = qs.filter(user=user).aggregate(b=Max("score"))["b"]
    if best is None:
        return None, None
    better = qs.values("user").annotate(b=Max("score")).filter(b__gt=best).count()
    return better + 1, best
