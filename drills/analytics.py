"""
Performance analytics: session summaries, per-skill mastery, weak areas and concept gaps.

Mastery (0–100) for a skill = accuracy × speed factor, where
speed factor = min(1, target_ms / median_ms). A skill is *weak* when it has enough
attempts (MIN_ATTEMPTS) and mastery below WEAK_BELOW. The *concept gap* is found by
walking the prerequisite graph in skills.py down to the deepest weak prerequisite.
"""
from collections import Counter, defaultdict
from datetime import timedelta
from statistics import median

from django.utils import timezone

from . import skills as skillreg
from . import techniques
from .errors import LABELS as ERROR_LABELS
from .models import Attempt, DrillSession

MIN_ATTEMPTS = 8
WEAK_BELOW = 70


def _mastery(accuracy, median_ms, target_ms):
    speed = min(1.0, target_ms / median_ms) if median_ms else 0
    return round(100 * accuracy * speed)


def _same_kind(qs, session):
    return qs.filter(mode=session.mode, variant=session.variant)


def session_summary(session):
    attempts = list(session.attempts.all())

    # breakdown by operation category
    by_cat = defaultdict(list)
    for a in attempts:
        cat = skillreg.get(a.skill).category if skillreg.get(a.skill) else a.op
        by_cat[cat].append(a)
    rows = []
    for cat, (sym, name) in skillreg.CATEGORY_LABELS.items():
        items = by_cat.get(cat)
        if not items:
            continue
        rows.append({
            "sym": sym,
            "name": name,
            "count": len(items),
            "correct": sum(i.is_correct for i in items),
            "avg_ms": round(sum(i.time_ms for i in items) / len(items)),
        })
    slowest = max((r["avg_ms"] for r in rows), default=1) or 1
    for r in rows:
        r["bar"] = round(100 * r["avg_ms"] / slowest)
        r["is_slowest"] = r["avg_ms"] == slowest and len(rows) > 1

    # review list: wrong/skipped first, then slow ones (time > 1.5 × target)
    wrong = [a for a in attempts if not a.is_correct]
    slow = sorted(
        (a for a in attempts if a.is_correct and skillreg.get(a.skill)
         and a.time_ms > 1.5 * skillreg.get(a.skill).target_ms),
        key=lambda a: -a.time_ms,
    )
    review = []
    spec = session.mode_spec
    chosen = attempts if spec and spec.style == "solve" else (wrong + slow)[:12]
    for a in chosen:
        full = session.questions[a.index].get("prompt", a.prompt) if a.index < len(session.questions) else a.prompt
        review.append({
            "prompt": full,
            "answer": a.correct_answer,
            "given": a.given_answer,
            "tag": (("solved with hint" if a.used_hint else "solved") if a.is_correct and spec and spec.style == "solve"
                    else f"{a.time_ms / 1000:.1f}s slow" if a.is_correct
                    else "skipped" if a.skipped and a.error_type in ("skipped", "other", "rule", "estimate_off")
                    else ERROR_LABELS.get(a.error_type, "wrong")),
            "kind": "wrong" if not a.is_correct else ("ok" if spec and spec.style == "solve" else "slow"),
            "trick": a.trick,
            "technique": techniques.first_for_skill(a.skill),
            "solution": session.questions[a.index].get("solution", "") if a.index < len(session.questions) else "",
            "hint": a.used_hint,
        })

    # score history for the same kind of sprint
    history_qs = _same_kind(
        DrillSession.objects.filter(user=session.user, status=DrillSession.Status.COMPLETED), session
    ).order_by("-started_at")[:20]
    history = list(reversed(history_qs))
    previous = [s.score for s in history if s.pk != session.pk]
    last10 = previous[-10:]
    times = [a.time_ms for a in attempts]
    count = session.question_count

    return {
        "attempts": attempts,
        "breakdown": rows,
        "review": review,
        "history_labels": [s.started_at.strftime("%d %b") for s in history],
        "history_scores": [s.score for s in history],
        "avg_last10": round(sum(last10) / len(last10), 1) if last10 else None,
        "delta_vs_avg": round(session.score - sum(last10) / len(last10), 1) if last10 else None,
        "prev_best": max(previous) if previous else None,
        "is_best": bool(previous) and session.score > max(previous),
        "fastest": min(attempts, key=lambda a: a.time_ms) if attempts else None,
        "skipped": sum(a.skipped for a in attempts),
        "wrong": sum(1 for a in attempts if not a.is_correct and a.given_answer and not a.skipped),
        "correct": sum(a.is_correct for a in attempts),
        "unanswered": max(0, count - len(attempts)) if count else None,
        "count": count,
        "is_test": bool(count),
        "hints": sum(a.used_hint for a in attempts),
        "median_ms": round(median(times)) if times else 0,
    }


