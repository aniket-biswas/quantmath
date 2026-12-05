import json
import random
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import analytics, mm, modes, techniques
from . import skills as skillreg
from .checking import error_for, is_correct
from .errors import FIXES as ERROR_FIXES
from .errors import LABELS as ERROR_LABELS
from .models import Attempt, DrillSession
from .recommender import daily_plan

MIN_HUMAN_MS = 200   # faster than this on a single correct answer is treated as not human


def home(request):
    if not request.user.is_authenticated:
        return render(request, "drills/landing.html")
    return render(request, "drills/home.html", {"d": analytics.dashboard(request.user)})


# ---------------------------------------------------------------- starting sessions

def _start(request, mode_key, config):
    spec = modes.get(mode_key)
    DrillSession.objects.filter(user=request.user, status=DrillSession.Status.ACTIVE).update(
        status=DrillSession.Status.ABANDONED
    )
    seed = modes.new_seed()
    rng = random.Random(seed)
    session = DrillSession.objects.create(
        user=request.user,
        mode=mode_key,
        config=config,
        variant=spec.variant(config),
        seed=seed,
        duration_s=config["duration"],
        questions=spec.build(config, rng),
        meta=spec.meta(config, rng),
    )
    return redirect("play", pk=session.pk)


@login_required
def mode_setup(request, mode="sprint"):
    spec = modes.get(mode)
    if not spec or mode in ("focus", "daily"):
        raise Http404
    if request.method == "POST":
        return _start(request, mode, spec.clean(request.POST, request.user))
    initial = spec.clean(request.GET, request.user) if request.GET else spec.clean({}, request.user)
    return render(request, "drills/setup.html", {
        "spec": spec, "initial": initial,
        "ops": [("add", "+", "Addition"), ("sub", "−", "Subtraction"), ("mul", "×", "Multiplication"), ("div", "÷", "Division")],
        "cats": [("fractions", "½", "Fractions"), ("decimals", "0.1", "Decimals"), ("percentages", "%", "Percentages"), ("finance", "bp", "Basis points")],
        "durations": modes.DRILL_DURATIONS,
        "tiers": [("mixed", "Mixed"), ("1", "Tier 1 · warm-up"), ("2", "Tier 2 · interview"), ("3", "Tier 3 · hard")],
        "focus_skill": skillreg.get(initial.get("skill", "")) if initial.get("skill") else None,
    })


@login_required
def focus(request, tag):
    skill = skillreg.get(tag)
    if not skill:
        raise Http404
    if skill.category in skillreg.SOLVE_CATEGORIES:
        return redirect(skill.drill_url)
    spec = modes.get("focus")
    if request.method == "POST":
        return _start(request, "focus", spec.clean({"skill": tag, "duration": request.POST.get("duration", 120)}))
    return render(request, "drills/setup.html", {
        "spec": spec, "skill": skill, "initial": {"duration": 120}, "durations": modes.DRILL_DURATIONS,
        "technique": techniques.first_for_skill(tag),
    })


@login_required
def daily(request):
    spec = modes.get("daily")
    if request.method == "POST":
        return _start(request, "daily", spec.clean({}, request.user))
    return render(request, "drills/setup.html", {"spec": spec, "plan": daily_plan(request.user), "initial": {"duration": 180}})


@login_required
@require_POST
def again(request, pk):
    old = get_object_or_404(DrillSession, pk=pk, user=request.user)
    spec = modes.get(old.mode)
    config = spec.clean({}, request.user) if old.mode == "daily" else old.config
    return _start(request, old.mode, config)


# ---------------------------------------------------------------- playing

@login_required
def play(request, pk):
    session = get_object_or_404(DrillSession, pk=pk, user=request.user)
    if session.status == DrillSession.Status.COMPLETED:
        return redirect("results", pk=pk)
    if session.status != DrillSession.Status.ACTIVE or timezone.now() - session.started_at > timedelta(minutes=15):
        session.status = DrillSession.Status.ABANDONED
        session.save(update_fields=["status"])
        return redirect("home")
    spec = session.mode_spec
    if spec.style == "mm":
        return render(request, "drills/mm.html", {"session": session, "spec": spec, "state": mm.public_state(session.meta)})
    return render(request, "drills/play.html", {
        "session": session, "spec": spec,
        "payload": modes.client_payload(spec, session.questions),
        "count": spec.count(session.config) or 0,
        "negative": spec.negative(session.config),
    })


