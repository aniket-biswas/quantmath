"""
Hand-written problem banks: classic probability questions, brainteasers and Fermi estimates.

Each item: id, tier (1 easy … 3 hard), prompt, answer, hint, solution.
Every probability and puzzle answer is re-derived by computation or simulation in tests.py.
Fermi answers are *model estimates* built from the assumptions in the solution; anything
within a factor of 3 counts as correct.
"""
from fractions import Fraction

from .numfmt import fmt, frac_str
from .probability import solve_q

PROBABILITY = [
    ("reroll", 2, "You roll a fair die and are paid its value in dollars. After seeing the roll you may re-roll once and take the second result instead. With the best strategy, what is the game worth?",
     Fraction(17, 4), "Re-roll whenever the first roll is worse than a fresh roll is worth on average.",
     "A fresh roll is worth 3.5, so keep 4, 5 or 6 (average 5, probability 1/2) and re-roll 1–3. Value = ½ × 5 + ½ × 3.5 = 4.25."),
    ("hh", 2, "On average, how many flips of a fair coin until you see two heads in a row?",
     6, "Write one equation per state: 'no progress' and 'just flipped a head'.",
     "Let E₀ = expected flips from scratch, E₁ = after a head. E₁ = 1 + ½·0 + ½·E₀ and E₀ = 1 + ½·E₁ + ½·E₀. Solving gives E₀ = 6."),
    ("ht", 2, "On average, how many flips of a fair coin until the pattern head-then-tail first appears?",
     4, "Break it into waiting for a head, then waiting for a tail.",
     "Wait for the first head: 2 flips on average. After that, any tail completes HT (heads just keep you waiting): 2 more. Total 4."),
    ("six4", 1, "What is the probability of at least one six in four rolls of a fair die? (decimal)",
     1 - Fraction(5, 6) ** 4, "Complement: 1 − P(no sixes).",
     "P(no six in 4) = (5/6)⁴ = 625/1296. 1 − 625/1296 = 671/1296 ≈ 0.5177."),
    ("twoaces", 1, "Two cards are drawn from a shuffled 52-card deck. What is the probability both are aces?",
     Fraction(1, 221), "Multiply the chance of an ace, then another ace from what's left.",
     "4/52 × 3/51 = 12/2652 = 1/221 ≈ 0.0045."),
    ("bayes1", 2, "A condition affects 1% of people. A test catches 99% of cases but also flags 5% of healthy people. Someone tests positive. What is the probability they have the condition? (decimal)",
     Fraction(1, 6), "Imagine 10,000 people and count the positives of each kind.",
     "Of 10,000 people, 100 have it and 99 test positive. Of 9,900 healthy, 495 test positive. 99 / (99 + 495) = 99/594 = 1/6 ≈ 0.167."),
    ("maxdice", 2, "Two fair dice are rolled. What is the expected value of the larger of the two numbers?",
     Fraction(161, 36), "P(max ≤ k) = (k/6)². Then P(max = k) = (k² − (k−1)²)/36.",
     "P(max = k) = (2k − 1)/36. E = (1·1 + 2·3 + 3·5 + 4·7 + 5·9 + 6·11)/36 = 161/36 ≈ 4.47."),
    ("coupon", 3, "On average, how many rolls of a fair die does it take to see all six faces at least once?",
     Fraction(147, 10), "After you've seen k faces, the next new face takes 6/(6−k) rolls on average.",
     "6/6 + 6/5 + 6/4 + 6/3 + 6/2 + 6/1 = 6 × (1 + 1/2 + 1/3 + 1/4 + 1/5 + 1/6) = 6 × 2.45 = 14.7."),
    ("ruin", 3, "You have $3 and bet $1 on fair coin flips until you either reach $10 or go broke. What is the probability you reach $10?",
     Fraction(3, 10), "A fair game is a martingale: your expected money stays at $3.",
     "Expected final wealth = 3 = 10 × P(reach 10) + 0 × P(broke), so P = 3/10."),
    ("firstace", 3, "Cards are turned over one at a time from a shuffled deck. What is the expected position of the first ace?",
     Fraction(53, 5), "The 4 aces split the 48 other cards into 5 gaps of equal expected size.",
     "Each gap holds 48/5 = 9.6 non-aces on average, so the first ace is at 9.6 + 1 = 10.6 (= 53/5)."),
    ("three10", 1, "Three fair dice are rolled. What is the probability the sum is exactly 10?",
     Fraction(1, 8), "There are 216 outcomes; count the ordered triples that sum to 10.",
     "27 ordered triples sum to 10 (e.g. permutations of 1-3-6, 1-4-5, 2-2-6, 2-3-5, 2-4-4, 3-3-4). 27/216 = 1/8."),
    ("minuni", 2, "X and Y are independent and uniform on [0, 1]. What is the expected value of min(X, Y)?",
     Fraction(1, 3), "P(min > t) = (1 − t)². Integrate the survival function.",
     "E[min] = ∫₀¹ (1 − t)² dt = 1/3. (By symmetry the two points split [0,1] into three parts of expected length 1/3.)"),
    ("envelopes", 2, "10 letters are placed at random into their 10 addressed envelopes. What is the expected number of letters in the correct envelope?",
     1, "Linearity of expectation: each letter is right with probability 1/10.",
     "10 × 1/10 = 1. The answer doesn't depend on the number of letters."),
    ("samecolour", 1, "A bag has 3 red and 2 blue balls. You draw 2 without replacement. What is the probability they are the same colour?",
     Fraction(2, 5), "Count pairs: C(5,2) in total, then same-colour pairs.",
     "Red pairs C(3,2) = 3, blue pairs C(2,2) = 1, total pairs C(5,2) = 10. (3 + 1)/10 = 2/5."),
    ("given6", 2, "Two dice are rolled. Given that at least one shows a 6, what is the probability both are 6?",
     Fraction(1, 11), "Count the outcomes with at least one 6.",
     "11 of the 36 outcomes contain a 6 (6 + 6 − 1 for the double). Only one is (6,6): 1/11 ≈ 0.091."),
    ("capped", 3, "Flip a coin until the first tail. You win $2^h where h is the number of heads, but the payout is capped at $1,024 (10 or more heads pays $1,024). What is the fair price of the game?",
     6, "Each uncapped outcome h = 0…9 contributes P × payout = (1/2^(h+1)) × 2^h.",
     "Each h from 0 to 9 contributes ½, total 5. P(h ≥ 10) = 1/1024 pays 1024, contributing 1. Fair price 6."),
]