def skill_report(user, days=30):
    """Per-skill stats over the last `days` days, plus weak skills and the root concept gap."""
    since = timezone.now() - timedelta(days=days)
    rows = Attempt.objects.filter(
        session__user=user, session__status=DrillSession.Status.COMPLETED, session__started_at__gte=since
    ).values_list("skill", "is_correct", "time_ms", "error_type")

    grouped = defaultdict(list)
    for skill, ok, ms, err in rows:
        grouped[skill].append((ok, ms, err))

    report = []
    for tag, items in grouped.items():
        skill = skillreg.get(tag)
        if not skill:
            continue
        n = len(items)
        acc = sum(ok for ok, _, _ in items) / n
        correct_times = [ms for ok, ms, _ in items if ok] or [ms for _, ms, _ in items]
        med = median(correct_times)
        errors = Counter(err for ok, _, err in items if not ok and err and err != "skipped")
        report.append({
            "tag": tag,
            "name": skill.name,
            "n": n,
            "accuracy": round(acc * 100, 1),
            "median_ms": round(med),
            "target_ms": skill.target_ms,
            "mastery": _mastery(acc, med, skill.target_ms),
            "top_error": ERROR_LABELS.get(errors.most_common(1)[0][0]) if errors else "",
            "enough": n >= MIN_ATTEMPTS,
        })
    report.sort(key=lambda r: r["mastery"])

    weak = [r for r in report if r["enough"] and r["mastery"] < WEAK_BELOW]
    weak_tags = {r["tag"] for r in weak}
    weakest = weak[0] if weak else None
    gap = None
    if weakest:
        root = skillreg.root_gap(weakest["tag"], weak_tags)
        if root != weakest["tag"]:
            gap = next(r for r in report if r["tag"] == root)
    return {"skills": report, "weak": weak, "weakest": weakest, "gap": gap}


def dashboard(user):
    done = DrillSession.objects.filter(user=user, mode="sprint", status=DrillSession.Status.COMPLETED)
    all_done = DrillSession.objects.filter(user=user, status=DrillSession.Status.COMPLETED)
    now = timezone.now()

    def accuracy_between(start, end):
        qs = Attempt.objects.filter(session__in=all_done, session__started_at__gte=start, session__started_at__lt=end)
        n = qs.count()
        return round(100 * qs.filter(is_correct=True).count() / n, 1) if n else None

    acc7 = accuracy_between(now - timedelta(days=7), now)
    acc_prev = accuracy_between(now - timedelta(days=14), now - timedelta(days=7))
    best_std = done.filter(config__preset="standard").order_by("-score").first()
    best_hard = done.filter(config__preset="hard").order_by("-score").first()
    week_best = done.filter(started_at__gte=now - timedelta(days=7)).order_by("-score").first()

    # simple streak: consecutive days (ending today or yesterday) with a completed session
    days = sorted({timezone.localdate(s.started_at) for s in all_done.only("started_at")}, reverse=True)
    streak, cursor = 0, timezone.localdate(now)
    if days and days[0] < cursor:
        cursor -= timedelta(days=1)
    for d in days:
        if d == cursor:
            streak += 1
            cursor -= timedelta(days=1)
        elif d < cursor:
            break

    spark = list(done.filter(config__preset="standard").order_by("-started_at").values_list("score", flat=True)[:12])[::-1]
    spark_points = ""
    if len(spark) > 1:
        lo, hi = min(spark), max(spark)
        span = (hi - lo) or 1
        step = 120 / (len(spark) - 1)
        spark_points = " ".join(f"{i * step:.0f},{30 - 26 * (v - lo) / span:.0f}" for i, v in enumerate(spark))

    bests = {}
    for mode in ("sprint", "fdp", "estimate", "test80", "sequences", "daily", "probability", "trading", "fermi", "puzzles", "mm"):
        top = all_done.filter(mode=mode).order_by("-score").first()
        bests[mode] = top.score if top else None
    report = skill_report(user)
    focus = report["gap"] or report["weakest"]
    return {
        "focus_drill_url": skillreg.get(focus["tag"]).drill_url if focus else None,
        "focus_technique": techniques.first_for_skill(focus["tag"]) if focus else None,
        "best_std": best_std.score if best_std else None,
        "best_hard": best_hard.score if best_hard else None,
        "week_best": week_best.score if week_best else None,
        "acc7": acc7,
        "acc_delta": round(acc7 - acc_prev, 1) if acc7 is not None and acc_prev is not None else None,
        "bests": bests,
        "total_answered": Attempt.objects.filter(session__in=all_done).count(),
        "sessions": all_done.count(),
        "recent": all_done[:6],
        "streak": streak,
        "spark_points": spark_points,
        **report,
    }