@login_required
@require_POST
def submit(request, pk):
    session = get_object_or_404(DrillSession, pk=pk, user=request.user)
    if session.status != DrillSession.Status.ACTIVE:
        return JsonResponse({"redirect": reverse("results", args=[pk])})
    spec = session.mode_spec
    try:
        body = json.loads(request.body)
        raw = body["attempts"]
        assert isinstance(raw, list) and len(raw) <= len(session.questions)
    except (ValueError, KeyError, AssertionError):
        return HttpResponseBadRequest("bad payload")

    flags, rows, total_ms = [], [], 0
    for i, item in enumerate(raw):
        q = session.questions[i]
        given = str(item.get("given", ""))[:32].strip()
        if q.get("options") and given and given not in q["options"]:
            given = ""
        try:
            ms = max(0, min(int(item.get("ms", 0)), 600_000))
        except (TypeError, ValueError):
            ms = 0
        total_ms += ms
        ok = is_correct(given, q)
        if ok and ms < MIN_HUMAN_MS:
            flags.append("too_fast")
        skipped = (not given) or (spec.style == "auto" and bool(item.get("skipped")) and not ok)
        rows.append(Attempt(
            session=session,
            index=i,
            skill=q["skill"],
            op=q["op"],
            prompt=q["prompt"][:64],
            correct_answer=str(q.get("answer_str", q["answer"]))[:32],
            given_answer=given,
            is_correct=ok,
            skipped=skipped,
            time_ms=ms,
            error_type="" if ok else error_for(given, q),
            trick=q.get("trick", "")[:160],
            used_hint=bool(item.get("hint")),
        ))

    elapsed_ms = (timezone.now() - session.started_at).total_seconds() * 1000
    if total_ms > session.duration_s * 1000 + 3000:
        flags.append("over_time")
    if total_ms > elapsed_ms + 2000:
        flags.append("clock_mismatch")

    correct = sum(r.is_correct for r in rows)
    wrong = sum(1 for r in rows if not r.is_correct and r.given_answer)
    with transaction.atomic():
        Attempt.objects.bulk_create(rows)
        session.status = DrillSession.Status.COMPLETED
        session.completed_at = timezone.now()
        session.score = correct - (wrong if spec.negative(session.config) else 0)
        session.attempted = len(rows)
        session.accuracy = round(100 * correct / len(rows), 1) if rows else 0
        session.avg_time_ms = round(total_ms / len(rows)) if rows else 0
        session.flags = sorted(set(flags))
        session.is_valid = not flags
        session.save()
    return JsonResponse({"redirect": reverse("results", args=[pk])})


@login_required
@require_POST
def mm_quote(request, pk):
    """One round of the market-making game: validate the quote, let the bot trade, reveal a die."""
    session = get_object_or_404(DrillSession, pk=pk, user=request.user, mode="mm")
    if session.status != DrillSession.Status.ACTIVE:
        return JsonResponse({"redirect": reverse("results", args=[pk])})
    game = session.meta
    try:
        body = json.loads(request.body)
        bid, ask = float(body.get("bid")), float(body.get("ask"))
        ms = max(0, min(int(body.get("ms", 0)), 600_000))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Enter numbers for bid and ask."}, status=400)
    error = mm.validate_quote(game, bid, ask)
    if error:
        return JsonResponse({"error": error}, status=400)

    revealed_before = list(game["values"][:game["round"]])
    rec = mm.apply_quote(game, bid, ask)
    Attempt.objects.create(
        session=session, index=rec["round"] - 1, skill="mm.quote", op="mm",
        prompt=f"Sum of {game['dice']} dice, revealed {revealed_before or 'none'}"[:64],
        correct_answer=f"{rec['fair']:g}", given_answer=f"{bid:g} / {ask:g}",
        is_correct=rec["centred"], skipped=False, time_ms=ms,
        error_type="" if rec["centred"] else "off_center",
        trick=f"Fair value {rec['fair']:g} = revealed dice + 3.5 per unknown die",
    )
    response = {"record": rec, "message": mm.describe_trade(rec), "state": mm.public_state(game)}
    if game["done"]:
        rows = list(session.attempts.all())
        session.status = DrillSession.Status.COMPLETED
        session.completed_at = timezone.now()
        session.score = round(game["pnl"])
        session.attempted = len(rows)
        session.accuracy = game["centred_pct"]
        session.avg_time_ms = round(sum(r.time_ms for r in rows) / len(rows)) if rows else 0
        response["redirect"] = reverse("results", args=[pk])
    session.meta = game
    session.save()
    return JsonResponse(response)


