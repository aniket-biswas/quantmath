"""Run with:  python manage.py test"""
import html
import os
import json
from datetime import timedelta
import random

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .errors import classify
from .generators.arithmetic import generate_set
from .models import DrillSession
from .tricks import shortcut


class GeneratorTests(TestCase):
    def test_answers_are_correct(self):
        for preset in ("standard", "hard"):
            for q in generate_set(["add", "sub", "mul", "div"], preset, 2000, seed=7):
                a, b, ans = q["a"], q["b"], q["answer"]
                expected = {"add": a + b, "sub": a - b, "mul": a * b, "div": a // b}[q["op"]]
                self.assertEqual(ans, expected, q)
                self.assertGreaterEqual(ans, 0)
                if q["op"] == "div":
                    self.assertEqual(a % b, 0)

    def test_same_seed_same_set(self):
        self.assertEqual(generate_set(["mul"], "hard", 50, 42), generate_set(["mul"], "hard", 50, 42))


class TrickTests(TestCase):
    def test_tricks_never_crash(self):
        rng = random.Random(1)
        for _ in range(5000):
            a, b = rng.randint(2, 999), rng.randint(2, 99)
            for op in ("add", "sub", "mul"):
                shortcut(op, a, b)
            shortcut("div", a * b, b)

    def test_known_tricks(self):
        self.assertIn("6 × 7 = 42 | 3 × 7 = 21", shortcut("mul", 63, 67))
        self.assertIn("4800 ÷ 4", shortcut("mul", 25, 48))
        self.assertIn("halve both: 72 ÷ 8", shortcut("div", 144, 16))
        self.assertIn("(50 − 3) × 36 = 1800 − 108", shortcut("mul", 47, 36))


class ClassifierTests(TestCase):
    def test_labels(self):
        self.assertEqual(classify("", 12), "skipped")
        self.assertEqual(classify("169", 1690), "place_value")
        self.assertEqual(classify("169", 1692), "dropped_digit")
        self.assertEqual(classify("1682", 1692), "carry")
        self.assertEqual(classify("1629", 1692), "transposition")
        self.assertEqual(classify("83", 1692, "mul", 47, 36), "wrong_op")
        self.assertEqual(classify("1693", 1692), "off_by_small")


class FlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("trader", "t@example.com", "pass-12345-word")
        self.client.force_login(self.user)

    def _start(self):
        r = self.client.post(reverse("sprint_setup"), {"ops": ["add", "mul", "div"], "preset": "standard", "duration": 60})
        self.assertEqual(r.status_code, 302)
        return DrillSession.objects.get(user=self.user, status="active")

    def test_full_sprint(self):
        s = self._start()
        self.assertEqual(self.client.get(reverse("play", args=[s.pk])).status_code, 200)
        attempts = []
        for i, q in enumerate(s.questions[:30]):
            if i % 10 == 9:
                attempts.append({"given": "1", "ms": 4000, "skipped": True})
            else:
                attempts.append({"given": str(q["answer"]), "ms": 900 + i * 10, "skipped": False})
        # pretend the sprint started a minute ago
        DrillSession.objects.filter(pk=s.pk).update(started_at=s.started_at - timedelta(seconds=60))
        r = self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": attempts}), content_type="application/json")
        self.assertEqual(r.status_code, 200)
        s.refresh_from_db()
        self.assertEqual(s.status, "completed")
        self.assertEqual(s.score, 27)
        self.assertEqual(s.attempted, 30)
        self.assertTrue(s.is_valid, s.flags)
        page = self.client.get(reverse("results", args=[s.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Missed")
        home = self.client.get(reverse("home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "Recent sessions")

    def test_cheating_is_flagged(self):
        s = self._start()
        attempts = [{"given": str(q["answer"]), "ms": 50} for q in s.questions[:200]]
        self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": attempts}), content_type="application/json")
        s.refresh_from_db()
        self.assertFalse(s.is_valid)
        self.assertIn("too_fast", s.flags)

    def test_cannot_submit_twice(self):
        s = self._start()
        body = json.dumps({"attempts": [{"given": str(s.questions[0]["answer"]), "ms": 1000}]})
        self.client.post(reverse("submit", args=[s.pk]), body, content_type="application/json")
        self.client.post(reverse("submit", args=[s.pk]), body, content_type="application/json")
        self.assertEqual(s.attempts.count(), 1)

    def test_other_users_cannot_see_results(self):
        s = self._start()
        other = User.objects.create_user("other", "o@example.com", "pass-12345-word")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("play", args=[s.pk])).status_code, 404)

    def test_landing_and_signup(self):
        self.client.logout()
        self.assertContains(self.client.get(reverse("home")), "Create a free account")
        r = self.client.post(reverse("account_signup"), {"username": "newbie", "email": "n@example.com",
                                                         "first_name": "Nia", "last_name": "Ray",
                                                         "password1": "Str0ng-pass-word", "password2": "Str0ng-pass-word"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "/welcome/")
        u = User.objects.get(username="newbie")
        self.assertEqual((u.first_name, u.last_name), ("Nia", "Ray"))


# ---------------------------------------------------------------- Phase 2

from . import analytics, techniques  # noqa: E402
from . import skills as skillreg  # noqa: E402


class TechniqueTests(TestCase):
    def test_every_example_is_correct(self):
        for t in techniques.TECHNIQUES:
            for ex in t.examples:
                if ex.expr.endswith("?") and not ex.calc:
                    continue  # sequences are checked by SequenceExampleTests
                expr = ex.calc or ex.expr.replace("×", "*").replace("÷", "/").replace("−", "-")
                value = eval(expr)
                if ex.approx:
                    self.assertAlmostEqual(value, ex.answer, delta=abs(ex.answer) * 0.05, msg=f"{t.slug}: {ex.expr}")
                else:
                    self.assertAlmostEqual(value, ex.answer, places=9, msg=f"{t.slug}: {ex.expr}")

    def test_every_skill_has_a_technique_and_valid_tags(self):
        for tag in skillreg.SKILLS:
            self.assertTrue(techniques.for_skill(tag), tag)
        for t in techniques.TECHNIQUES:
            for tag in t.skills:
                self.assertIn(tag, skillreg.SKILLS, t.slug)


class Phase2PageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("p2", "p2@example.com", "pass-12345-word")
        self.client.force_login(self.user)

    def _sprint(self, slow_div=False, wrong_every=0):
        self.client.post(reverse("sprint_setup"), {"ops": ["add", "mul", "div"], "preset": "standard", "duration": 120})
        s = DrillSession.objects.get(user=self.user, status="active")
        att = []
        for i, q in enumerate(s.questions[:60]):
            ms = 6000 if (slow_div and q["op"] == "div") else 1000 + i * 15
            if wrong_every and i % wrong_every == 0:
                att.append({"given": str(q["answer"] + 10), "ms": ms, "skipped": True})
            else:
                att.append({"given": str(q["answer"]), "ms": ms})
        DrillSession.objects.filter(pk=s.pk).update(started_at=s.started_at - timedelta(seconds=200))
        self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": att}), content_type="application/json")
        return s

    def test_empty_stats_page(self):
        r = self.client.get(reverse("stats"))
        self.assertContains(r, "Not enough data yet")

    def test_stats_with_weak_division(self):
        for _ in range(3):
            self._sprint(slow_div=True, wrong_every=7)
        st = analytics.stats_page(self.user)
        self.assertEqual(st["weakest"]["tag"], "div.tables")
        self.assertTrue(any(s["kind"] == "weak" and "Division" in s["title"] for s in st["suggestions"]))
        self.assertEqual(st["errors"][0]["code"], "carry")
        self.assertIsNotNone(st["fatigue"])
        r = self.client.get(reverse("stats") + "?days=7")
        self.assertContains(r, "What to work on")
        self.assertContains(r, "Concept map")
        home = self.client.get(reverse("home"))
        self.assertContains(home, "/focus/div.tables/")

    def test_learn_and_history(self):
        self._sprint()
        self.assertContains(self.client.get(reverse("learn")), "Learn the shortcuts")
        for t in techniques.TECHNIQUES:
            self.assertContains(self.client.get(reverse("learn_detail", args=[t.slug])), html.escape(t.title))
        self.assertEqual(self.client.get(reverse("learn_detail", args=["nope"])).status_code, 404)
        self.assertContains(self.client.get(reverse("history")), "Speed Sprint")

    def test_drill_link_opens_focus_drill(self):
        r = self.client.get(skillreg.get("mul.2dx2d").drill_url)
        self.assertContains(r, "2-digit × 2-digit")
        r = self.client.post(skillreg.get("mul.2dx2d").drill_url, {"duration": 60})
        s = DrillSession.objects.get(user=self.user, status="active")
        self.assertEqual(s.mode, "focus")
        self.assertTrue(all(q["skill"] == "mul.2dx2d" for q in s.questions))


# ---------------------------------------------------------------- Phase 3

from fractions import Fraction  # noqa: E402

from . import modes  # noqa: E402
from .checking import error_for, is_correct  # noqa: E402
from .generators import all_tags, make_for_skill  # noqa: E402
from .generators.mcq import to_mcq  # noqa: E402
from .recommender import daily_plan  # noqa: E402


def _evaluable(prompt):
    p = prompt.replace("≈ ", "").replace(",", "").replace("×", "*").replace("÷", "/").replace("−", "-")
    if p.startswith("√"):
        return f"({p[1:]})**0.5"
    return p


class Phase3GeneratorTests(TestCase):
    def test_every_skill_generates_self_consistent_questions(self):
        rng = random.Random(11)
        for tag in all_tags():
            self.assertIn(tag, skillreg.SKILLS)
            for _ in range(300):
                q = make_for_skill(tag, rng)
                self.assertEqual(q["skill"], tag)
                typed = str(q["answer"]) if q.get("solution") else q["answer_str"]  # worked problems show "a/b ≈ x"
                self.assertTrue(is_correct(typed, q), q)
                self.assertFalse(is_correct("", q))

    def test_answers_match_the_prompt(self):
        rng = random.Random(3)
        evaluable = ["add.2d", "add.3d", "sub.2d", "sub.3d", "mul.tables", "mul.2dx2d", "div.tables", "div.2d",
                     "dec.mul", "dec.div", "frac.add", "est.mul", "est.div", "est.sqrt"]
        for tag in evaluable:
            for _ in range(300):
                q = make_for_skill(tag, rng)
                value = eval(_evaluable(q["prompt"]))
                self.assertLessEqual(abs(value - q["answer"]), q["tol"] + 1e-9, q)

    def test_fraction_and_percentage_maths(self):
        rng = random.Random(4)
        for _ in range(300):
            q = make_for_skill("frac.to_dec", rng)
            n, d = map(int, q["prompt"].split(" ")[0].split("/"))
            self.assertLessEqual(abs(n / d - q["answer"]), max(q["tol"], 1e-9) + 1e-9)
            q = make_for_skill("pct.change", rng)
            old, new = map(int, q["prompt"].split(":")[0].split(" → "))
            self.assertAlmostEqual(100 * (new - old) / old, q["answer"])
            q = make_for_skill("pct.reverse", rng)
            pct = int(q["prompt"].split("%")[0].split()[-1])
            final = int(q["prompt"].split("it is ")[1].split(".")[0].replace(",", ""))
            mult = 1 + pct / 100 if "rise" in q["prompt"] else 1 - pct / 100
            self.assertAlmostEqual(q["answer"] * mult, final)

    def test_sequence_rules(self):
        rng = random.Random(8)
        for _ in range(300):
            q = make_for_skill("seq.arith", rng)
            t = [int(x) for x in q["prompt"].replace(", ?", "").split(", ")]
            self.assertEqual(q["answer"] - t[-1], t[1] - t[0])
            q = make_for_skill("seq.fib", rng)
            t = [int(x) for x in q["prompt"].replace(", ?", "").split(", ")]
            self.assertEqual(q["answer"], t[-1] + t[-2])

    def test_estimates_accept_five_percent(self):
        q = make_for_skill("est.mul", random.Random(1))
        self.assertTrue(is_correct(str(q["answer"] * 1.049), q))
        self.assertFalse(is_correct(str(q["answer"] * 1.06), q))

    def test_mcq_options(self):
        rng = random.Random(2)
        for tag in Test80Mix():
            for _ in range(60):
                q = to_mcq(make_for_skill(tag, rng), rng)
                self.assertEqual(len(q["options"]), 4, q)
                self.assertEqual(len(set(q["options"])), 4, q)
                self.assertEqual(q["options"].count(q["answer_str"]), 1, q)
                for opt in q["options"]:
                    if opt != q["answer_str"]:
                        self.assertFalse(is_correct(opt, q))
                        self.assertNotEqual(error_for(opt, q), "")
                if "fraction" in q:  # no wrong option may equal the true value
                    true = Fraction(*q["fraction"])
                    for opt in q["options"]:
                        if opt != q["answer_str"]:
                            self.assertNotEqual(Fraction(opt), true)


def Test80Mix():
    return list(modes.MODES["test80"].MIX)


class Phase3ModeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("p3", "p3@example.com", "pass-12345-word")
        self.client.force_login(self.user)

    def _start(self, url, data=None):
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.post(url, data or {})
        self.assertEqual(r.status_code, 302)
        s = DrillSession.objects.get(user=self.user, status="active")
        self.assertEqual(self.client.get(reverse("play", args=[s.pk])).status_code, 200)
        return s

    def _submit(self, s, attempts):
        DrillSession.objects.filter(pk=s.pk).update(started_at=s.started_at - timedelta(seconds=s.duration_s))
        r = self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": attempts}), content_type="application/json")
        self.assertEqual(r.status_code, 200)
        s.refresh_from_db()
        self.assertEqual(self.client.get(reverse("results", args=[s.pk])).status_code, 200)
        return s

    def test_test80_negative_marking_and_hidden_answers(self):
        s = self._start(reverse("mode_setup", args=["test80"]), {"negative": "on"})
        self.assertEqual(len(s.questions), 80)
        payload = modes.client_payload(s.mode_spec, s.questions)
        self.assertNotIn("a", payload[0])
        att = []
        for i, q in enumerate(s.questions[:20]):
            if i < 10:
                att.append({"given": q["answer_str"], "ms": 3000})
            elif i < 15:
                att.append({"given": next(o for o in q["options"] if o != q["answer_str"]), "ms": 3000})
            else:
                att.append({"given": "", "ms": 2000})
        s = self._submit(s, att)
        self.assertEqual(s.score, 5)  # 10 right − 5 wrong
        self.assertContains(self.client.get(reverse("results", args=[s.pk])), "Test complete")

    def test_test80_without_negative_marking(self):
        s = self._start(reverse("mode_setup", args=["test80"]), {"negative": "off"})
        att = [{"given": next(o for o in q["options"] if o != q["answer_str"]), "ms": 3000} for q in s.questions[:4]]
        s = self._submit(s, att)
        self.assertEqual(s.score, 0)

    def test_sequences_counts_wrong_answers(self):
        s = self._start(reverse("mode_setup", args=["sequences"]))
        self.assertEqual(len(s.questions), 30)
        att = [{"given": q["answer_str"], "ms": 8000} for q in s.questions[:6]] + [{"given": "99999", "ms": 8000}]
        s = self._submit(s, att)
        self.assertEqual(s.score, 6)
        self.assertEqual(s.attempts.get(index=6).error_type, "rule")

    def test_fdp_and_estimate_drills(self):
        s = self._start(reverse("mode_setup", args=["fdp"]), {"cats": ["percentages", "finance"], "duration": 60})
        self.assertTrue(all(skillreg.get(q["skill"]).category in ("percentages", "finance") for q in s.questions))
        s = self._submit(s, [{"given": q["answer_str"], "ms": 2500} for q in s.questions[:12]])
        self.assertEqual(s.score, 12)
        s = self._start(reverse("mode_setup", args=["estimate"]), {"duration": 60})
        att = [{"given": str(round(q["answer"] * 1.03, 2)), "ms": 4000} for q in s.questions[:8]]
        s = self._submit(s, att)
        self.assertEqual(s.score, 8)

    def test_daily_plan_and_again(self):
        plan = daily_plan(self.user)
        self.assertEqual({p["why"] for p in plan}, {"starter"})
        s = self._start(reverse("daily"))
        s = self._submit(s, [{"given": q["answer_str"], "ms": 2000} for q in s.questions[:20]])
        r = self.client.post(reverse("again", args=[s.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(DrillSession.objects.filter(user=self.user, mode="daily").count(), 2)

    def test_daily_plan_targets_weak_skills(self):
        self.client.post(reverse("sprint_setup"), {"ops": ["div"], "preset": "standard", "duration": 120})
        s = DrillSession.objects.get(user=self.user, status="active")
        att = [{"given": str(q["answer"]), "ms": 7000} for q in s.questions[:15]]
        self._submit(s, att)
        plan = daily_plan(self.user)
        self.assertEqual(plan[0]["tag"], "div.tables")
        self.assertIn(plan[0]["why"], ("weak", "gap"))
        self.assertAlmostEqual(sum(p["weight"] for p in plan), 1, places=2)

    def test_home_lists_new_modes(self):
        r = self.client.get(reverse("home"))
        for text in ("Daily set", "Fractions &amp; %", "Estimation", "80-in-8", "Sequences"):
            self.assertContains(r, text)


# ---------------------------------------------------------------- Phase 4

import itertools  # noqa: E402
import math  # noqa: E402

from . import mm  # noqa: E402
from .generators import banks, probability, trading  # noqa: E402


class Phase4BankTests(TestCase):
    """Re-derive every hand-written answer independently (exact enumeration or simulation)."""

    def test_probability_bank_answers(self):
        ans = {key: Fraction(a) if not isinstance(a, Fraction) else a for key, _, _, a, _, _ in banks.PROBABILITY}
        dice = range(1, 7)
        # re-roll game: keep first roll if > 3.5
        self.assertEqual(ans["reroll"], sum(Fraction(max(a, Fraction(7, 2)), 1) for a in dice) / 6)
        self.assertEqual(ans["six4"], 1 - Fraction(5, 6) ** 4)
        self.assertEqual(ans["twoaces"], Fraction(4, 52) * Fraction(3, 51))
        self.assertEqual(ans["bayes1"], Fraction(99, 99 + 495))
        self.assertEqual(ans["maxdice"], Fraction(sum(max(a, b) for a in dice for b in dice), 36))
        self.assertEqual(ans["coupon"], sum(Fraction(6, 6 - k) for k in range(6)))
        self.assertEqual(ans["three10"], Fraction(sum(1 for t in itertools.product(dice, repeat=3) if sum(t) == 10), 216))
        self.assertEqual(ans["samecolour"], Fraction(math.comb(3, 2) + math.comb(2, 2), math.comb(5, 2)))
        pairs = [(a, b) for a in dice for b in dice if 6 in (a, b)]
        self.assertEqual(ans["given6"], Fraction(1, len(pairs)))
        self.assertEqual(ans["capped"], sum(Fraction(1, 2 ** (h + 1)) * 2 ** h for h in range(10)) + Fraction(1024, 1024))
        self.assertEqual(ans["firstace"], Fraction(48, 5) + 1)
        # simulation checks for the recursive / continuous ones
        rng = random.Random(0)
        n = 200_000

        def flips_until(pattern):
            seq = ""
            while not seq.endswith(pattern):
                seq += rng.choice("HT")
            return len(seq)
        self.assertAlmostEqual(sum(flips_until("HH") for _ in range(n // 4)) / (n // 4), 6, delta=0.15)
        self.assertAlmostEqual(sum(flips_until("HT") for _ in range(n // 4)) / (n // 4), 4, delta=0.1)
        self.assertAlmostEqual(sum(min(rng.random(), rng.random()) for _ in range(n)) / n, 1 / 3, delta=0.01)

        def ruin():
            m = 3
            while 0 < m < 10:
                m += rng.choice((1, -1))
            return m == 10
        self.assertAlmostEqual(sum(ruin() for _ in range(n // 4)) / (n // 4), 0.3, delta=0.01)
        self.assertEqual(ans["ruin"], Fraction(3, 10))
        self.assertEqual(ans["envelopes"], 1)

    def test_puzzle_answers(self):
        ans = {key: Fraction(a) if not isinstance(a, Fraction) else a for key, _, _, a, _, _ in banks.PUZZLES}
        self.assertEqual(ans["batball"], Fraction(1, 20))
        self.assertEqual(ans["handshakes"], math.comb(12, 2))
        self.assertEqual(ans["clock"], abs(Fraction(90) - (90 + Fraction(15, 2))))
        z, k = 0, 5
        while k <= 100:
            z += 100 // k
            k *= 5
        self.assertEqual(ans["zeros"], z)
        self.assertEqual(ans["lockers"], sum(1 for i in range(1, 101) if sum(1 for d in range(1, i + 1) if i % d == 0) % 2))
        self.assertEqual(ans["chess"], sum((9 - k) ** 2 for k in range(1, 9)))
        self.assertEqual(ans["eggs"], next(d for d in range(1, 100) if d * (d + 1) // 2 >= 100))
        pos, day = 0, 0
        while True:
            day += 1
            pos += 3
            if pos >= 20:
                break
            pos -= 2
        self.assertEqual(ans["snail"], day)
        self.assertEqual(ans["ants"], Fraction(2, 8))
        self.assertEqual(ans["gauss"], sum(range(1, 201)))
        self.assertEqual(ans["coins12"], next(w for w in range(1, 6) if 3 ** w >= 12))
        p, n = 1.0, 0
        while p > 0.5:
            n += 1
            p *= (365 - n + 1) / 365
        self.assertEqual(ans["birthday"], n)
        digits, page = 0, 0
        while digits < 192:
            page += 1
            digits += len(str(page))
        self.assertEqual(ans["pages"], page)
        rng = random.Random(1)
        trials = 200_000
        tri = 0
        for _ in range(trials):
            a, b = sorted((rng.random(), rng.random()))
            tri += max(a, b - a, 1 - b) < 0.5
        self.assertAlmostEqual(tri / trials, float(ans["stick"]), delta=0.01)
        wins = 0
        for _ in range(trials // 4):
            car, pick = rng.randrange(3), 0
            wins += car != pick
        self.assertAlmostEqual(wins / (trials // 4), float(ans["monty"]), delta=0.01)
        self.assertEqual(ans["boys"], Fraction(1, 3))
        self.assertEqual(ans["ropes"], 45)
        self.assertEqual(ans["socks"], 3)
        self.assertEqual(ans["lily"], 47)
        self.assertEqual(ans["horses"], 7)

    def test_fermi_models_match_their_own_arithmetic(self):
        ans = {key: a for key, _, _, a, _, _ in banks.FERMI}
        self.assertEqual(ans["seconds"], 60 * 60 * 24 * 365)
        self.assertEqual(ans["pool"], 50 * 25 * 2 * 1000)
        self.assertEqual(ans["heart"], 70 * 60 * 24 * 365 * 80)
        self.assertEqual(ans["sleep"], 8 * 365 * 30)
        self.assertEqual(ans["breaths"], 15 * 1440)
        self.assertAlmostEqual(ans["walk"], 7000 * 0.75 * 365 / 1000, delta=1)
        self.assertAlmostEqual(ans["births"], 8e9 * 0.017 / 365, delta=1)
        self.assertAlmostEqual(ans["tyre"], 100_000 / (math.pi * 0.65), delta=1000)

    def test_fermi_scoring_is_within_factor_three(self):
        q = banks.fermi_items()[0]
        self.assertTrue(is_correct(str(q["answer"] * 2.9), q))
        self.assertTrue(is_correct(str(q["answer"] / 2.9), q))
        self.assertFalse(is_correct(str(q["answer"] * 3.2), q))
        self.assertFalse(is_correct("-5", q))
        self.assertEqual(error_for(str(q["answer"] * 10), q), "off_magnitude")


class Phase4GeneratorTests(TestCase):
    def test_probability_generators_by_enumeration(self):
        rng = random.Random(5)
        for _ in range(200):
            q = probability.dice_sum(rng)
            s = int(q["prompt"].split("sum is ")[1].rstrip("?"))
            exact = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s) / 36
            self.assertAlmostEqual(q["answer"], exact)
            q = probability.conditional(rng)
            t = int(q["prompt"].split("at least ")[1].split(".")[0])
            space = [(a, b) for a in range(1, 7) for b in range(1, 7) if a + b >= t]
            self.assertAlmostEqual(q["answer"], sum(a == b for a, b in space) / len(space))
            q = probability.coins_exact(rng)
            n = int(q["prompt"].split("flipped ")[1].split(" ")[0])
            k = int(q["prompt"].split("exactly ")[1].split(" ")[0])
            self.assertAlmostEqual(q["answer"], math.comb(n, k) / 2 ** n)
        for gen in probability.GENERATORS:
            for _ in range(100):
                q = gen(rng)
                self.assertTrue(is_correct(str(q["answer"]), q), q)
                if "/" in q["answer_str"]:
                    self.assertTrue(is_correct(q["answer_str"].split(" ")[0], q), q)
                self.assertTrue(q["solution"] and q["hint"])

    def test_trading_generators(self):
        rng = random.Random(6)
        for _ in range(300):
            q = trading.kelly(rng)
            self.assertGreater(q["answer"], 0)
            q = trading.option_payoff(rng)
            p = q["prompt"]
            k = int(p.split("K = ")[1].split(",")[0].split(" ")[0])
            s = int(p.split("expiry ")[1].split(".")[0])
            prem = int(p.split("premium ")[1].split(",")[0]) if "premium" in p else 0
            intrinsic = max(0, s - k) if "call" in p else max(0, k - s)
            expect = intrinsic - prem if p.startswith("Long") else prem - intrinsic
            self.assertEqual(q["answer"], expect, p)
            q = trading.parity(rng)
            nums = [int(x) for x in q["prompt"].replace(",", " ").replace(".", " ").split() if x.isdigit()]
            first, k, s = nums[0], nums[1], nums[2]
            if "Put price" in q["prompt"]:
                self.assertEqual(q["answer"], first - s + k)
            else:
                self.assertEqual(q["answer"], first + s - k)
            self.assertGreater(q["answer"], 0)


class MarketMakingTests(TestCase):
    def test_game_settles_correctly(self):
        rng = random.Random(3)
        for _ in range(200):
            g = mm.new_game(rng, 3)
            while not g["done"]:
                fair = mm.fair_value(g)
                w = mm.max_width(g)
                self.assertIsNone(mm.validate_quote(g, fair - w / 2, fair + w / 2))
                mm.apply_quote(g, fair - w / 2, fair + w / 2)
            total = sum(g["values"])
            cash = 0
            for h in g["history"]:
                if h["trade"] == "bot_buys":
                    cash += h["price"] * h["size"]
                elif h["trade"] == "bot_sells":
                    cash -= h["price"] * h["size"]
            self.assertAlmostEqual(g["pnl"], cash + g["position"] * total, places=6)
            self.assertAlmostEqual(g["pnl"], sum(h.get("trade_pnl", 0) for h in g["history"]), places=6)
            self.assertEqual(g["centred_pct"], 100)

    def test_quote_validation(self):
        g = mm.new_game(random.Random(1), 3)
        self.assertIsNotNone(mm.validate_quote(g, 11, 10))
        self.assertIsNotNone(mm.validate_quote(g, 8, 13))     # wider than 4
        self.assertIsNone(mm.validate_quote(g, 9, 12))

    def test_full_game_through_the_api(self):
        user = User.objects.create_user("mm", "mm@example.com", "pass-12345-word")
        self.client.force_login(user)
        self.client.post(reverse("mode_setup", args=["mm"]), {"dice": 3})
        s = DrillSession.objects.get(user=user, status="active")
        self.assertContains(self.client.get(reverse("play", args=[s.pk])), "Your market")
        bad = self.client.post(reverse("mm_quote", args=[s.pk]), json.dumps({"bid": 5, "ask": 15}), content_type="application/json")
        self.assertEqual(bad.status_code, 400)
        for _ in range(3):
            s.refresh_from_db()
            fair = mm.fair_value(s.meta)
            r = self.client.post(reverse("mm_quote", args=[s.pk]), json.dumps({"bid": fair - 1, "ask": fair + 1, "ms": 4000}),
                                 content_type="application/json")
            self.assertEqual(r.status_code, 200)
        s.refresh_from_db()
        self.assertEqual(s.status, "completed")
        self.assertEqual(s.attempts.count(), 3)
        self.assertEqual(s.score, round(s.meta["pnl"]))
        page = self.client.get(reverse("results", args=[s.pk]))
        self.assertContains(page, "Round by round")
        self.assertContains(page, "Lessons")


class Phase4ModeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("p4", "p4@example.com", "pass-12345-word")
        self.client.force_login(self.user)

    def _run(self, mode, data=None, answer=True):
        url = reverse("mode_setup", args=[mode])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, data or {})
        s = DrillSession.objects.get(user=self.user, status="active")
        self.assertContains(self.client.get(reverse("play", args=[s.pk])), "Check")
        att = [{"given": str(q["answer"]) if answer else "", "ms": 30000, "hint": i == 0} for i, q in enumerate(s.questions)]
        DrillSession.objects.filter(pk=s.pk).update(started_at=s.started_at - timedelta(seconds=600))
        self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": att}), content_type="application/json")
        s.refresh_from_db()
        page = self.client.get(reverse("results", args=[s.pk]))
        self.assertContains(page, "Problems &amp; solutions")
        return s

    def test_probability_set(self):
        s = self._run("probability", {"tier": "mixed"})
        self.assertEqual(len(s.questions), 10)
        self.assertEqual(s.score, 10)
        self.assertTrue(s.attempts.get(index=0).used_hint)
        self.assertEqual(len({q["prompt"] for q in s.questions}), 10)

    def test_probability_focus_and_tiers(self):
        s = self._run("probability", {"tier": "mixed", "skill": "prob.bayes"})
        self.assertTrue(all(q["skill"] == "prob.bayes" for q in s.questions))
        self.client.post(reverse("mode_setup", args=["probability"]), {"tier": "3"})
        s = DrillSession.objects.get(user=self.user, status="active")
        self.assertTrue(all(q["tier"] <= 3 for q in s.questions))

    def test_fermi_and_puzzles(self):
        s = self._run("fermi")
        self.assertEqual(s.score, 6)
        s = self._run("puzzles", {"tier": "mixed"}, answer=False)
        self.assertEqual(s.score, 0)

    def test_trading_drill(self):
        self.client.post(reverse("mode_setup", args=["trading"]), {"duration": 60})
        s = DrillSession.objects.get(user=self.user, status="active")
        att = [{"given": q["answer_str"], "ms": 5000} for q in s.questions[:10]]
        DrillSession.objects.filter(pk=s.pk).update(started_at=s.started_at - timedelta(seconds=60))
        self.client.post(reverse("submit", args=[s.pk]), json.dumps({"attempts": att}), content_type="application/json")
        s.refresh_from_db()
        self.assertEqual(s.score, 10)

    def test_solve_skills_route_to_their_modes(self):
        r = self.client.get(reverse("focus", args=["prob.cards"]))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/drill/probability/?skill=prob.cards", r["Location"])
        self.assertIn("/drill/mm/", skillreg.get("mm.quote").drill_url)

    def test_daily_plan_never_includes_worked_problems(self):
        from .recommender import POOL
        self.assertFalse([t for t in POOL if skillreg.get(t).category in skillreg.SOLVE_CATEGORIES])


# ---------------------------------------------------------------- Phase 5

import subprocess  # noqa: E402
import sys  # noqa: E402
from unittest import mock  # noqa: E402

from django.core import mail  # noqa: E402
from django.test import override_settings  # noqa: E402

from accounts.email_backends import HttpApiEmailBackend  # noqa: E402

from . import leaderboards  # noqa: E402


def _session(user, variant, score, valid=True, days_ago=0, mode="sprint"):
    s = DrillSession.objects.create(user=user, mode=mode, config={"ops": ["add", "sub", "mul", "div"], "preset": "standard", "duration": 120},
                                    variant=variant, seed=1, status="completed", score=score, is_valid=valid, duration_s=120)
    DrillSession.objects.filter(pk=s.pk).update(started_at=timezone.now() - timedelta(days=days_ago))
    return s


class LeaderboardTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alice", "a@example.com", "pass-12345-word")
        self.b = User.objects.create_user("bob", "b@example.com", "pass-12345-word")
        self.c = User.objects.create_user("carol", "c@example.com", "pass-12345-word", public_profile=False)
        v = leaderboards.BY_KEY["sprint"][3]
        _session(self.a, v, 50)
        _session(self.a, v, 61, days_ago=3)
        _session(self.b, v, 55)
        _session(self.b, v, 99, valid=False)          # flagged run: excluded
        _session(self.c, v, 80)                       # private user: excluded
        _session(self.b, v, 70, days_ago=30)          # outside this week

    def test_rows_and_ranks(self):
        week = leaderboards.rows("sprint", "week")
        self.assertEqual([(r["user__username"], r["best"]) for r in week], [("alice", 61), ("bob", 55)])
        alltime = leaderboards.rows("sprint", "all")
        self.assertEqual(alltime[0]["user__username"], "bob")
        self.assertEqual(alltime[0]["best"], 70)
        today = leaderboards.rows("sprint", "today")
        self.assertEqual([r["user__username"] for r in today], ["bob", "alice"])
        self.assertEqual(leaderboards.rank_of(self.b, "sprint", "week"), (2, 55))
        self.assertEqual(leaderboards.rank_of(self.c, "sprint", "week"), (None, None))

    def test_leaderboard_page(self):
        r = self.client.get(reverse("leaderboard") + "?board=sprint&period=week")
        self.assertContains(r, "alice")
        self.assertNotContains(r, "carol")
        self.client.force_login(self.c)
        r = self.client.get(reverse("leaderboard"))
        self.assertContains(r, "hidden from leaderboards")

    def test_board_variants_match_mode_variants(self):
        sprint = modes.MODES["sprint"]
        self.assertEqual(sprint.variant(sprint.clean({"ops": ["add", "sub", "mul", "div"], "preset": "standard", "duration": 120})),
                         leaderboards.BY_KEY["sprint"][3])
        fdp = modes.MODES["fdp"]
        self.assertEqual(fdp.variant(fdp.clean({"duration": 120})), leaderboards.BY_KEY["fdp"][3])
        self.assertEqual(modes.MODES["test80"].variant(modes.MODES["test80"].clean({"negative": "on"})), leaderboards.BY_KEY["test80"][3])
        self.assertEqual(modes.MODES["mm"].variant(modes.MODES["mm"].clean({"dice": 3})), leaderboards.BY_KEY["mm"][3])
        for key in leaderboards.BY_KEY:
            self.assertEqual(self.client.get(reverse("leaderboard") + f"?board={key}").status_code, 200)


class ProfileAndSettingsTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("dana", "d@example.com", "pass-12345-word")
        self.other = User.objects.create_user("eve", "e@example.com", "pass-12345-word")
        _session(self.u, leaderboards.BY_KEY["sprint"][3], 42)

    def test_public_and_private_profiles(self):
        r = self.client.get(reverse("profile", args=["dana"]))
        self.assertContains(r, "Personal bests")
        self.assertContains(r, "42")
        self.u.public_profile = False
        self.u.save()
        self.assertEqual(self.client.get(reverse("profile", args=["dana"])).status_code, 404)
        self.client.force_login(self.u)
        self.assertContains(self.client.get(reverse("profile", args=["dana"])), "private profile")

    def test_settings_toggle_and_delete(self):
        self.client.force_login(self.u)
        self.assertContains(self.client.get(reverse("settings")), "Delete account")
        self.client.post(reverse("settings"), {"first_name": "Dana"})   # public_profile unchecked → private
        self.u.refresh_from_db()
        self.assertFalse(self.u.public_profile)
        self.assertEqual(self.u.first_name, "Dana")
        bad = self.client.post(reverse("delete_account"), {"confirm": "wrong"})
        self.assertEqual(bad.status_code, 400)
        self.client.post(reverse("delete_account"), {"confirm": "dana"})
        self.assertFalse(User.objects.filter(username="dana").exists())
        self.assertFalse(DrillSession.objects.filter(user_id=self.u.pk).exists())


class AuthPagesTests(TestCase):
    def test_allauth_pages_render_in_site_layout(self):
        for name in ("account_login", "account_signup", "account_reset_password"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertContains(r, "QUANT<b>MATH</b>", html=False)
            self.assertContains(r, 'class="auth card allauth"')

    def test_login_with_email_or_username(self):
        User.objects.create_user("frank", "f@example.com", "pass-12345-word")
        r = self.client.post(reverse("account_login"), {"login": "f@example.com", "password": "pass-12345-word"})
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        r = self.client.post(reverse("account_login"), {"login": "frank", "password": "pass-12345-word"})
        self.assertEqual(r.status_code, 302)

    def test_password_reset_sends_email(self):
        User.objects.create_user("gina", "g@example.com", "pass-12345-word")
        self.client.post(reverse("account_reset_password"), {"email": "g@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/accounts/password/reset/key/", mail.outbox[0].body)

    def test_privacy_and_404(self):
        self.assertContains(self.client.get(reverse("privacy")), "What QuantMath stores")
        self.assertEqual(self.client.get("/no-such-page/").status_code, 404)


class EmailBackendTests(TestCase):
    @override_settings(EMAIL_API="brevo", EMAIL_API_KEY="k", DEFAULT_FROM_EMAIL="QuantMath <qm@example.com>")
    def test_brevo_payload(self):
        captured = {}

        class Resp:
            status = 201
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def fake_urlopen(req, timeout=0):
            captured["url"], captured["headers"], captured["body"] = req.full_url, dict(req.header_items()), json.loads(req.data)
            return Resp()
        with mock.patch("accounts.email_backends.urllib.request.urlopen", fake_urlopen):
            msg = mail.EmailMessage("Reset", "Line one\n\nhttps://x/reset", "QuantMath <qm@example.com>", ["to@example.com"])
            self.assertEqual(HttpApiEmailBackend().send_messages([msg]), 1)
        self.assertEqual(captured["url"], "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(captured["headers"]["Api-key"], "k")
        self.assertEqual(captured["body"]["sender"], {"email": "qm@example.com", "name": "QuantMath"})
        self.assertEqual(captured["body"]["to"], [{"email": "to@example.com"}])
        self.assertIn("https://x/reset", captured["body"]["htmlContent"])

    @override_settings(EMAIL_API="resend", EMAIL_API_KEY="re_k")
    def test_resend_payload(self):
        backend = HttpApiEmailBackend()
        msg = mail.EmailMessage("Hi", "Body", "QuantMath <qm@example.com>", ["to@example.com"])
        url, headers, body = backend._payload(msg)
        self.assertEqual(url, "https://api.resend.com/emails")
        self.assertEqual(headers["Authorization"], "Bearer re_k")
        self.assertEqual(body["to"], ["to@example.com"])


class ProductionSettingsTests(TestCase):
    def _run(self, env):
        code = "import django,os;os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings');django.setup();from django.conf import settings as s;print(s.DEBUG, s.SESSION_COOKIE_SECURE, sorted(s.ALLOWED_HOSTS))"
        full = {**os.environ, **env}
        full.pop("DEBUG", None) if "DEBUG" not in env else None
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=full,
                              cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_production_requires_secret_key(self):
        r = self._run({"DEBUG": "False", "SECRET_KEY": ""})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SECRET_KEY must be set", r.stderr)

    def test_production_settings(self):
        r = self._run({"DEBUG": "False", "SECRET_KEY": "x" * 50, "RENDER_EXTERNAL_HOSTNAME": "quantmath.onrender.com"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("False True", r.stdout)
        self.assertIn("quantmath.onrender.com", r.stdout)


# ---------------------------------------------------------------- names & profile details

class NameAndProfileTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("ani2026", "ani@example.com", "pass-12345-word")

    def test_display_rules(self):
        self.assertEqual(self.u.display_name, "ani2026")
        self.assertTrue(self.u.needs_profile)
        self.u.first_name, self.u.last_name = "Aniket", "Biswas"
        self.assertEqual(self.u.display_name, "Aniket Biswas")
        self.assertEqual(self.u.public_name, "Aniket Biswas")
        self.u.show_real_name = False
        self.assertEqual(self.u.public_name, "ani2026")
        self.assertEqual(self.u.display_name, "Aniket Biswas")   # you always see your own name

    def test_home_prompts_for_name_then_shows_it(self):
        self.client.force_login(self.u)
        home = self.client.get(reverse("home"))
        self.assertContains(home, "Complete profile")
        r = self.client.post(reverse("welcome"), {"first_name": "Aniket", "last_name": "Biswas", "target_role": "trader",
                                                  "organisation": "MIT Manipal", "graduation_year": 2027,
                                                  "country": "India", "show_real_name": "on"})
        self.assertEqual(r.status_code, 302)
        home = self.client.get(reverse("home"))
        self.assertNotContains(home, "Complete profile")
        self.assertContains(home, "Ready for today's reps, Aniket?")
        self.assertContains(home, "Aniket Biswas")          # nav
        profile = self.client.get(reverse("profile", args=["ani2026"]))
        self.assertContains(profile, "MIT Manipal")
        self.assertContains(profile, "class of 2027")

    def test_welcome_validation(self):
        self.client.force_login(self.u)
        r = self.client.post(reverse("welcome"), {"first_name": "", "graduation_year": 1800})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "This field is required")
        self.assertContains(r, "Enter a year between 1950")

    def test_leaderboard_uses_public_name(self):
        self.u.first_name, self.u.last_name = "Aniket", "Biswas"
        self.u.save()
        _session(self.u, leaderboards.BY_KEY["sprint"][3], 40)
        r = self.client.get(reverse("leaderboard") + "?board=sprint&period=week")
        self.assertContains(r, "Aniket Biswas")
        self.assertContains(r, "@ani2026")
        self.u.show_real_name = False
        self.u.save()
        r = self.client.get(reverse("leaderboard") + "?board=sprint&period=week")
        self.assertNotContains(r, "Aniket Biswas")
        self.assertContains(r, "ani2026")

    def test_signup_page_asks_for_name(self):
        r = self.client.get(reverse("account_signup"))
        self.assertContains(r, 'name="first_name"')
        self.assertContains(r, 'name="last_name"')