# ---------------------------------------------------------------- Phase 2: stats page

def _median_or_none(values):
    return median(values) if values else None


def stats_page(user, days=30):
    """Everything the Stats page shows: trends, error patterns, fatigue, concept map, suggestions."""
    from . import techniques
    from .errors import FIXES

    now = timezone.now()
    since = now - timedelta(days=days)
    recent_cut = now - timedelta(days=7)
    base = skill_report(user, days)

    sessions = list(DrillSession.objects.filter(
        user=user, status=DrillSession.Status.COMPLETED, started_at__gte=since
    ).order_by("started_at"))

    # daily series: correct answers per minute (normalises 60/120/180 s sprints) and accuracy
    by_day = defaultdict(lambda: {"correct": 0, "minutes": 0.0, "attempted": 0})
    for s in sessions:
        d = by_day[timezone.localdate(s.started_at)]
        d["correct"] += s.score
        d["minutes"] += s.duration_s / 60
        d["attempted"] += s.attempted
    days_sorted = sorted(by_day)
    daily = {
        "labels": [d.strftime("%d %b") for d in days_sorted],
        "cpm": [round(by_day[d]["correct"] / by_day[d]["minutes"], 1) for d in days_sorted],
        "acc": [round(100 * by_day[d]["correct"] / by_day[d]["attempted"], 1) if by_day[d]["attempted"] else None
                for d in days_sorted],
    }

    rows = list(Attempt.objects.filter(session__in=sessions).values_list(
        "skill", "is_correct", "time_ms", "session__started_at", "index", "session_id", "error_type", "skipped"))
    total = len(rows)
    overall_acc = round(100 * sum(r[1] for r in rows) / total, 1) if total else None

    # per-skill speed trend: median (correct answers) last 7 days vs the 23 days before
    recent, older = defaultdict(list), defaultdict(list)
    for skill, ok, ms, created, *_ in rows:
        if ok:
            (recent if created >= recent_cut else older)[skill].append(ms)
    for r in base["skills"]:
        a, b = _median_or_none(recent[r["tag"]]), _median_or_none(older[r["tag"]])
        r["trend_pct"] = round(100 * (a - b) / b) if a and b and len(recent[r["tag"]]) >= 5 and len(older[r["tag"]]) >= 5 else None
        r["techniques"] = techniques.for_skill(r["tag"])
        r["drill_url"] = skillreg.get(r["tag"]).drill_url

    # error patterns (skips with nothing typed are not mistakes, so they're counted separately)
    errs = Counter(r[6] for r in rows if not r[1] and r[6] and r[6] != "skipped")
    n_err = sum(errs.values())
    error_rows = []
    for code, count in errs.most_common():
        fix, slug = FIXES.get(code, ("", ""))
        error_rows.append({
            "code": code, "label": ERROR_LABELS.get(code, code), "count": count,
            "pct": round(100 * count / n_err), "fix": fix, "technique": techniques.BY_SLUG.get(slug),
        })
    skips = sum(1 for r in rows if not r[1] and r[6] == "skipped")

    # fatigue: first half vs second half of each sprint
    per_session = defaultdict(list)
    for skill, ok, ms, created, index, sid, *_ in rows:
        per_session[sid].append((index, ok, ms))
    first, second = [], []
    for items in per_session.values():
        if len(items) < 10:
            continue
        half = len(items) / 2
        for index, ok, ms in items:
            (first if index < half else second).append((ok, ms))
    fatigue = None
    if len(first) >= 40 and len(second) >= 40:
        f_ms = sum(ms for _, ms in first) / len(first)
        s_ms = sum(ms for _, ms in second) / len(second)
        fatigue = {
            "first_ms": round(f_ms), "second_ms": round(s_ms),
            "slowdown_pct": round(100 * (s_ms - f_ms) / f_ms),
            "first_acc": round(100 * sum(ok for ok, _ in first) / len(first), 1),
            "second_acc": round(100 * sum(ok for ok, _ in second) / len(second), 1),
        }

    # concept map: every skill, grouped by category, with its prerequisites and mastery
    by_tag = {r["tag"]: r for r in base["skills"]}
    weak_tags = {r["tag"] for r in base["weak"]}
    concept_map = []
    for cat, (sym, label) in skillreg.CATEGORY_LABELS.items():
        nodes = []
        for sk in skillreg.SKILLS.values():
            if sk.category != cat:
                continue
            r = by_tag.get(sk.tag)
            nodes.append({
                "name": sk.name, "tag": sk.tag, "drill_url": sk.drill_url,
                "mastery": r["mastery"] if r and r["enough"] else None,
                "state": "weak" if sk.tag in weak_tags else ("ok" if r and r["enough"] else "none"),
                "prereqs": [skillreg.get(p).name for p in sk.prereqs],
            })
        concept_map.append({"sym": sym, "label": label, "nodes": nodes})

    chart = [r for r in base["skills"] if r["enough"]]
    skill_chart = {
        "labels": [r["name"] for r in chart],
        "median": [round(r["median_ms"] / 1000, 2) for r in chart],
        "target": [round(r["target_ms"] / 1000, 2) for r in chart],
    }

    suggestions = build_suggestions(base, error_rows, fatigue, overall_acc, total)
    return {
        **base, "daily": daily, "errors": error_rows, "skips": skips, "fatigue": fatigue,
        "concept_map": concept_map, "skill_chart": skill_chart, "suggestions": suggestions,
        "overall_acc": overall_acc, "total": total, "sessions": len(sessions), "days": days,
    }