@login_required
def results(request, pk):
    session = get_object_or_404(DrillSession, pk=pk, user=request.user, status=DrillSession.Status.COMPLETED)
    ctx = {"s": session, "r": analytics.session_summary(session)}
    if session.mode == "mm":
        ctx["game"] = session.meta
        ctx["lessons"] = mm.lessons(session.meta)
        ctx["trades"] = [{**h, "text": mm.describe_trade(h)} for h in session.meta.get("history", [])]
    return render(request, "drills/results.html", ctx)


# ---------------------------------------------------------------- stats, history, learn

@login_required
def stats(request):
    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30
    days = days if days in (7, 30, 90) else 30
    return render(request, "drills/stats.html", {"st": analytics.stats_page(request.user, days)})


@login_required
def history(request):
    qs = DrillSession.objects.filter(user=request.user, status=DrillSession.Status.COMPLETED)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(request, "drills/history.html", {"page": page})


def learn_index(request):
    weak_tags = set()
    if request.user.is_authenticated:
        weak_tags = {r["tag"] for r in analytics.skill_report(request.user)["weak"]}
    cards = []
    for t in techniques.TECHNIQUES:
        cards.append({"t": t, "recommended": bool(weak_tags.intersection(t.skills)),
                      "skill_names": [skillreg.get(s).name for s in t.skills]})
    cards.sort(key=lambda c: not c["recommended"])
    return render(request, "drills/learn_index.html", {"cards": cards, "has_weak": bool(weak_tags)})


def learn_detail(request, slug):
    t = techniques.BY_SLUG.get(slug)
    if not t:
        raise Http404
    fixes = [ERROR_LABELS[code] for code, (_, s) in ERROR_FIXES.items() if s == slug]
    return render(request, "drills/learn_detail.html", {
        "t": t, "skills": [skillreg.get(s) for s in t.skills], "fixes": fixes,
    })


# ---------------------------------------------------------------- Phase 5

def leaderboard(request):
    from . import leaderboards
    key = request.GET.get("board", "sprint")
    key = key if key in leaderboards.BY_KEY else "sprint"
    period = request.GET.get("period", "week")
    period = period if period in leaderboards.PERIODS else "week"
    board = leaderboards.BY_KEY[key]
    me = None
    if request.user.is_authenticated:
        rank, best = leaderboards.rank_of(request.user, key, period)
        me = {"rank": rank, "best": best, "public": request.user.public_profile}
    return render(request, "drills/leaderboard.html", {
        "boards": leaderboards.BOARDS, "board": board, "key": key,
        "periods": leaderboards.PERIODS, "period": period,
        "rows": leaderboards.rows(key, period), "me": me,
        "play_url": _board_play_url(key),
    })


def _board_play_url(key):
    return {
        "sprint": reverse("sprint_setup") + "?ops=add&ops=sub&ops=mul&ops=div&preset=standard&duration=120",
        "sprint-hard": reverse("sprint_setup") + "?ops=add&ops=sub&ops=mul&ops=div&preset=hard&duration=120",
        "test80": reverse("mode_setup", args=["test80"]),
        "sequences": reverse("mode_setup", args=["sequences"]),
        "fdp": reverse("mode_setup", args=["fdp"]),
        "estimate": reverse("mode_setup", args=["estimate"]),
        "trading": reverse("mode_setup", args=["trading"]),
        "mm": reverse("mode_setup", args=["mm"]),
    }[key]
