# QuantMath

Speed-math and quant-interview practice: timed drills, saved results, weak-area and concept-gap analysis.

## Phase 1 (this version)
- Accounts: sign up, log in, log out (custom user model)
- Speed Sprint: + − × ÷, standard/hard presets, 60/120/180 s, auto-advance, Enter skip, Esc end, Tab restart
- Every answer saved (question, answer, time in ms, skill tag, error type)
- Results: score, accuracy, timings, breakdown by operation, score history chart, missed & slow list with shortcuts
- Dashboard: bests, 7-day accuracy, streak, per-skill mastery, weakest area and root concept gap
- Cheat checks: server re-checks answers, flags impossible timings (excluded from future leaderboards)

## Phase 2
- Stats page (/stats): personalised suggestions, speed-over-time and median-vs-target charts, skills table with 7-day speed trend, error patterns with fixes, stamina (first vs second half), concept map
- Learn (/learn): 12 technique cards with worked examples (examples are verified by tests), linked from weak skills, results and errors
- One-click drills for a single skill, full session history (/history)

## Phase 3
- New modes: Fractions & % (fractions ↔ decimals, x% of y, % change, reverse %, decimals, basis points), Estimation (±5%),
  80-in-8 test (multiple choice, optional negative marking, no feedback until the end), Sequences test (30 in 6 minutes),
  focused single-skill drills (/focus/<skill>/) and a Daily set built by the recommender (weak 60% / review 30% / new 10%)
- One engine for every mode (static/js/runner.js): auto-advance, Enter-to-answer, or multiple choice
- Wrong multiple-choice options are realistic mistakes, so picking one records *which* mistake
- 5 more technique cards (fractions, percentages, decimals, estimation, sequences)

## Phase 4
- Probability & EV (/drill/probability/): 10 worked problems per set, three difficulty tiers or a single-skill focus.
  Parametric generators (dice, coins, cards, counting, conditional, Bayes, EV, waiting times, linearity) plus a bank of
  16 classic interview problems. Hints (tracked) and full worked solutions.
- Trading maths drill: odds ↔ probability, Kelly sizing, average price & P&L, option payoffs, put–call parity, bet EV
- Market making (/drill/mm/): quote bid/ask on the sum of hidden dice against a bot that is sometimes informed;
  round-by-round review, P&L, adverse-selection lessons
- Fermi estimation (within ×3 of a model answer, with the chain of assumptions) and 20 brainteasers
- Every hand-written answer is re-derived in tests by exact enumeration or simulation
- 8 more technique cards (25 in total)

## Phase 5 (public)
- Production-ready settings: DATABASE_URL (Neon PostgreSQL), WhiteNoise static files, gunicorn, HTTPS/security headers
- Render Blueprint (`render.yaml`, `build.sh`, `.python-version`); step-by-step guide in **DEPLOY.md**
- Sign-in with django-allauth: username or email, password reset, optional email verification, optional Google sign-in
- Email over HTTPS (Brevo or Resend) because Render's free plan blocks SMTP
- Leaderboards (today / week / all time, valid runs only), public profiles with opt-out, settings, delete account
- On-screen number pad on phones, privacy page, 404/500 pages, favicon
- Full test suite also passes on PostgreSQL

## Run locally
```bash
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Tests: `python manage.py test` · Admin: `/admin` (create a login with `python manage.py createsuperuser`)

## Layout
```
config/            settings, root URLs
accounts/          user model, sign-up
drills/
  generators/      question generators: arithmetic, fdp, estimate, sequences, mcq (distractors)
  modes.py         mode definitions (settings, question mix, input style)
  recommender.py   daily set plan
  mm.py            market-making game and bot
  generators/probability.py, trading.py, banks.py   worked problems, trading maths, curated banks
  checking.py      server-side answer checking
  skills.py        skill tags, target times, prerequisite graph
  tricks.py        mental-math shortcut for each question
  errors.py        error classifier (carry, place value, swapped digits…)
  analytics.py     session summary, mastery, weak areas, concept gaps, stats, suggestions
  techniques.py    Learn cards with worked examples
  models.py        DrillSession, Attempt
  views.py, urls.py, templates/, tests.py
templates/         base layout, login page
static/            css/quantmath.css, js/sprint.js
```