def build_suggestions(base, error_rows, fatigue, overall_acc, total):
    """Rule-based coaching: each rule looks at the numbers and, if it fires, adds one concrete action."""
    from . import techniques

    out = []
    if total < 30:
        return [{"kind": "info", "title": "Not enough data yet",
                 "body": "Finish three sprints and QuantMath will analyse your speed, accuracy and mistakes.",
                 "links": [("Start a sprint", reverse_lazy_setup())]}]

    gap, weakest = base["gap"], base["weakest"]
    if gap:
        g = skillreg.get(gap["tag"])
        out.append({"kind": "gap", "title": f"Fix the foundation: {gap['name']}",
                    "body": f"{weakest['name']} is weak, and it builds on {gap['name']}, which is also weak "
                            f"(mastery {gap['mastery']}). Drill the foundation first: it lifts both.",
                    "links": [("Drill " + gap["name"], g.drill_url)]})

    for r in base["weak"][:3]:
        if gap and r["tag"] == gap["tag"]:
            continue
        t = techniques.first_for_skill(r["tag"])
        slower = round(100 * (r["median_ms"] - r["target_ms"]) / r["target_ms"])
        detail = f"{r['median_ms'] / 1000:.1f}s median vs {r['target_ms'] / 1000:.1f}s target"
        detail += f" ({slower}% slower)" if slower > 0 else ""
        detail += f", {r['accuracy']}% accuracy."
        links = [("Drill it", skillreg.get(r["tag"]).drill_url)]
        if t:
            detail += f" Try: {t.title.lower()}. {t.summary}"
            links.insert(0, (t.title, _learn_url(t.slug)))
        out.append({"kind": "weak", "title": r["name"], "body": detail, "links": links})

    if error_rows:
        top = error_rows[0]
        if top["count"] >= 3 and top["pct"] >= 25 and top["fix"]:
            links = [(top["technique"].title, _learn_url(top["technique"].slug))] if top["technique"] else []
            out.append({"kind": "error", "title": f"Most common mistake: {top['label'].lower()} ({top['pct']}%)",
                        "body": top["fix"], "links": links})

    if overall_acc is not None and total >= 50:
        if overall_acc < 92:
            out.append({"kind": "pace", "title": f"Accuracy {overall_acc}%: slow down a touch",
                        "body": "In tests with negative marking a wrong answer costs more than a skipped one. "
                                "Aim for 95%+ accuracy first, then build speed.",
                        "links": []})
        elif overall_acc >= 98 and any(r["enough"] and r["median_ms"] > r["target_ms"] for r in base["skills"]):
            out.append({"kind": "pace", "title": f"Accuracy {overall_acc}%: push the pace",
                        "body": "You almost never miss, so you can afford to take more risk on speed. "
                                "Type your first instinct and let the auto-check catch you.",
                        "links": []})

    if fatigue and fatigue["slowdown_pct"] >= 15:
        out.append({"kind": "stamina", "title": f"You slow down {fatigue['slowdown_pct']}% in the second half",
                    "body": "Real tests run 8–10 minutes. Add a 180-second sprint twice a week to build stamina.",
                    "links": [("180s sprint", f"{reverse_lazy_setup()}?duration=180")]})

    faster = [r for r in base["skills"] if r.get("trend_pct") is not None and r["trend_pct"] <= -10]
    if faster:
        best = min(faster, key=lambda r: r["trend_pct"])
        out.append({"kind": "good", "title": f"{best['name']} is {abs(best['trend_pct'])}% faster this week",
                    "body": "Whatever you changed is working. Keep the daily reps going.", "links": []})

    if not out:
        out.append({"kind": "good", "title": "No weak spots right now",
                    "body": "Every skill with enough data is above 70 mastery. Switch to the hard preset to keep improving.",
                    "links": [("Hard preset", f"{reverse_lazy_setup()}?preset=hard")]})
    return out[:6]