PUZZLES = [
    ("batball", 1, "A bat and a ball cost $1.10 together. The bat costs $1.00 more than the ball. How much is the ball, in dollars?",
     Fraction(1, 20), "Write ball = x, bat = x + 1.", "x + (x + 1) = 1.10 → 2x = 0.10 → x = 0.05."),
    ("lily", 1, "A patch of lily pads doubles in size every day and covers the whole lake on day 48. On which day did it cover half the lake?",
     47, "Work backwards one day.", "It doubles daily, so the day before full coverage it was half: day 47."),
    ("handshakes", 1, "At a party of 12 people, everyone shakes hands with everyone else exactly once. How many handshakes?",
     66, "Each handshake is a pair of people.", "C(12,2) = 12 × 11 / 2 = 66."),
    ("clock", 2, "What is the angle in degrees between the hour and minute hands at 3:15?",
     Fraction(15, 2), "The hour hand moves 0.5° per minute.", "Minute hand at 90°. Hour hand at 90° + 15 × 0.5° = 97.5°. Difference 7.5°."),
    ("zeros", 2, "How many zeros does 100! (100 factorial) end with?",
     24, "Count factors of 5; there are always more 2s.", "⌊100/5⌋ + ⌊100/25⌋ = 20 + 4 = 24."),
    ("lockers", 2, "100 lockers start closed. Student k toggles every k-th locker, for k = 1 to 100. How many lockers are open at the end?",
     10, "A locker is toggled once per divisor of its number.", "Only perfect squares have an odd number of divisors: 1, 4, 9, …, 100 → 10 lockers."),
    ("chess", 2, "How many squares of any size are there on an 8 × 8 chessboard?",
     204, "Count k × k squares for each k.", "Σ (9 − k)² for k = 1…8 = 64 + 49 + 36 + 25 + 16 + 9 + 4 + 1 = 204."),
    ("horses", 3, "You have 25 horses and a track that races 5 at a time, with no timer. What is the minimum number of races to find the fastest 3?",
     7, "Race in groups of 5, race the winners, then think about who can still be top 3.",
     "5 heats + 1 race of heat winners = 6. Only 5 horses can still be 2nd or 3rd overall (2nd and 3rd of the winners' race, 2nd and 3rd from the fastest heat, and 2nd from the second-fastest heat): one more race. Total 7."),
    ("eggs", 3, "You have 2 identical eggs and a 100-floor building. What is the minimum number of drops that guarantees finding the highest floor an egg survives, in the worst case?",
     14, "With d drops, drop the first egg at floor d, then d + (d−1), and so on.", "You need d + (d−1) + … + 1 ≥ 100, i.e. d(d+1)/2 ≥ 100 → d = 14 (14 × 15 / 2 = 105)."),
    ("snail", 1, "A snail climbs 3 m up a 20 m well each day and slips back 2 m each night. On which day does it reach the top?",
     18, "Careful: on the final day it doesn't slip back.", "It gains 1 m per full day. After 17 days and nights it is at 17 m; on day 18 it climbs 3 m to 20 m."),
    ("ants", 2, "Three ants sit at the corners of a triangle. Each picks a random direction along an edge and walks at the same speed. What is the probability no two ants collide?",
     Fraction(1, 4), "Only two direction choices avoid any meeting.", "All clockwise or all anticlockwise: 2 of 2³ = 8 equally likely choices → 1/4."),
    ("stick", 3, "A stick is broken at two uniformly random points. What is the probability the three pieces can form a triangle?",
     Fraction(1, 4), "A triangle needs every piece shorter than half the stick.", "The region where all three pieces are below ½ is 1/4 of the possible break points (a classic geometric-probability result)."),
    ("gauss", 1, "What is the sum of all whole numbers from 1 to 200?",
     20100, "Pair the first and last numbers.", "100 pairs each summing to 201: 100 × 201 = 20,100."),
    ("coins12", 2, "12 coins look identical, but one is heavier. What is the minimum number of weighings on a balance scale to guarantee finding it?",
     3, "Each weighing has 3 outcomes: left, right or balanced.", "2 weighings distinguish at most 3² = 9 coins; 3 weighings handle up to 27. So 3."),
    ("socks", 1, "A drawer holds 10 black and 10 white socks. In the dark, how many socks must you take to guarantee a matching pair?",
     3, "Pigeonhole principle: two colours.", "With 3 socks and 2 colours, two must match."),
    ("monty", 2, "Three doors hide one car and two goats. You pick door 1. The host, who knows where the car is, opens a different door showing a goat. What is your probability of winning if you switch?",
     Fraction(2, 3), "Your first pick is right 1/3 of the time. Switching wins whenever it was wrong.", "Switching wins exactly when your first choice was a goat: 2/3."),
    ("ropes", 2, "Two ropes each take exactly 60 minutes to burn, but burn unevenly. You light rope A at both ends and rope B at one end. When A burns out, you light B's other end. How many minutes after the start does B burn out?",
     45, "A rope lit at both ends burns in half the time, however uneven it is.", "A burns out at 30 minutes. B has 30 minutes left; lit at both ends that takes 15 more. Total 45."),
    ("boys", 2, "A family has two children, and at least one is a boy. What is the probability both are boys?",
     Fraction(1, 3), "List the equally likely families: BB, BG, GB, GG.", "GG is ruled out, leaving BB, BG, GB: 1/3."),
    ("birthday", 2, "What is the smallest group size for which the chance that two people share a birthday exceeds 50% (365 equally likely days)?",
     23, "Compute P(all different) = 365/365 × 364/365 × … and watch when it drops below 0.5.", "P(all different) first drops below 0.5 at 23 people (≈ 0.493), so the answer is 23."),
    ("pages", 2, "Numbering the pages of a book from 1 uses 192 digits in total. How many pages does it have?",
     100, "Pages 1–9 use 1 digit each, 10–99 use 2.", "1–9: 9 digits. 10–99: 180 digits. That's 189; 3 more digits is page 100."),
]

