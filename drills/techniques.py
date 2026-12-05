"""
Technique cards for the Learn section.

Each card teaches one mental-math method, lists the skills it helps, and gives worked
examples. `expr` and `answer` in every example are checked by the test suite, so the
cards can never teach a wrong result.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    expr: str      # e.g. "67 + 38"; a sequence ends in "?"
    answer: float
    working: str   # the mental steps
    approx: bool = False   # estimation examples only need to be within 5%
    calc: str = ""         # Python expression the tests evaluate when expr isn't plain arithmetic


@dataclass(frozen=True)
class Technique:
    slug: str
    title: str
    skills: tuple
    summary: str
    steps: tuple
    examples: tuple
    when: str = ""


TECHNIQUES = [
    Technique(
        "round-and-fix", "Round and fix", ("add.2d", "add.3d", "sub.2d", "sub.3d"),
        "Turn an awkward number into a round one, do the easy sum, then correct for the change.",
        ("Pick the number closest to a multiple of 10 or 100.",
         "Round it and do the easy calculation.",
         "Undo the rounding: subtract what you added, or add back what you removed."),
        (Example("67 + 38", 105, "67 + 40 = 107, then − 2 = 105"),
         Example("512 − 287", 225, "512 − 300 = 212, then + 13 = 225"),
         Example("648 + 197", 845, "648 + 200 = 848, then − 3 = 845")),
        "Best when one number ends in 7, 8 or 9.",
    ),
    Technique(
        "left-to-right", "Add left to right", ("add.2d", "add.3d"),
        "Add the biggest place values first, the way you read. You keep a running total instead of juggling carries.",
        ("Add the hundreds, then the tens, then the units.",
         "Keep one running total in your head and update it after each step.",
         "Say the running total silently: it stops you losing a carry."),
        (Example("456 + 378", 834, "400 + 300 = 700 → 750 + 70 = 820 → 6 + 8 = 14 → 834"),
         Example("83 + 59", 142, "83 + 50 = 133 → + 9 = 142")),
        "Fixes carry errors in addition.",
    ),
    Technique(
        "count-up", "Subtract by counting up", ("sub.2d", "sub.3d"),
        "Find the gap by jumping from the smaller number up to the bigger one, via round numbers.",
        ("Jump from the smaller number to the next round number.",
         "Jump in big round steps towards the larger number.",
         "Add up the jumps."),
        (Example("1000 − 376", 624, "376 → 400 is 24, 400 → 1000 is 600, total 624"),
         Example("93 − 47", 46, "47 → 50 is 3, 50 → 93 is 43, total 46")),
        "Fixes borrow errors; great near 100s and 1000s.",
    ),
    Technique(
        "anchor-facts", "Anchor facts for the tables", ("mul.tables", "div.tables"),
        "Know a handful of facts cold and build the rest from them, rather than counting up.",
        ("Lock in ×2, ×5, ×10 and squares up to 15² (11² = 121, 12² = 144, 13² = 169, 14² = 196, 15² = 225).",
         "Build neighbours: 7 × 8 = 7 × 7 + 7 = 56.",
         "For division, ask the multiplication question: 84 ÷ 7 → 7 × ? = 84."),
        (Example("7 × 8", 56, "7 × 7 = 49, + 7 = 56"),
         Example("12 × 13", 156, "12 × 12 = 144, + 12 = 156"),
         Example("84 ÷ 7", 12, "7 × 12 = 84, so 12")),
        "The foundation for every multiplication and division skill.",
    ),
    Technique(
        "split", "Split into tens and units", ("mul.tables", "mul.2dx2d"),
        "Break one number into tens and units, multiply each part, add the results.",
        ("Split the larger number: 47 = 40 + 7.",
         "Multiply each part by the other number.",
         "Add the two products."),
        (Example("8 × 47", 376, "8 × 40 = 320, 8 × 7 = 56, total 376"),
         Example("34 × 26", 884, "30 × 26 = 780, 4 × 26 = 104, total 884")),
        "Always works, so it is the fallback when no shortcut fits.",
    ),
    Technique(
        "special-multipliers", "×5, ×9, ×11, ×25", ("mul.tables", "mul.2dx2d"),
        "Four multipliers that turn into easy operations.",
        ("× 5 = × 10, then halve.",
         "× 25 = × 100, then divide by 4.",
         "× 9 = × 10, then subtract the number.",
         "× 11 (2-digit number) = × 10 plus the number; or write the digit sum in the middle: 34 × 11 → 3|7|4."),
        (Example("48 × 5", 240, "480 ÷ 2 = 240"),
         Example("36 × 25", 900, "3600 ÷ 4 = 900"),
         Example("9 × 73", 657, "730 − 73 = 657"),
         Example("34 × 11", 374, "3 | 3+4 | 4 → 374")),
    ),
    Technique(
        "round-multiply", "Round and fix for multiplication", ("mul.2dx2d", "mul.tables"),
        "Round one factor to a multiple of 10, multiply, then take off (or add) the extra.",
        ("Round the factor closest to a multiple of 10: 47 → 50.",
         "Multiply the round number: 50 × 36 = 1800.",
         "Correct: the 3 extra × 36 = 108, so 1800 − 108."),
        (Example("47 × 36", 1692, "50 × 36 = 1800, − 3 × 36 = 108 → 1692"),
         Example("98 × 23", 2254, "100 × 23 = 2300, − 2 × 23 = 46 → 2254")),
    ),
    Technique(
        "difference-of-squares", "Difference of squares", ("mul.2dx2d",),
        "When two numbers sit evenly either side of a round number, (a + b)(a − b) = a² − b².",
        ("Find the midpoint: 47 and 53 sit around 50.",
         "Square the midpoint: 50² = 2500.",
         "Subtract the square of the distance: 3² = 9."),
        (Example("47 × 53", 2491, "50² − 3² = 2500 − 9 = 2491"),
         Example("38 × 42", 1596, "40² − 2² = 1600 − 4 = 1596")),
        "Look for pairs with an even gap.",
    ),
    Technique(
        "same-tens", "Same tens, units add to 10", ("mul.2dx2d",),
        "If the tens digits match and the units add to 10, the answer is two blocks you can write down.",
        ("Left block: tens digit × (tens digit + 1).",
         "Right block: units × units, always written as two digits.",
         "Write the blocks side by side. Squares ending in 5 are a special case: 65² → 6 × 7 | 25."),
        (Example("63 × 67", 4221, "6 × 7 = 42 | 3 × 7 = 21 → 4221"),
         Example("65 × 65", 4225, "6 × 7 = 42 | 25 → 4225"),
         Example("81 × 89", 7209, "8 × 9 = 72 | 1 × 9 = 09 → 7209")),
    ),
    Technique(
        "halve-and-factor", "Halve or factor the divisor", ("div.tables", "div.2d"),
        "Make the divisor small: halve both numbers, or divide by its factors one at a time.",
        ("Even divisor? Halve both numbers (the answer doesn't change).",
         "÷ 4 = halve twice. ÷ 8 = halve three times.",
         "÷ 12 = ÷ 4 then ÷ 3. ÷ 15 = ÷ 5 then ÷ 3."),
        (Example("144 ÷ 16", 9, "72 ÷ 8 = 36 ÷ 4 = 9"),
         Example("312 ÷ 12", 26, "312 ÷ 4 = 78, ÷ 3 = 26"),
         Example("435 ÷ 5", 87, "870 ÷ 10 = 87")),
    ),
    Technique(
        "chunking", "Divide by chunking", ("div.tables", "div.2d"),
        "Take away big easy multiples of the divisor, then handle what's left.",
        ("Find the largest easy multiple: 10×, 20×, 50× the divisor.",
         "Subtract it and keep count.",
         "Divide the remainder and add the counts."),
        (Example("84 ÷ 7", 12, "70 is 10 × 7, 14 left is 2 × 7 → 12"),
         Example("1053 ÷ 27", 39, "27 × 40 = 1080 is 27 too much → 40 − 1 = 39")),
    ),
    Technique(
        "sanity-checks", "Check the size and the last digit", ("add.3d", "sub.3d", "mul.2dx2d", "div.2d"),
        "Two two-second checks that catch most slips before you commit.",
        ("Estimate first: 47 × 36 ≈ 50 × 36 = 1800, so the answer is in the high 1000s.",
         "Check the last digit: 7 × 6 = 42, so the answer ends in 2.",
         "Both checks pass → commit. One fails → recompute."),
        (Example("47 × 36", 1692, "≈ 1800 ✓, ends in 2 ✓ → 1692"),
         Example("823 − 476", 347, "≈ 800 − 500 = 300 ✓, 13 − 6 ends in 7 ✓ → 347")),
        "Fixes place-value slips and dropped digits.",
    ),
]

TECHNIQUES += [
    Technique(
        "fraction-anchors", "Fraction anchors", ("frac.to_dec", "frac.add", "pct.convert"),
        "Memorise a small table of fractions and derive the rest by multiplying.",
        ("Eighths: 1/8 = 0.125, so n/8 = n × 0.125 (3/8 = 0.375, 5/8 = 0.625, 7/8 = 0.875).",
         "Sixteenths: 1/16 = 0.0625. Fortieths: 1/40 = 0.025.",
         "Repeating: 1/3 = 0.333…, 1/6 = 0.1666…, 1/7 = 0.142857…, n/9 = 0.nnn…, n/11 = 0.(9n)(9n)…",
         "Adding fractions: common denominator first. Never add tops and bottoms."),
        (Example("3/8", 0.375, "3 × 0.125 = 0.375"),
         Example("5/16", 0.3125, "5 × 0.0625 = 0.3125"),
         Example("4/11", 0.3636, "9 × 4 = 36 → 0.3636…", approx=True),
         Example("1/4 + 2/3", 11 / 12, "3/12 + 8/12 = 11/12", approx=True)),
    ),
    Technique(
        "percent-tricks", "Percentage shortcuts", ("pct.of", "pct.change", "pct.reverse", "fin.bps"),
        "Build any percentage from 10%, 5% and 1%, and turn % change and reverse % into one division.",
        ("x% of y = y% of x: 8% of 25 = 25% of 8 = 2.",
         "Build up: 15% = 10% + 5%; 35% = 25% + 10%; 12.5% = 1/8.",
         "% change = (new − old) ÷ old. A fall is negative.",
         "Reverse %: divide by the multiplier. After +25% it's 500 → 500 ÷ 1.25 = 400.",
         "Basis points: 1 bp = 0.01% = 1/10,000."),
        (Example("15% of 240", 36, "10% = 24, 5% = 12, total 36", calc="15*240/100"),
         Example("8% of 25", 2, "25% of 8 = 2", calc="8*25/100"),
         Example("After a 25% rise it is 500. Original?", 400, "500 ÷ 1.25 = 400", calc="500/1.25"),
         Example("25 bp of 2,400,000", 6000, "2,400,000 ÷ 10,000 = 240, × 25 = 6000", calc="25*2400000/10000")),
    ),
    Technique(
        "decimal-shift", "Shift the decimal point", ("dec.mul", "dec.div", "pct.of"),
        "Do the sum with whole numbers, then put the decimal point back.",
        ("Multiplying: ignore the decimal points, multiply, then count the decimal places you ignored.",
         "Dividing: multiply both numbers by the same power of 10 until the divisor is whole.",
         "Check the size: 0.35 × 1240 must be about a third of 1240."),
        (Example("0.35 × 1240", 434, "35 × 1240 = 43,400, two places → 434"),
         Example("4.8 ÷ 0.6", 8, "× 10 both: 48 ÷ 6 = 8", calc="4.8/0.6"),
         Example("0.125 × 640", 80, "0.125 = 1/8, 640 ÷ 8 = 80")),
    ),
    Technique(
        "estimation", "Estimate to 2 significant figures", ("est.mul", "est.div", "est.sqrt"),
        "Round to two significant figures, compute, and nudge in the direction you rounded.",
        ("Round each number to 2 significant figures: 4,870 → 4,900; 0.0213 → 0.021.",
         "Multiply the short numbers: 49 × 21 = 1029, then fix the powers of 10.",
         "Square roots: find the squares either side and interpolate: √2000 is between 44² = 1936 and 45² = 2025."),
        (Example("4870 × 0.0213", 103.731, "4900 × 0.021 = 102.9", approx=True),
         Example("√2000", 44.72, "44² = 1936, 45² = 2025 → ≈ 44.7", approx=True, calc="2000**0.5"),
         Example("7342 ÷ 38", 193.2, "7300 ÷ 38 ≈ 192", approx=True)),
    ),
    Technique(
        "sequence-playbook", "Sequence checklist", tuple(f"seq.{k}" for k in ("arith", "geom", "quad", "interleave", "fib", "recur", "powers")),
        "Run the same checks in the same order every time. Most sequences fall to one of six patterns.",
        ("Differences: constant → arithmetic.",
         "Ratios: constant → geometric (× or ÷ the same number).",
         "Differences of the differences: constant → second differences.",
         "Odd and even positions separately: two interleaved sequences.",
         "Each term from the previous two (sum) or from the previous one (× k + c).",
         "Recognisable numbers: squares, cubes, primes, or one of those ± a constant."),
        (Example("3, 7, 15, 31, 63, ?", 127, "× 2 + 1 each time"),
         Example("2, 6, 12, 20, 30, ?", 42, "differences 4, 6, 8, 10 → next 12"),
         Example("5, 40, 7, 37, 9, 34, ?", 11, "odd positions +2, even positions −3")),
    ),
]

TECHNIQUES += [
    Technique(
        "probability-toolkit", "Probability toolkit", ("prob.dice", "prob.coins", "prob.cards", "prob.combo", "prob.conditional"),
        "Four moves solve most interview probability questions: count, multiply, complement, condition.",
        ("Count: with equally likely outcomes, P = favourable ÷ total (two dice: 36 ordered pairs).",
         "Multiply along a sequence: P(A then B) = P(A) × P(B | A). Cards without replacement change the denominator.",
         "Complement: 'at least one' is almost always 1 − P(none).",
         "Condition: 'given that…' shrinks the sample space. Recount inside it.",
         "Choose vs arrange: C(n, k) when order doesn't matter, n × (n−1) × … when it does."),
        (Example("P(at least one six in 4 rolls)", 0.5177, "1 − (5/6)⁴ = 1 − 625/1296", approx=True, calc="1-(5/6)**4"),
         Example("P(two dice sum to 7)", 1 / 6, "6 of 36 pairs", calc="6/36"),
         Example("C(10, 3)", 120, "10 × 9 × 8 / 3!", calc="10*9*8/6"),
         Example("P(both aces in 2 cards)", 1 / 221, "4/52 × 3/51", calc="4/52*3/51")),
    ),
    Technique(
        "bayes-counts", "Bayes with counts", ("prob.bayes",),
        "Turn percentages into a crowd of people and count. It's Bayes' rule without the formula.",
        ("Imagine 10,000 people.",
         "Split by the condition: how many have it, how many don't.",
         "Within each group, apply the test rates: true positives and false positives.",
         "Answer = true positives ÷ all positives."),
        (Example("1% prevalence, 99% detection, 5% false positives", 1 / 6, "99 ÷ (99 + 495) = 1/6", calc="99/(99+495)"),
         Example("10% prevalence, 90% detection, 10% false positives", 0.5, "900 ÷ (900 + 900)", calc="900/(900+900)")),
        "Base rates dominate: a rare condition means most positives are false.",
    ),
    Technique(
        "expected-value", "Expected value moves", ("prob.ev", "prob.waiting", "prob.linearity", "prob.classic", "fin.ev"),
        "Expected value is a weighted average, and three shortcuts make hard ones easy.",
        ("Definition: E = Σ probability × payoff.",
         "Waiting time: if each try succeeds with probability p, the expected number of tries is 1/p.",
         "Linearity: E[X + Y] = E[X] + E[Y] even when X and Y are dependent. Break the count into indicator pieces.",
         "Recursion: write E for each 'state' (e.g. 'just saw a head') and solve the equations.",
         "Optimal stopping: keep a result when it beats the expected value of continuing."),
        (Example("Expected rolls until a 6", 6, "1 ÷ (1/6)", calc="1/(1/6)"),
         Example("Expected sixes in 30 rolls", 5, "30 × 1/6", calc="30/6"),
         Example("Die game with one re-roll", 4.25, "keep 4–6 (avg 5), else re-roll (3.5): ½·5 + ½·3.5", calc="0.5*5+0.5*3.5"),
         Example("Win 30 w.p. 0.25, else lose 8", 1.5, "7.5 − 6", calc="0.25*30-0.75*8")),
    ),
    Technique(
        "odds-kelly", "Odds and Kelly sizing", ("fin.odds", "fin.kelly"),
        "Convert odds to probabilities instantly, and size bets with the Kelly fraction.",
        ("'a to 1 against' → probability 1/(a + 1). Probability p → odds against (1 − p)/p to 1.",
         "Kelly fraction for a bet paying b to 1 with win probability p: f* = (b·p − q)/b, where q = 1 − p.",
         "Even money (b = 1): f* = p − q = 2p − 1.",
         "No edge (b·p ≤ q) → don't bet."),
        (Example("3 to 1 against", 0.25, "1/(3 + 1)", calc="1/(3+1)"),
         Example("Kelly %, even money, p = 0.6", 20, "0.6 − 0.4 = 0.2", calc="(1*0.6-0.4)/1*100"),
         Example("Kelly %, 2 to 1, p = 0.4", 10, "(2 × 0.4 − 0.6)/2 = 0.1", calc="(2*0.4-0.6)/2*100")),
    ),
    Technique(
        "options-payoffs", "Payoffs, parity and P&L", ("fin.options", "fin.pnl"),
        "Option and trade arithmetic that comes up in every trader interview.",
        ("Call payoff = max(0, S − K); put payoff = max(0, K − S). Subtract the premium for P&L.",
         "Short positions are the mirror image: premium received minus payoff.",
         "Put–call parity (zero rates): C − P = S − K.",
         "Straddle breakevens: K ± total premium.",
         "Average price: weight each fill by its size. P&L = (exit − entry) × quantity, reversed for shorts."),
        (Example("Long call K = 100, stock 112", 12, "max(0, 112 − 100)", calc="max(0,112-100)"),
         Example("Zero rates: C = 5, K = 80, S = 83. Put?", 2, "P = C − S + K", calc="5-83+80"),
         Example("Buy 300 @ 41.20 and 200 @ 41.70: average", 41.4, "41.20 + 0.50 × 200/500", calc="(300*41.2+200*41.7)/500")),
    ),
    Technique(
        "fermi-method", "The Fermi method", ("fermi.estimate",),
        "Break a big unknown into a chain of small guesses you can defend, and keep track of powers of 10.",
        ("Write the chain out loud: people → households → share with a piano → tunings per year → tunings per tuner.",
         "Use round anchors: 1 year ≈ 3 × 10⁷ s, 1 m³ = 1,000 L.",
         "Multiply mantissas and exponents separately.",
         "Sanity-check the final number against something you know. Interviewers grade the reasoning, not the digits."),
        (Example("Seconds in a year", 31_536_000, "60 × 60 × 24 × 365", calc="60*60*24*365"),
         Example("Litres in a 50 × 25 × 2 m pool", 2_500_000, "2,500 m³ × 1,000", calc="50*25*2*1000")),
    ),
    Technique(
        "puzzle-strategies", "Puzzle strategies", ("puzzle.logic",),
        "Brainteasers reward a small set of habits more than flashes of insight.",
        ("Try small cases first and look for the pattern (2 people, 3 people…).",
         "Work backwards from the end state (the lily pad trick).",
         "Look for an invariant or symmetry.",
         "Pigeonhole: n + 1 objects in n boxes means two share a box.",
         "Talk through your reasoning; a structured approach scores even if the final number slips."),
        (Example("Handshakes among 12 people", 66, "C(12, 2) = 12 × 11 / 2", calc="12*11/2"),
         Example("Lily pads full on day 48, half on day?", 47, "one doubling earlier", calc="48-1")),
    ),
    Technique(
        "market-making", "Making a market", ("mm.quote",),
        "Quote a bid and an ask around your fair value, with a width that reflects how unsure you are, and update as information arrives.",
        ("Fair value first: for a sum of dice, revealed dice + 3.5 for each unknown die.",
         "Width: wider when uncertain, tighter as dice are revealed.",
         "Centre your market on fair value; a skewed market gets picked off.",
         "If someone keeps buying from you, they may know something: move your quotes up (adverse selection).",
         "Track your position. You don't want to be very long just before bad news."),
        (Example("Sum of 3 dice, nothing revealed: fair value", 10.5, "3 × 3.5", calc="3*3.5"),
         Example("Sum of 3 dice, one shows 5: fair value", 12, "5 + 2 × 3.5", calc="5+2*3.5")),
    ),
]

BY_SLUG = {t.slug: t for t in TECHNIQUES}


def for_skill(tag):
    return [t for t in TECHNIQUES if tag in t.skills]


def first_for_skill(tag):
    found = for_skill(tag)
    return found[0] if found else None