def reverse_lazy_setup():
    from django.urls import reverse
    return reverse("sprint_setup")


def _learn_url(slug):
    from django.urls import reverse
    return reverse("learn_detail", args=[slug])


# ---------------------------------------------------------------- Phase 5: public profile

def public_profile_stats(user):
    from . import leaderboards

    done = DrillSession.objects.filter(user=user, status=DrillSession.Status.COMPLETED)
    days = sorted({timezone.localdate(s.started_at) for s in done.only("started_at")}, reverse=True)
    streak, cursor = 0, timezone.localdate()
    if days and days[0] < cursor:
        cursor -= timedelta(days=1)
    for d in days:
        if d == cursor:
            streak += 1
            cursor -= timedelta(days=1)
        elif d < cursor:
            break
    boards = []
    for key, name, detail, variant in leaderboards.BOARDS:
        best = done.filter(variant=variant, is_valid=True).order_by("-score").first()
        rank, _ = leaderboards.rank_of(user, key, "all") if user.public_profile else (None, None)
        boards.append({"key": key, "name": name, "detail": detail, "best": best.score if best else None, "rank": rank})
    return {
        "sessions": done.count(),
        "answered": Attempt.objects.filter(session__in=done).count(),
        "streak": streak,
        "active_days": len(days),
        "boards": boards,
        "recent": done.order_by("-started_at")[:8],
    }