FERMI = [
    ("seconds", 1, "How many seconds are there in a year?", 31_536_000,
     "Chain the units: seconds → minutes → hours → days.", "60 × 60 × 24 × 365 = 31,536,000 ≈ 3.2 × 10⁷."),
    ("pool", 1, "How many litres of water fill an Olympic pool 50 m long, 25 m wide and 2 m deep?", 2_500_000,
     "1 cubic metre is 1,000 litres.", "50 × 25 × 2 = 2,500 m³ × 1,000 L = 2,500,000 L."),
    ("heart", 2, "Roughly how many times does a heart beat in an 80-year life, at about 70 beats a minute?", 2_943_360_000,
     "Beats per minute × minutes per year × years.", "70 × 60 × 24 × 365 × 80 ≈ 2.9 × 10⁹."),
    ("golfbus", 3, "Roughly how many golf balls would fit inside a school bus?", 600_000,
     "Estimate the bus volume and one ball's volume; balls pack about 64% of the space.",
     "Interior ≈ 10 m × 2.4 m × 1.8 m ≈ 43 m³. A golf ball (4.3 cm) is about 4 × 10⁻⁵ m³; with 64% packing, ≈ 16,000 per m³. 43 × 16,000 ≈ 700,000 (model answer 600,000)."),
    ("piano", 3, "Roughly how many piano tuners work in a city of 4 million people?", 80,
     "Pianos in the city → tunings per year → tunings one tuner can do.",
     "4M people ÷ 2.5 per household = 1.6M households; 1 in 20 has a piano → 80,000 pianos, tuned once a year. A tuner does ~4 a day × 250 days = 1,000 a year → ≈ 80 tuners."),
    ("novel", 1, "Roughly how many words are in a 300-page novel?", 90_000,
     "Words per page × pages.", "≈ 300 words per page × 300 pages = 90,000."),
    ("breaths", 1, "Roughly how many breaths does a person take in a day?", 21_600,
     "Breaths per minute at rest × minutes per day.", "≈ 15 per minute × 1,440 minutes = 21,600."),
    ("rice", 2, "Roughly how many grains of rice are in a 1 kg bag?", 40_000,
     "Estimate the mass of one grain.", "One grain ≈ 0.025 g, so 1,000 g ÷ 0.025 g = 40,000."),
    ("walk", 2, "How many kilometres do you walk in a year at 7,000 steps a day with 0.75 m steps?", 1_916,
     "Steps × step length × days.", "7,000 × 0.75 m = 5.25 km a day × 365 ≈ 1,900 km."),
    ("bathtub", 1, "Roughly what mass of water, in kg, is in a full bathtub?", 180,
     "Estimate the volume in litres: 1 litre of water is 1 kg.", "Water about 1.5 m × 0.6 m × 0.25 m deep ≈ 0.23 m³ = 230 L; curved sides take some away → ≈ 180 L ≈ 180 kg."),
    ("a4pile", 1, "How many A4 sheets make a stack 1 metre tall, if a 500-sheet ream is about 5 cm thick?", 10_000,
     "Sheets per centimetre × 100.", "500 sheets per 5 cm = 100 per cm → 10,000 per metre."),
    ("sleep", 1, "Roughly how many hours has a 30-year-old spent asleep, at 8 hours a night?", 87_600,
     "Hours per night × days per year × years.", "8 × 365 × 30 = 87,600."),
    ("cricket", 2, "Roughly how many cricket balls would fill a 2 m × 2 m × 2 m box?", 26_000,
     "Ball diameter ≈ 7.2 cm; spheres fill about 64% of a box.", "Ball volume ≈ 2 × 10⁻⁴ m³ → about 3,300 per m³ with packing. 8 m³ × 3,300 ≈ 26,000."),
    ("tyre", 2, "A car tyre is 0.65 m across. Roughly how many times does it turn in 100 km?", 49_000,
     "Distance ÷ circumference (π × diameter).", "Circumference ≈ 2.04 m. 100,000 m ÷ 2.04 ≈ 49,000."),
    ("births", 2, "With 8 billion people and about 17 births per 1,000 people a year, roughly how many babies are born worldwide each day?", 372_603,
     "Births per year ÷ 365.", "8 × 10⁹ × 0.017 = 136 million a year ÷ 365 ≈ 370,000 a day."),
]


def _bank_q(item, skill, op, scoring="abs"):
    key, tier, prompt, answer, hint, solution = item
    value = Fraction(answer) if not isinstance(answer, Fraction) else answer
    q = solve_q(prompt, value, skill, hint, solution, tier, op=op)
    q["item"] = key
    if scoring == "log":
        q.update({"scoring": "log", "factor": 3, "tol": 0, "answer_str": f"≈ {fmt(float(answer))}"})
    return q


def probability_items():
    return [_bank_q(i, "prob.classic", "prob") for i in PROBABILITY]


def puzzle_items():
    return [_bank_q(i, "puzzle.logic", "puzzle") for i in PUZZLES]


def fermi_items():
    return [_bank_q(i, "fermi.estimate", "fermi", scoring="log") for i in FERMI]


__all__ = ["probability_items", "puzzle_items", "fermi_items", "frac_str"]
