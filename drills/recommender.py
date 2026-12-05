"""
Daily set recommender.

Mix: 60% weak skills (the root concept gap first), 30% review (solid skills with the
lowest mastery, so they don't decay), 10% new (skills with little or no data, rotated
daily so you gradually cover everything). Empty buckets hand their share to the others.
"""
from django.utils import timezone

from . import skills as skillreg
from .analytics import skill_report

POOL = [t for t, s in skillreg.SKILLS.items()
        if s.category not in ("sequences",) and s.category not in skillreg.SOLVE_CATEGORIES]
STARTER = ["add.2d", "sub.2d", "mul.tables", "div.tables", "pct.of", "frac.to_dec"]
SHARES = {"weak": 0.6, "review": 0.3, "new": 0.1}


def daily_plan(user):
    rep = skill_report(user, 30)
    by_tag = {r["tag"]: r for r in rep["skills"]}

    # only skills that suit a timed, typed drill (worked problems have their own modes)
    weak = [r["tag"] for r in rep["weak"] if r["tag"] in POOL]
    gap = rep["gap"]["tag"] if rep["gap"] and rep["gap"]["tag"] in POOL else None
    if gap:
        weak = [gap] + [t for t in weak if t != gap]
    weak = weak[:3]
    review = [r["tag"] for r in rep["skills"] if r["enough"] and r["tag"] in POOL and r["tag"] not in weak][:3]
    thin = [t for t in POOL if t not in by_tag or not by_tag[t]["enough"]]
    if thin:
        k = timezone.localdate().toordinal() % len(thin)
        thin = (thin[k:] + thin[:k])
    new = [t for t in thin if t not in weak and t not in review][:3]

    if not weak and not review:
        return [{"tag": t, "name": skillreg.get(t).name, "weight": round(1 / len(STARTER), 3), "why": "starter"}
                for t in STARTER]

    buckets = {"weak": weak, "review": review, "new": new}
    total = sum(SHARES[b] for b, tags in buckets.items() if tags)
    plan = []
    for b, tags in buckets.items():
        if not tags:
            continue
        share = SHARES[b] / total
        # the first weak skill (the root gap if there is one) gets a double share
        parts = [2 if (b == "weak" and i == 0 and len(tags) > 1) else 1 for i in range(len(tags))]
        for tag, part in zip(tags, parts):
            why = "gap" if (b == "weak" and tag == gap) else b
            plan.append({"tag": tag, "name": skillreg.get(tag).name,
                         "weight": round(share * part / sum(parts), 3), "why": why})
    return plan
