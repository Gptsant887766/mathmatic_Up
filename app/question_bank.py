"""Parametric MCQ generators.

Every question here is computed, so its answer is mathematically checked by code rather than
recalled. Distractors are built from common mistakes so the option-wise explanation can name the
mistake. These are generated practice questions, NOT previous-year (PYQ) questions.
"""

from __future__ import annotations

import hashlib
import math
import random
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction

LETTERS = "ABCD"
DIFFICULTIES = ("easy", "moderate", "exam")


@dataclass
class GeneratedMCQ:
    topic_code: str
    difficulty: str
    stem: str
    options: list[str]
    correct_index: int
    solution_steps: list[str]
    option_explanations: list[str]
    source: str = "generator"
    meta: dict = field(default_factory=dict)


def fingerprint(stem: str) -> str:
    """Normalised hash of the question text, used to block repeat questions."""
    norm = re.sub(r"\s+", " ", stem.strip().lower())
    norm = re.sub(r"[^\w\s\^\*/+\-=().,]", "", norm)
    return hashlib.sha256(norm.encode()).hexdigest()


def fmt(x) -> str:
    if isinstance(x, Fraction):
        return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    if isinstance(x, float):
        return f"{x:g}"
    return str(x)


def build(
    topic: str,
    difficulty: str,
    rng: random.Random,
    stem: str,
    correct,
    correct_reason: str,
    distractors: list[tuple[object, str]],
    steps: list[str],
    unit: str = "",
) -> GeneratedMCQ:
    """Assemble 4 distinct options, shuffle them, and attach option-wise explanations."""
    c_text = fmt(correct) + unit
    opts: list[tuple[str, str, bool]] = [(c_text, "Sahi jawab. " + correct_reason, True)]
    seen = {c_text}
    for value, reason in distractors:
        t = fmt(value) + unit
        if t not in seen:
            seen.add(t)
            opts.append((t, "Galat. " + reason, False))
        if len(opts) == 4:
            break
    bump = 1
    while len(opts) < 4:  # fall back to nearby values if mistakes coincide
        base = correct if isinstance(correct, (int, Fraction)) else None
        t = fmt(base + bump) + unit if base is not None else f"{c_text} ({bump})"
        if t not in seen:
            seen.add(t)
            opts.append((t, "Galat. Ye value calculation se match nahi karti; steps dobara check karo.", False))
        bump = -bump if bump > 0 else -bump + 1
    rng.shuffle(opts)
    return GeneratedMCQ(
        topic_code=topic,
        difficulty=difficulty,
        stem=stem,
        options=[o[0] for o in opts],
        correct_index=next(i for i, o in enumerate(opts) if o[2]),
        solution_steps=steps,
        option_explanations=[o[1] for o in opts],
    )


def _pick(d: str, easy, moderate, exam):
    return {"easy": easy, "moderate": moderate, "exam": exam}[d]


# ---------------------------------------------------------------- generators


def g_number_system(rng, d):
    h = rng.choice(_pick(d, range(2, 13), range(6, 25), range(12, 40)))
    while True:
        p, q = rng.sample(_pick(d, range(2, 12), range(2, 16), range(3, 20)), 2)
        if math.gcd(p, q) == 1:
            break
    a, b = h * p, h * q
    lcm = h * p * q
    return build(
        "number_system", d, rng,
        f"Two numbers have HCF {h} and their product is {a * b}. What is their LCM?",
        lcm, f"HCF x LCM = product, so LCM = {a * b}/{h} = {lcm}.",
        [(a * b * h, "HCF se multiply kar diya; divide karna tha."), (a * b, "Product ko hi LCM maan liya."),
         (lcm // p if lcm % p == 0 and lcm // p != lcm else lcm + h, "Formula galat lagaya.")],
        [f"Rule: HCF x LCM = product of the two numbers.", f"LCM = {a * b} / {h}", f"LCM = {lcm}"],
    )


def g_indices(rng, d):
    base = rng.choice(_pick(d, [2, 3, 5, 7, 10, 11], [2, 3, 5, 6, 7], [2, 3, 5, 7, 11, 13]))
    m, n, k = rng.randint(2, 12), rng.randint(2, 12), rng.randint(1, 6)
    if d == "easy":
        stem = f"Simplify: {base}^{m} x {base}^{n}"
        ans = f"{base}^{m + n}"
        wrong = [(f"{base}^{m * n}", "Powers multiply kar diye; same base par add hote hain."),
                 (f"{2 * base}^{m + n}", "Base ko bhi add kar diya."), (f"{base}^{abs(m - n)}", "Subtract kar diya.")]
        steps = [f"Same base -> powers add: {m} + {n} = {m + n}", f"Answer = {base}^{m + n}"]
    else:
        e = m + n - k
        stem = f"Simplify: ({base}^{m} x {base}^{n}) / {base}^{k}"
        if d == "exam":
            stem = f"Simplify: ({base}^{m} x {base}^{n}) / ({base}^{k})^2"
            e = m + n - 2 * k
        ans = f"{base}^{e}"
        wrong = [(f"{base}^{m * n - k}", "Numerator mein powers multiply kar diye."),
                 (f"{base}^{m + n + k}", "Division mein power add kar di."),
                 (f"{base}^{e + 1}", "Power-of-power step mein galti.")]
        steps = [f"Numerator: {base}^({m}+{n}) = {base}^{m + n}"]
        if d == "exam":
            steps.append(f"Denominator: ({base}^{k})^2 = {base}^{2 * k}")
        steps += [f"Divide -> subtract powers: {m + n} - {m + n - e} = {e}", f"Answer = {base}^{e}"]
    return build("indices", d, rng, stem, ans, "Laws of indices sahi lagaye.", wrong, steps)


def g_surds(rng, d):
    pool = [n for n in range(2, _pick(d, 31, 41, 61)) if math.isqrt(n) ** 2 != n]
    a, b = sorted(rng.sample(pool, 2), reverse=True)
    stem = f"Rationalise: 1 / (sqrt({a}) + sqrt({b}))"
    diff = a - b
    ans = f"(sqrt({a}) - sqrt({b}))/{diff}" if diff != 1 else f"sqrt({a}) - sqrt({b})"
    return build(
        "surds", d, rng, stem, ans, "Conjugate se multiply karke denominator a - b mila.",
        [(f"(sqrt({a}) + sqrt({b}))/{diff}", "Conjugate ka sign nahi badla."),
         (f"(sqrt({a}) - sqrt({b}))/{a + b}", "Denominator mein a - b ki jagah a + b liya."),
         (f"(sqrt({b}) - sqrt({a}))/{diff}", "Numerator ka order ulta ho gaya.")],
        [f"Multiply numerator and denominator by conjugate (sqrt({a}) - sqrt({b}))",
         f"Denominator = ({a}) - ({b}) = {diff}  [identity (x+y)(x-y) = x^2 - y^2]", f"Answer = {ans}"],
    )


def g_identities(rng, d):
    s, p = rng.randint(3, 12), rng.randint(2, 20)
    if d == "exam":
        ans = s ** 3 - 3 * p * s
        return build(
            "algebraic_identities", d, rng, f"If a + b = {s} and ab = {p}, find a^3 + b^3.",
            ans, "a^3 + b^3 = (a+b)^3 - 3ab(a+b).",
            [(s ** 3 - 3 * p, "3ab(a+b) mein (a+b) se multiply bhool gaye."), (s ** 3 + 3 * p * s, "Minus ki jagah plus."),
             (s ** 3 - p, "Identity galat yaad ki.")],
            [f"a^3 + b^3 = (a+b)^3 - 3ab(a+b)", f"= {s}^3 - 3 x {p} x {s}", f"= {s ** 3} - {3 * p * s} = {ans}"],
        )
    ans = s * s - 2 * p
    return build(
        "algebraic_identities", d, rng, f"If a + b = {s} and ab = {p}, find a^2 + b^2.",
        ans, "a^2 + b^2 = (a+b)^2 - 2ab.",
        [(s * s + 2 * p, "Minus ki jagah plus le liya."), (s * s - p, "2ab ki jagah sirf ab ghataya."),
         (s * s, "(a+b)^2 ko hi a^2 + b^2 maan liya.")],
        [f"(a+b)^2 = a^2 + b^2 + 2ab", f"a^2 + b^2 = {s}^2 - 2 x {p}", f"= {s * s} - {2 * p} = {ans}"],
    )


def g_polynomials(rng, d):
    a, b, c = rng.randint(-5, 5), rng.randint(-6, 6), rng.randint(-9, 9)
    k = rng.choice(_pick(d, [1, -1, 2], [2, -2, 3], [3, -3, 2, -2]))
    p = lambda x: x ** 3 + a * x ** 2 + b * x + c  # noqa: E731
    ans = p(k)
    poly = f"x^3 {'+' if a >= 0 else '-'} {abs(a)}x^2 {'+' if b >= 0 else '-'} {abs(b)}x {'+' if c >= 0 else '-'} {abs(c)}"
    div = f"(x {'-' if k > 0 else '+'} {abs(k)})"
    return build(
        "polynomials", d, rng, f"Find the remainder when p(x) = {poly} is divided by {div}.",
        ans, f"Remainder theorem: remainder = p({k}).",
        [(p(-k), f"Sign galat: p({-k}) nikal diya, jabki x - a = 0 se x = {k}."), (ans - 2 * c, "Constant term ka sign galat."),
         (c, "Sirf constant term ko remainder maan liya.")],
        [f"x {'-' if k > 0 else '+'} {abs(k)} = 0  =>  x = {k}",
         f"p({k}) = ({k})^3 + ({a})({k})^2 + ({b})({k}) + ({c})",
         f"= {k ** 3} + {a * k * k} + {b * k} + {c} = {ans}"],
    )


def g_quadratic(rng, d):
    r1, r2 = rng.sample([x for x in range(-12, 13) if x != 0], 2)
    a = 1 if d != "exam" else rng.choice([1, 2, 3])
    B, C = -a * (r1 + r2), a * r1 * r2
    eq = f"{'' if a == 1 else a}x^2 {'+' if B >= 0 else '-'} {abs(B)}x {'+' if C >= 0 else '-'} {abs(C)} = 0"
    if d == "easy":
        ans = Fraction(-B, a)
        return build("quadratic_equations", d, rng, f"Find the sum of the roots of {eq}.", ans, "Sum = -b/a.",
                     [(Fraction(B, a), "Minus sign bhool gaye (-b/a)."), (Fraction(C, a), "Product (c/a) nikal diya."),
                      (Fraction(-C, a), "c ko b samajh liya.")],
                     [f"a = {a}, b = {B}, c = {C}", f"Sum of roots = -b/a = {fmt(ans)}"])
    ans = Fraction(r1 * r1 + r2 * r2)
    s, p = Fraction(-B, a), Fraction(C, a)
    return build("quadratic_equations", d, rng, f"If alpha and beta are roots of {eq}, find alpha^2 + beta^2.", ans,
                 "alpha^2 + beta^2 = (alpha+beta)^2 - 2 alpha beta.",
                 [(s * s + 2 * p, "Minus ki jagah plus."), (s * s - p, "2 alpha beta ki jagah alpha beta."),
                  (s * s, "Sirf (alpha+beta)^2 le liya.")],
                 [f"alpha + beta = -b/a = {fmt(s)}", f"alpha beta = c/a = {fmt(p)}",
                  f"alpha^2 + beta^2 = ({fmt(s)})^2 - 2({fmt(p)}) = {fmt(s * s)} - {fmt(2 * p)} = {fmt(ans)}"])


def g_logarithms(rng, d):
    b1, b2 = rng.sample([2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 2)
    e1, e2 = rng.randint(2, 8 if b1 < 4 else 5), rng.randint(2, 4)
    if d == "easy":
        neg = rng.random() < 0.4
        ans = -e1 if neg else e1
        arg = f"1/{b1 ** e1}" if neg else f"{b1 ** e1}"
        return build("logarithms", d, rng, f"Find log base {b1} of {arg}.", ans, f"{arg} = {b1}^{ans}.",
                     [(-ans, "Sign galat (reciprocal ka matlab negative power)."), (ans + 1, "Power ginne mein galti."), (b1, "Base ko hi answer maan liya.")],
                     [f"{arg} = {b1}^({ans})", f"log_{b1}({b1}^({ans})) = {ans}"])
    if d == "moderate":
        ans = e1 + e2
        return build("logarithms", d, rng, f"Find log_{b1}({b1 ** e1}) + log_{b2}({b2 ** e2}).", ans, "Har log alag se nikal kar add kiya.",
                     [(e1 * e2, "Add ki jagah multiply."), (abs(e1 - e2) if e1 != e2 else ans + 2, "Subtract kar diya."), (ans + 1, "Kisi ek power mein galti.")],
                     [f"log_{b1}({b1 ** e1}) = {e1}", f"log_{b2}({b2 ** e2}) = {e2}", f"Sum = {ans}"])
    base = rng.choice([2, 3, 5])
    e1, e2 = rng.sample(range(1, 9), 2)
    ans = Fraction(e1, e2)
    return build("logarithms", d, rng, f"Find log_{base ** e2}({base ** e1}).", ans,
                 "log_(a^q)(a^p) = p/q.",
                 [(Fraction(e2, e1), "p/q ulta likh diya."), (e1 * e2, "Divide ki jagah multiply."), (e1 - e2, "Subtract kar diya.")],
                 [f"{base ** e2} = {base}^{e2}, {base ** e1} = {base}^{e1}", f"log_({base}^{e2})({base}^{e1}) = {e1}/{e2} = {fmt(ans)}"])


def g_simple_interest(rng, d):
    P = rng.choice(_pick(d, range(500, 20001, 500), range(1200, 30001, 300), range(2400, 60001, 400)))
    R = rng.choice(_pick(d, [4, 5, 6, 8, 10], [3, 4, 6, 7, 8, 9, 12], [Fraction(15, 2), Fraction(25, 2), 7, 9, 11, Fraction(21, 2)]))
    R = Fraction(R)
    if d == "exam":
        months = rng.choice([6, 9, 15, 18, 20, 30, 42])
        T = Fraction(months, 12)
        stem = f"Find the simple interest on Rs {P} at {fmt(R)}% per annum for {months} months."
        wrong_t = Fraction(months)
        wrong_reason = "Months ko years mein convert nahi kiya."
    else:
        T = Fraction(rng.randint(2, 8))
        stem = f"Find the simple interest on Rs {P} at {fmt(R)}% per annum for {fmt(T)} years."
        wrong_t = T + 1
        wrong_reason = "Time ek saal zyada le liya."
    si = Fraction(P) * R * T / 100
    return build("simple_interest", d, rng, stem, si, "SI = PRT/100.",
                 [(Fraction(P) * R * wrong_t / 100, wrong_reason), (si + P, "Interest ki jagah Amount de diya."), (si / 2, "Rate ko aadha kar diya.")],
                 [f"P = {P}, R = {fmt(R)}%, T = {fmt(T)} years", f"SI = {P} x {fmt(R)} x {fmt(T)} / 100", f"SI = Rs {fmt(si)}"])


def g_compound_interest(rng, d):
    P = rng.choice(range(1000, 50001, 1000))
    R = rng.choice(_pick(d, [10, 20], [5, 10, 15, 20], [4, 5, 8, 10, 15, 20, 25]))
    n = _pick(d, 2, rng.choice([2, 3]), rng.choice([2, 3]))
    half = d == "exam" and rng.random() < 0.4
    if half:
        R = rng.choice([10, 20])
        n = 1 if rng.random() < 0.5 else 2
        periods, rate = 2 * n, Fraction(R, 2)
        stem = f"Find the compound interest on Rs {P} at {R}% per annum for {n} year(s), compounded half-yearly."
    else:
        periods, rate = n, Fraction(R)
        stem = f"Find the compound interest on Rs {P} at {R}% per annum for {n} years, compounded annually."
    amount = Fraction(P) * (1 + rate / 100) ** periods
    ci = amount - P
    si = Fraction(P * R * n, 100)
    wrong3 = Fraction(P) * (1 + Fraction(R, 100)) ** n - P if half else ci - Fraction(P * R, 100)
    return build("compound_interest", d, rng, stem, ci, "CI = P(1 + r/100)^t - P.",
                 [(si, "Simple interest nikal diya."), (amount, "Amount de diya, interest nahi."),
                  (wrong3, "Half-yearly mein rate aadha aur time dugna nahi kiya." if half else "Ek saal ka interest kam ginna.")],
                 [f"Rate per period = {fmt(rate)}%, periods = {periods}", f"A = {P}(1 + {fmt(rate)}/100)^{periods} = {fmt(amount)}",
                  f"CI = A - P = Rs {fmt(ci)}"])


def g_time_work(rng, d):
    if d == "exam":
        while True:
            x = rng.randint(4, 30)
            a = rng.randint(x + 1, 3 * x + 10)
            if (a * x) % (a - x) == 0:
                break
        b = a * x // (a - x)
        return build("time_work", d, rng, f"A and B together finish a work in {x} days. A alone can finish it in {a} days. In how many days can B alone finish it?",
                     b, "1/B = 1/x - 1/A.",
                     [(a - x, "Days ghata diye, rates ghatane the."), (a + x, "Days add kar diye."), (Fraction(a * x, a + x), "Plus laga diya (1/x + 1/A).")],
                     [f"B's 1-day work = 1/{x} - 1/{a} = {fmt(Fraction(1, x) - Fraction(1, a))}", f"B alone = {b} days"], unit=" days")
    pool = [(a, b) for a in range(3, 121) for b in range(a + 1, 181) if (d == "moderate" or (a * b) % (a + b) == 0)]
    a, b = rng.choice(pool)
    t = Fraction(a * b, a + b)
    return build("time_work", d, rng, f"A can finish a work in {a} days and B in {b} days. In how many days can they finish it together?",
                 t, "1/T = 1/A + 1/B, so T = AB/(A+B).",
                 [(Fraction(a + b, 2), "Dono ka simple average le liya."), (a + b, "Days add kar diye."), (Fraction(a * b, b - a), "Denominator mein (B-A) le liya.")],
                 [f"One day work: 1/{a} + 1/{b} = {fmt(Fraction(1, a) + Fraction(1, b))}", f"T = {a} x {b} / ({a} + {b}) = {fmt(t)} days"], unit=" days")


def g_speed(rng, d):
    if d == "easy":
        if rng.random() < 0.5:
            kmph = rng.choice(range(18, 721, 18))
            ans = Fraction(kmph * 5, 18)
            return build("speed_time_distance", d, rng, f"Convert {kmph} km/h into m/s.", ans, "km/h x 5/18 = m/s.",
                         [(Fraction(kmph * 18, 5), "18/5 se multiply kar diya (ye m/s -> km/h hai)."), (Fraction(kmph, 2), "Andaza lagaya."), (ans + 5, "Calculation galti.")],
                         [f"{kmph} x 5/18 = {fmt(ans)} m/s"], unit=" m/s")
        mps = rng.choice(range(5, 201, 5))
        ans = Fraction(mps * 18, 5)
        return build("speed_time_distance", d, rng, f"Convert {mps} m/s into km/h.", ans, "m/s x 18/5 = km/h.",
                     [(Fraction(mps * 5, 18), "5/18 se multiply kar diya."), (mps * 3, "Galat factor."), (ans + 2, "Calculation galti.")],
                     [f"{mps} x 18/5 = {fmt(ans)} km/h"], unit=" km/h")
    if d == "exam" and rng.random() < 0.5:
        v = rng.choice(range(36, 217, 18))
        L = rng.choice(range(100, 801, 20))
        t = Fraction(L) / Fraction(v * 5, 18)
        return build("speed_time_distance", d, rng, f"A train {L} m long runs at {v} km/h. How long will it take to cross a pole?", t,
                     "Time = length / speed (m/s).",
                     [(Fraction(L, v), "Speed ko m/s mein convert nahi kiya."), (Fraction(L) / Fraction(v * 18, 5), "Galat conversion factor (18/5)."), (t * 2, "Length do baar gin li.")],
                     [f"Speed = {v} x 5/18 = {fmt(Fraction(v * 5, 18))} m/s", f"Time = {L} / {fmt(Fraction(v * 5, 18))} = {fmt(t)} s"], unit=" s")
    x, y = rng.sample(range(10, 101, 2 if d == "moderate" else 3), 2)
    ans = Fraction(2 * x * y, x + y)
    return build("speed_time_distance", d, rng,
                 f"A person goes from P to Q at {x} km/h and returns from Q to P at {y} km/h. Find the average speed for the whole journey.",
                 ans, "Equal distances: average speed = 2xy/(x+y).",
                 [(Fraction(x + y, 2), "Simple average liya; distance equal ho to ye galat hai."), (Fraction(x * y, x + y), "2 se multiply bhool gaye."), (x + y, "Speeds add kar di.")],
                 [f"Avg speed = 2 x {x} x {y} / ({x} + {y})", f"= {2 * x * y} / {x + y} = {fmt(ans)} km/h"], unit=" km/h")


def g_percentage(rng, d):
    if d == "exam":
        a, b = rng.sample([x / 2 for x in range(5, 121, 5)], 2)
        a, b = (int(a) if a == int(a) else Fraction(a)), (int(b) if b == int(b) else Fraction(b))
        net = Fraction(a + b) - Fraction(a * b, 100)
        return build("percentage_profit_loss", d, rng, f"Two successive discounts of {a}% and {b}% are equivalent to a single discount of:",
                     net, "Net = a + b - ab/100.",
                     [(a + b, "Discounts seedhe add kar diye."), (Fraction(a + b) + Fraction(a * b, 100), "ab/100 add kar diya, ghatana tha."), (Fraction(a * b, 100), "Sirf ab/100 liya.")],
                     [f"Net discount = {a} + {b} - ({a} x {b})/100", f"= {a + b} - {fmt(Fraction(a * b, 100))} = {fmt(net)}%"], unit="%")
    cp = rng.choice(range(100, 5001, 50))
    pr = rng.choice(_pick(d, [5, 10, 20, 25, 50], [8, 12, 15, 18, 20, 30, 35], [5]))
    loss = d == "moderate" and rng.random() < 0.4
    sp = Fraction(cp * (100 - pr if loss else 100 + pr), 100)
    kind = "loss" if loss else "profit"
    return build("percentage_profit_loss", d, rng, f"An article costing Rs {cp} is sold at a {kind} of {pr}%. Find the selling price.",
                 sp, f"SP = CP x (100 {'-' if loss else '+'} {kind}%)/100.",
                 [(Fraction(cp * (100 + pr if loss else 100 - pr), 100), "Profit aur loss ulta le liya."), (cp + pr, "Percentage ko rupees maan liya."), (Fraction(cp * pr, 100), f"Sirf {kind} nikala.")],
                 [f"{kind.title()} = {pr}% of {cp} = {fmt(Fraction(cp * pr, 100))}", f"SP = {cp} {'-' if loss else '+'} {fmt(Fraction(cp * pr, 100))} = Rs {fmt(sp)}"])


SIN2 = {0: Fraction(0), 30: Fraction(1, 4), 45: Fraction(1, 2), 60: Fraction(3, 4), 90: Fraction(1)}
TAN2 = {0: Fraction(0), 30: Fraction(1, 3), 45: Fraction(1), 60: Fraction(3)}


def g_trig(rng, d):
    A, B = rng.choice([0, 30, 45, 60, 90]), rng.choice([0, 30, 45, 60, 90])
    p, q = rng.randint(1, 6), rng.randint(1, 6)
    if d == "easy":
        ans = p * SIN2[A] + q * (1 - SIN2[B])
        return build("trig_ratios", d, rng, f"Find the value of {p} sin^2({A}°) + {q} cos^2({B}°).", ans, "Standard values ke squares lagaye.",
                     [(p * SIN2[A] + q * SIN2[B], "cos^2 ki jagah sin^2 le liya."), (Fraction(p + q), "Har angle par sin^2 + cos^2 = 1 maan liya."),
                      (p * (1 - SIN2[A]) + q * SIN2[B], "sin aur cos ki values ulti.")],
                     [f"sin^2({A}°) = {fmt(SIN2[A])}", f"cos^2({B}°) = {fmt(1 - SIN2[B])}", f"{p}({fmt(SIN2[A])}) + {q}({fmt(1 - SIN2[B])}) = {fmt(ans)}"])
    A, C = rng.choice([30, 45, 60]), rng.choice([0, 30, 45, 60, 90])
    ans = p * TAN2[A] + SIN2[B] - q * (1 - SIN2[C])
    return build("trig_ratios", d, rng, f"Evaluate: {p} tan^2({A}°) + sin^2({B}°) - {q} cos^2({C}°).", ans, "Har term ki standard value sahi lagayi.",
                 [(p * TAN2[A] + SIN2[B] + q * (1 - SIN2[C]), "Last term ka sign galat."), (p / TAN2[A] + SIN2[B] - q * (1 - SIN2[C]), "tan^2 ki jagah cot^2 le liya."),
                  (p * TAN2[A] + SIN2[B] - q * SIN2[C], "cos^2 ki jagah sin^2.")],
                 [f"tan^2({A}°) = {fmt(TAN2[A])}", f"sin^2({B}°) = {fmt(SIN2[B])}", f"cos^2({C}°) = {fmt(1 - SIN2[C])}", f"Total = {fmt(ans)}"])


def g_heights(rng, d):
    dist = rng.choice(range(5, 201, 5))
    ang = rng.choice([30, 45, 60])
    if d == "exam" and rng.random() < 0.5:
        h = dist
        val = {45: f"{h}", 30: f"{h}sqrt3", 60: (f"{h // 3}sqrt3" if h % 3 == 0 else f"{h}/sqrt3")}
        wrong = {45: [f"{h}sqrt3", f"{h}/sqrt3", f"{2 * h}"], 30: [f"{h}/sqrt3", f"{h}", f"{2 * h}"], 60: [f"{h}sqrt3", f"{h}", f"{h}/2"]}
        return build("heights_distances", d, rng,
                     f"The angle of elevation of the top of a {h} m high tower from a point on the ground is {ang}°. How far is the point from the foot of the tower (in m)?",
                     val[ang], f"d = h / tan({ang}°) = h cot({ang}°).",
                     list(zip(wrong[ang], ["tan aur cot mix kar diye.", "Angle ki value galat li.", "Galat ratio lagaya."])),
                     [f"tan({ang}°) = {h} / d", f"d = {h} / tan({ang}°) = {val[ang]} m"], unit=" m")
    val = {45: f"{dist}", 60: f"{dist}sqrt3", 30: (f"{dist // 3}sqrt3" if dist % 3 == 0 else f"{dist}/sqrt3")}
    ans = val[ang]
    wrong_map = {45: [f"{dist}sqrt3", f"{dist}/sqrt3", f"{dist}sqrt2"], 60: [f"{dist}/sqrt3", f"{dist}", f"{2 * dist}"],
                 30: [f"{dist}sqrt3", f"{dist}", f"{dist}/2"]}
    reasons = ["tan ki jagah galat ratio (cot) laga diya.", "Angle ki standard value galat li.", "sin/cos laga diya, tan lagana tha."]
    return build("heights_distances", d, rng,
                 f"From a point {dist} m away from the foot of a tower, the angle of elevation of the top is {ang}°. Find the height of the tower (in m).",
                 ans, f"h = d tan({ang}°).", list(zip(wrong_map[ang], reasons)),
                 [f"tan({ang}°) = height / distance", f"h = {dist} x tan({ang}°)", f"h = {ans} m"], unit=" m")


TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25)]


def g_coordinates(rng, d):
    dx, dy, h = rng.choice(TRIPLES[: _pick(d, 2, 4, 6)])
    x1, y1 = rng.randint(-6, 6), rng.randint(-6, 6)
    sx, sy = rng.choice([1, -1]), rng.choice([1, -1])
    x2, y2 = x1 + sx * dx, y1 + sy * dy
    return build("coordinate_basics", d, rng, f"Find the distance between the points ({x1}, {y1}) and ({x2}, {y2}).",
                 h, "Distance formula.",
                 [(dx + dy, "Differences seedhe add kar diye."), (h * h, "Square root lena bhool gaye."), (abs(dx - dy), "Differences subtract kar diye.")],
                 [f"x2 - x1 = {x2 - x1}, y2 - y1 = {y2 - y1}", f"d = sqrt({(x2 - x1) ** 2} + {(y2 - y1) ** 2}) = sqrt({h * h}) = {h}"], unit=" units")


def g_lines(rng, d):
    if d == "easy":
        x1, y1 = rng.randint(-5, 5), rng.randint(-5, 5)
        dx = rng.choice([1, 2, 3, 4, -2, -3])
        dy = rng.randint(-6, 6)
        m = Fraction(dy, dx)
        return build("straight_lines", d, rng, f"Find the slope of the line through ({x1}, {y1}) and ({x1 + dx}, {y1 + dy}).",
                     m, "m = (y2 - y1)/(x2 - x1).",
                     [(Fraction(dx, dy) if dy else Fraction(99), "Formula ulta (x/y) laga diya."), (-m if m else Fraction(1), "Sign galat."), (m + 1, "Calculation galti.")],
                     [f"m = ({y1 + dy} - {y1}) / ({x1 + dx} - {x1}) = {dy}/{dx} = {fmt(m)}"])
    a, b, h = rng.choice(TRIPLES[:4])
    x1, y1 = rng.randint(-4, 4), rng.randint(-4, 4)
    k = rng.randint(1, 4)
    c = k * h - (a * x1 + b * y1)
    return build("straight_lines", d, rng, f"Find the perpendicular distance of the point ({x1}, {y1}) from the line {a}x + {b}y {'+' if c >= 0 else '-'} {abs(c)} = 0.",
                 k, "|ax1 + by1 + c| / sqrt(a^2 + b^2).",
                 [(k * h, "sqrt(a^2 + b^2) se divide karna bhool gaye."), (Fraction(k * h, a + b), "sqrt(a^2+b^2) ki jagah (a+b) se divide kiya."), (k + 1, "Calculation galti.")],
                 [f"|{a}({x1}) + {b}({y1}) + ({c})| = {k * h}", f"sqrt({a}^2 + {b}^2) = {h}", f"Distance = {k * h}/{h} = {k}"], unit=" units")


def g_circles(rng, d):
    h, k = rng.randint(-6, 6), rng.randint(-6, 6)
    r = rng.randint(1, 7)
    g, f = -h, -k
    c = h * h + k * k - r * r
    eq = f"x^2 + y^2 {'+' if 2 * g >= 0 else '-'} {abs(2 * g)}x {'+' if 2 * f >= 0 else '-'} {abs(2 * f)}y {'+' if c >= 0 else '-'} {abs(c)} = 0"
    return build("circles", d, rng, f"Find the radius of the circle {eq}.", r, "r = sqrt(g^2 + f^2 - c).",
                 [(r * r, "Square root lena bhool gaye."), (abs(c) if abs(c) != r else r + 2, "Constant term ko radius maan liya."),
                  (int(math.isqrt(abs(h * h + k * k + c))) if math.isqrt(abs(h * h + k * k + c)) != r else r + 1, "c ka sign galat liya.")],
                 [f"2g = {2 * g}, 2f = {2 * f}, c = {c} => centre ({h}, {k})", f"r = sqrt({g}^2 + {f}^2 - ({c})) = sqrt({r * r}) = {r}"])


def g_statistics(rng, d):
    n = _pick(d, 5, 7, 8)
    data = sorted(rng.sample(range(2, 60), n))
    if d == "exam":
        med = Fraction(data[n // 2 - 1] + data[n // 2], 2)
        shuffled = data[:]
        rng.shuffle(shuffled)
        return build("statistics", d, rng, f"Find the median of: {', '.join(map(str, shuffled))}.", med,
                     "Even n: median = average of n/2-th and (n/2+1)-th terms after sorting.",
                     [(Fraction(shuffled[n // 2 - 1] + shuffled[n // 2], 2), "Data ko sort kiye bina beech ke terms le liye."),
                      (Fraction(sum(data), n), "Mean nikal diya."), (data[n // 2], "Sirf ek middle term liya.")],
                     [f"Sorted: {', '.join(map(str, data))}", f"n = {n} (even), middle terms = {data[n // 2 - 1]}, {data[n // 2]}", f"Median = {fmt(med)}"])
    total = sum(data)
    mean = Fraction(total, n)
    return build("statistics", d, rng, f"Find the mean of: {', '.join(map(str, data))}.", mean, "Mean = sum / n.",
                 [(Fraction(total, n - 1), "n ginne mein galti."), (data[n // 2], "Median le liya."), (mean + 1, "Sum mein galti.")],
                 [f"Sum = {total}", f"n = {n}", f"Mean = {total}/{n} = {fmt(mean)}"])


def g_probability(rng, d):
    if d == "easy":
        if rng.random() < 0.5:
            n = rng.randint(2, 7)
            ans = 1 - Fraction(1, 2 ** n)
            return build("probability", d, rng, f"{n} fair coins are tossed. Find the probability of getting at least one head.", ans,
                         "P(at least one) = 1 - P(none).",
                         [(Fraction(1, 2 ** n), "Sirf 'no head' ki probability."), (Fraction(n, 2 ** n), "Exactly one head ki tarah gina."), (Fraction(1, 2), "Ek coin ki tarah socha.")],
                         [f"Total outcomes = 2^{n} = {2 ** n}", f"P(no head) = 1/{2 ** n}", f"P(at least one head) = 1 - 1/{2 ** n} = {fmt(ans)}"])
        faces = rng.choice([6, 8, 10, 12, 20])
        k = rng.randint(1, faces - 2)
        ans = Fraction(faces - k, faces)
        return build("probability", d, rng, f"A fair die numbered 1 to {faces} is rolled once. Find the probability that the number shown is greater than {k}.", ans,
                     "Favourable / total.",
                     [(Fraction(k, faces), "'k ya kam' ki probability nikal di."), (Fraction(faces - k - 1, faces) if faces - k - 1 else Fraction(1, faces + 1), "k ko bhi favourable se hata diya do baar."),
                      (Fraction(faces - k + 1, faces), "k ko bhi favourable mein gin liya.")],
                     [f"Favourable numbers: {k + 1} to {faces} = {faces - k}", f"P = {faces - k}/{faces} = {fmt(ans)}"])
    if rng.random() < 0.6:
        r, b = rng.randint(3, 15), rng.randint(2, 15)
        if d == "exam":
            ans = Fraction(r, r + b) * Fraction(r - 1, r + b - 1)
            return build("probability", d, rng, f"A bag has {r} red and {b} blue balls. Two balls are drawn one after another without replacement. Find the probability that both are red.",
                         ans, "Multiplication theorem: P(R1 n R2) = P(R1) x P(R2 | R1).",
                         [(Fraction(r, r + b) ** 2, "With replacement maan liya."), (Fraction(r, r + b) * Fraction(r - 1, r + b), "Doosre draw mein total kam nahi kiya."),
                          (Fraction(2 * r, r + b) if 2 * r < r + b else Fraction(r - 1, r + b - 1), "Probabilities galat tareeke se joda.")],
                         [f"P(first red) = {r}/{r + b}", f"P(second red | first red) = {r - 1}/{r + b - 1}", f"P = {r}/{r + b} x {r - 1}/{r + b - 1} = {fmt(ans)}"])
        ans = Fraction(r, r + b)
        return build("probability", d, rng, f"A bag has {r} red and {b} blue balls. One ball is drawn at random. Find the probability that it is red.", ans,
                     "Favourable / total.",
                     [(Fraction(b, r + b), "Blue ki probability nikal di."), (Fraction(r, b), "Total ki jagah blue se divide kiya."), (Fraction(1, 2), "Do hi rang hain to 1/2 maan liya.")],
                     [f"Total balls = {r} + {b} = {r + b}", f"P(red) = {r}/{r + b} = {fmt(ans)}"])
    s = rng.randint(3, 11)
    fav = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s)
    ans = Fraction(fav, 36)
    if d == "exam":
        fav2 = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s or a == b)
        ans = Fraction(fav2, 36)
        both = sum(1 for a in range(1, 7) if 2 * a == s)
        return build("probability", d, rng, f"Two dice are thrown. Find the probability that the sum is {s} or both dice show the same number.", ans,
                     "Addition theorem: P(A u B) = P(A) + P(B) - P(A n B).",
                     [(Fraction(fav + 6, 36), "Common case (A n B) ghatana bhool gaye." if both else "Overlap ki jaanch galat."),
                      (Fraction(fav, 36), "Sirf pehli condition gini."), (Fraction(fav * 6, 36 * 36), "Multiply kar diya (independent maan liya).")],
                     [f"A: sum = {s}, n(A) = {fav}", "B: doublets, n(B) = 6", f"A n B: n = {both}", f"P = ({fav} + 6 - {both})/36 = {fmt(ans)}"])
    return build("probability", d, rng, f"Two fair dice are thrown. Find the probability that the sum is {s}.", ans, "Favourable / 36.",
                 [(Fraction(fav, 12), "Total outcomes 12 maan liye."), (Fraction(1, 11), "Har sum ko equally likely maan liya."), (Fraction(fav + 1, 36), "Ek pair zyada gin liya.")],
                 [f"Total outcomes = 6 x 6 = 36", f"Pairs with sum {s}: {fav}", f"P = {fav}/36 = {fmt(ans)}"])


def g_ap(rng, d):
    a, dd = rng.randint(-10, 15), rng.choice([x for x in range(-6, 9) if x != 0])
    n = rng.randint(8, _pick(d, 15, 25, 40))
    if d == "easy":
        ans = a + (n - 1) * dd
        return build("arithmetic_progression", d, rng, f"Find the {n}th term of the AP: {a}, {a + dd}, {a + 2 * dd}, ...", ans, "a_n = a + (n-1)d.",
                     [(a + n * dd, "(n-1)d ki jagah nd le liya."), (a + (n - 2) * dd, "n ginne mein galti."), (n * dd, "First term bhool gaye.")],
                     [f"a = {a}, d = {dd}", f"a_{n} = {a} + ({n}-1)({dd}) = {ans}"])
    ans = n * (2 * a + (n - 1) * dd) // 2
    return build("arithmetic_progression", d, rng, f"Find the sum of the first {n} terms of the AP: {a}, {a + dd}, {a + 2 * dd}, ...", ans, "S_n = n/2 [2a + (n-1)d].",
                 [(n * (2 * a + n * dd) // 2, "(n-1)d ki jagah nd."), (n * (a + (n - 1) * dd) // 2 if n * (a + (n - 1) * dd) % 2 == 0 else ans + dd, "2a ki jagah a liya."),
                  (n * (2 * a + (n - 1) * dd), "n/2 ki jagah n se multiply.")],
                 [f"a = {a}, d = {dd}, n = {n}", f"S = {n}/2 [2({a}) + ({n}-1)({dd})]", f"= {n}/2 x {2 * a + (n - 1) * dd} = {ans}"])


def g_gp(rng, d):
    a, r = rng.randint(1, 9), rng.choice([2, 3, 4] if d != "easy" else [2, 3])
    n = rng.randint(3, _pick(d, 7, 8, 9))
    if d == "easy":
        ans = a * r ** (n - 1)
        return build("geometric_progression", d, rng, f"Find the {n}th term of the GP: {a}, {a * r}, {a * r * r}, ...", ans, "a_n = a r^(n-1).",
                     [(a * r ** n, "r^(n-1) ki jagah r^n."), (a * r * (n - 1), "Multiply kar diya, power lagani thi."), (a * r ** (n - 2), "Power ek kam.")],
                     [f"a = {a}, r = {r}", f"a_{n} = {a} x {r}^{n - 1} = {ans}"])
    ans = a * (r ** n - 1) // (r - 1)
    return build("geometric_progression", d, rng, f"Find the sum of the first {n} terms of the GP: {a}, {a * r}, {a * r * r}, ...", ans, "S_n = a(r^n - 1)/(r - 1).",
                 [(a * (r ** (n + 1) - 1) // (r - 1), "n ki jagah n+1."), (a * r ** (n - 1), "Sirf nth term."), (a * (r ** n - 1), "(r - 1) se divide bhool gaye." if r != 2 else "Galat formula.")],
                 [f"a = {a}, r = {r}, n = {n}", f"S = {a}({r}^{n} - 1)/({r} - 1) = {a} x {r ** n - 1}/{r - 1} = {ans}"])


def g_hp(rng, d):
    a, b = rng.sample(range(2, _pick(d, 25, 41, 61)), 2)
    hm = Fraction(2 * a * b, a + b)
    return build("harmonic_progression", d, rng, f"Find the harmonic mean of {a} and {b}.", hm, "HM = 2ab/(a+b).",
                 [(Fraction(a + b, 2), "AM nikal diya."), (Fraction(a * b, a + b), "2 se multiply bhool gaye."), (Fraction(2 * (a + b), a * b) if Fraction(2 * (a + b), a * b) != hm else hm + 1, "Formula ulta.")],
                 [f"HM = 2 x {a} x {b} / ({a} + {b}) = {2 * a * b}/{a + b} = {fmt(hm)}"])


def g_series(rng, d):
    n = rng.randint(5, 80)
    kind = rng.choice(_pick(d, ["n", "odd"], ["sq", "n"], ["cube", "sq"]))
    if kind == "n":
        ans = n * (n + 1) // 2
        return build("special_series", d, rng, f"Find 1 + 2 + 3 + ... + {n}.", ans, "Sum = n(n+1)/2.",
                     [(n * (n - 1) // 2, "n(n-1)/2 le liya."), (n * (n + 1), "2 se divide bhool gaye."), (n * n, "Odd numbers ka formula laga diya.")],
                     [f"{n} x {n + 1} / 2 = {ans}"])
    if kind == "odd":
        ans = n * n
        return build("special_series", d, rng, f"Find the sum of the first {n} odd natural numbers.", ans, "Sum of first n odd numbers = n^2.",
                     [(n * (n + 1) // 2, "Natural numbers ka formula laga diya."), (n * (n + 1), "Even numbers ka formula laga diya."), ((2 * n - 1), "Sirf last term le liya.")],
                     [f"1 + 3 + ... + {2 * n - 1} = {n}^2 = {ans}"])
    if kind == "cube":
        ans = (n * (n + 1) // 2) ** 2
        return build("special_series", d, rng, f"Find 1^3 + 2^3 + ... + {n}^3.", ans, "Sum of cubes = [n(n+1)/2]^2.",
                     [(n * (n + 1) // 2, "Square karna bhool gaye."), (n * (n + 1) * (2 * n + 1) // 6, "Sum of squares ka formula laga diya."), (ans - n, "Calculation galti.")],
                     [f"n(n+1)/2 = {n}x{n + 1}/2 = {n * (n + 1) // 2}", f"Square: {ans}"])
    ans = n * (n + 1) * (2 * n + 1) // 6
    return build("special_series", d, rng, f"Find 1^2 + 2^2 + ... + {n}^2.", ans, "Sum of squares = n(n+1)(2n+1)/6.",
                 [((n * (n + 1) // 2) ** 2, "Cubes ka formula laga diya."), (n * (n + 1) // 2, "Sirf natural numbers ka sum."), (n * (n + 1) * (2 * n + 1) // 3, "6 ki jagah 3 se divide.")],
                 [f"n = {n}", f"{n} x {n + 1} x {2 * n + 1} / 6 = {ans}"])


def g_pnc(rng, d):
    if d == "easy" and rng.random() < 0.5:
        n = rng.randint(5, 60)
        ans = math.comb(n, 2)
        return build("permutations_combinations", d, rng, f"In a party, each of {n} people shakes hands with every other person exactly once. How many handshakes take place?",
                     ans, "Har handshake 2 logon ka chunav hai: nC2.",
                     [(n * (n - 1), "2 se divide bhool gaye (har handshake do baar gina)."), (n * n, "Khud se bhi haath milaya."), (math.comb(n, 2) + n, "Extra n jod diya.")],
                     [f"{n}C2 = {n} x {n - 1} / 2 = {ans}"])
    n = rng.randint(5, _pick(d, 14, 18, 20))
    r = rng.randint(2, min(6, n - 2))
    if d == "exam":
        ans = math.perm(n, r)
        return build("permutations_combinations", d, rng, f"In how many ways can {r} different prizes be given to {n} students if each student gets at most one prize?",
                     ans, "Order matters (different prizes) -> nPr.",
                     [(math.comb(n, r), "Combination le liya; prizes alag hain to order matter karta hai."), (n ** r, "Repetition allow kar di."), (math.perm(n, r - 1), "r ek kam.")],
                     [f"nPr = {n}!/({n}-{r})!", f"= {' x '.join(str(n - i) for i in range(r))} = {ans}"])
    ans = math.comb(n, r)
    return build("permutations_combinations", d, rng, f"In how many ways can a committee of {r} be chosen from {n} people?", ans, "Order matter nahi -> nCr.",
                 [(math.perm(n, r), "Permutation le liya; committee mein order matter nahi karta."), (math.comb(n, r - 1), "r ek kam."), (n * r, "Seedha multiply.")],
                 [f"{n}C{r} = {n}! / ({r}! x {n - r}!)", f"= {ans}"])


def g_binomial(rng, d):
    n = rng.randint(4, _pick(d, 16, 10, 12))
    r = rng.randint(1, n - 1)
    if d == "easy":
        ans = math.comb(n, r)
        return build("binomial_theorem", d, rng, f"Find the coefficient of x^{r} in (1 + x)^{n}.", ans, "Coefficient = nCr.",
                     [(math.perm(n, r), "nPr le liya."), (math.comb(n, r) * r, "r se multiply kar diya."), (n * r, "Seedha multiply.")],
                     [f"T(r+1) = {n}C{r} x^{r}", f"{n}C{r} = {ans}"])
    k = rng.choice([2, 3, 4, 5])
    ans = math.comb(n, r) * k ** (n - r)
    return build("binomial_theorem", d, rng, f"Find the coefficient of x^{r} in (x + {k})^{n}.", ans, f"x^{r} ka coefficient nCr k^(n-r).",
                 [(math.comb(n, r) * k ** r, f"{k} ki power r le li; x^{r} ke saath {k}^(n-r) aata hai."), (math.comb(n, r), f"{k} ki power bhool gaye."),
                  (math.comb(n, r) * k, "Power ki jagah multiply.")],
                 [f"(x + {k})^{n}: term = {n}C{n - r} x^{r} {k}^{n - r}", f"= {math.comb(n, r)} x {k ** (n - r)} = {ans}"])


def _det3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def g_determinants(rng, d):
    if d == "easy":
        a, b, c, e = (rng.randint(-6, 9) for _ in range(4))
        ans = a * e - b * c
        return build("determinants", d, rng, f"Find the determinant of the matrix [[{a}, {b}], [{c}, {e}]].", ans, "ad - bc.",
                     [(a * e + b * c, "Minus ki jagah plus."), (b * c - a * e, "Order ulta."), (a * b - c * e, "Galat diagonal.")],
                     [f"|A| = ({a})({e}) - ({b})({c}) = {a * e} - {b * c} = {ans}"])
    lim = _pick(d, 3, 3, 5)
    m = [[rng.randint(-lim, lim) for _ in range(3)] for _ in range(3)]
    ans = _det3(m)
    wrong = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) + m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
             + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    diag = m[0][0] * m[1][1] * m[2][2]
    return build("determinants", d, rng, f"Find the determinant of [[{m[0][0]}, {m[0][1]}, {m[0][2]}], [{m[1][0]}, {m[1][1]}, {m[1][2]}], [{m[2][0]}, {m[2][1]}, {m[2][2]}]].",
                 ans, "First row expansion with sign pattern + - +.",
                 [(wrong, "Middle term ka sign (-) bhool gaye."), (diag, "Sirf main diagonal multiply kiya."), (-ans if ans else 1, "Overall sign galat.")],
                 [f"= {m[0][0]}({m[1][1]}x{m[2][2]} - {m[1][2]}x{m[2][1]}) - {m[0][1]}({m[1][0]}x{m[2][2]} - {m[1][2]}x{m[2][0]}) + {m[0][2]}({m[1][0]}x{m[2][1]} - {m[1][1]}x{m[2][0]})",
                  f"= {ans}"])


def g_matrices(rng, d):
    a, b, c, e = (rng.randint(1, 6) for _ in range(4))
    det = a * e - b * c
    if det == 0:
        e += 1
        det = a * e - b * c
    k = rng.choice([2, 3])
    if d == "exam":
        ans = Fraction(1, det)
        return build("matrices", d, rng, f"If A = [[{a}, {b}], [{c}, {e}]], find |A^(-1)|.", ans, "|A^(-1)| = 1/|A|.",
                     [(Fraction(det), "|A| hi likh diya."), (Fraction(-1, det), "Sign galat."), (Fraction(1, det * det), "Square kar diya.")],
                     [f"|A| = {a}x{e} - {b}x{c} = {det}", f"|A^(-1)| = 1/{det}"])
    ans = k * k * det
    return build("matrices", d, rng, f"If A = [[{a}, {b}], [{c}, {e}]], find |{k}A|.", ans, "|kA| = k^n |A|, n = 2.",
                 [(k * det, "k^2 ki jagah k se multiply."), (det, "k ignore kar diya."), (k ** 3 * det, "n = 3 maan liya.")],
                 [f"|A| = {det}", f"|{k}A| = {k}^2 x {det} = {ans}"])


def g_complex(rng, d):
    if d == "easy":
        n = rng.randint(5, 999)
        vals = {0: "1", 1: "i", 2: "-1", 3: "-i"}
        ans = vals[n % 4]
        others = [v for v in vals.values() if v != ans]
        return build("complex_numbers", d, rng, f"Find the value of i^{n}.", ans, f"{n} mod 4 = {n % 4}.",
                     [(o, "Remainder (n mod 4) galat nikala.") for o in others], [f"i^4 = 1, so i^{n} = i^({n} mod 4) = i^{n % 4} = {ans}"])
    (a, b, h1), (c, e, h2) = rng.choice(TRIPLES), rng.choice(TRIPLES)
    k1, k2 = rng.randint(1, 3), rng.randint(1, 3)
    a, b, h1, c, e, h2 = a * k1, b * k1, h1 * k1, c * k2, e * k2, h2 * k2
    if rng.random() < 0.5:
        a, b = b, a
    ans = h1 * h2
    return build("complex_numbers", d, rng, f"Find |({a} + {b}i)({c} - {e}i)|.", ans, "|z1 z2| = |z1| |z2|.",
                 [(h1 + h2, "Moduli add kar diye."), (ans * ans, "Square root nahi liya."), (a * c + b * e, "Real parts multiply kar diye.")],
                 [f"|{a} + {b}i| = sqrt({a * a} + {b * b}) = {h1}", f"|{c} - {e}i| = {h2}", f"Product = {ans}"])


def g_limits(rng, d):
    if d == "moderate" and rng.random() < 0.5:
        k, m = rng.randint(2, 25), rng.randint(1, 9)
        ans = Fraction(k, m)
        return build("limits", d, rng, f"Evaluate lim (x -> 0) sin({k}x) / ({m}x)." if m > 1 else f"Evaluate lim (x -> 0) sin({k}x) / x.", ans,
                     "lim sin(kx)/(kx) = 1, so sin(kx)/(mx) -> k/m.",
                     [(Fraction(m, k), "k/m ulta."), (Fraction(1), "Seedha 1 maan liya."), (Fraction(0), "sin 0 = 0 dekh kar 0 likh diya.")],
                     [f"sin({k}x)/({m}x) = ({k}/{m}) x sin({k}x)/({k}x)", f"-> {k}/{m} x 1 = {fmt(ans)}"])
    a, n = rng.randint(1, 9), rng.randint(2, _pick(d, 7, 7, 9))
    if d == "exam":
        m = rng.choice([x for x in range(2, 7) if x != n])
        ans = Fraction(n, m) * Fraction(a) ** (n - m)
        return build("limits", d, rng, f"Evaluate lim (x -> {a}) (x^{n} - {a}^{n}) / (x^{m} - {a}^{m}).", ans, "Divide num & den by (x - a): (n a^(n-1))/(m a^(m-1)).",
                     [(Fraction(m, n) * Fraction(a) ** (n - m), "n/m ulta."), (Fraction(n, m), "a ki power bhool gaye."), (Fraction(n, m) * Fraction(a) ** (m - n) if a != 1 else Fraction(n + m), "Power ka sign ulta.")],
                     [f"Numerator ~ {n}({a})^{n - 1}, denominator ~ {m}({a})^{m - 1}", f"Answer = ({n}/{m}) x {a}^({n - m}) = {fmt(ans)}"])
    ans = n * a ** (n - 1)
    return build("limits", d, rng, f"Evaluate lim (x -> {a}) (x^{n} - {a ** n}) / (x - {a}).", ans, "Standard limit n a^(n-1).",
                 [(a ** (n - 1) if a ** (n - 1) != ans else ans + n, "n se multiply bhool gaye."), (n * a ** n if a != 1 else n + 1, "Power (n-1) ki jagah n."),
                  ((n - 1) * a ** (n - 1), "Coefficient galat.")],
                 [f"{a ** n} = {a}^{n}", f"lim = n a^(n-1) = {n} x {a}^{n - 1} = {ans}"])


def g_differentiation(rng, d):
    a, b, c = rng.randint(1, 5), rng.randint(-6, 6), rng.randint(-9, 9)
    x0 = rng.randint(-3, 3)
    if d == "easy":
        ans = 2 * a * x0 + b
        return build("differentiation", d, rng, f"If f(x) = {a}x^2 {'+' if b >= 0 else '-'} {abs(b)}x {'+' if c >= 0 else '-'} {abs(c)}, find f'({x0}).", ans,
                     "f'(x) = 2ax + b.",
                     [(a * x0 * x0 + b * x0 + c, "f(x0) nikal diya, derivative nahi."), (a * x0 + b, "Power rule mein 2 bhool gaye."), (2 * a * x0, "b ka derivative chhod diya.")],
                     [f"f'(x) = {2 * a}x + ({b})", f"f'({x0}) = {2 * a}({x0}) + ({b}) = {ans}"])
    ans = 3 * a * x0 * x0 + 2 * b * x0
    return build("differentiation", d, rng, f"If y = {a}x^3 {'+' if b >= 0 else '-'} {abs(b)}x^2 {'+' if c >= 0 else '-'} {abs(c)}, find dy/dx at x = {x0}.", ans,
                 "Power rule term by term.",
                 [(a * x0 ** 3 + b * x0 * x0 + c, "y ki value nikal di."), (3 * a * x0 * x0 + b * x0, "x^2 ka derivative 2x ki jagah x."), (3 * a * x0 * x0 + 2 * b * x0 + c, "Constant ka derivative 0 nahi kiya.")],
                 [f"dy/dx = {3 * a}x^2 + {2 * b}x", f"At x = {x0}: {3 * a}({x0 * x0}) + {2 * b}({x0}) = {ans}"])


def g_definite(rng, d):
    a = rng.randint(0, 2)
    b = a + rng.randint(1, 3)
    p, q = rng.randint(1, 4), rng.randint(0, 5)
    # integral of (3p x^2 + 2q x) dx = p x^3 + q x^2
    F = lambda x: p * x ** 3 + q * x * x  # noqa: E731
    ans = F(b) - F(a)
    return build("definite_integrals", d, rng, f"Evaluate the integral of ({3 * p}x^2 + {2 * q}x) dx from {a} to {b}.", ans, "F(b) - F(a).",
                 [(F(b), "Lower limit ka F(a) ghatana bhool gaye." if a else "Antiderivative mein galti."),
                  (3 * p * b * b + 2 * q * b - (3 * p * a * a + 2 * q * a), "Integrate ki jagah function hi put kar diya."), (F(b) + F(a), "F(a) add kar diya.")],
                 [f"Antiderivative F(x) = {p}x^3 + {q}x^2", f"F({b}) = {F(b)}, F({a}) = {F(a)}", f"Answer = {ans}"])


def g_area(rng, d):
    a = rng.randint(1, 15)
    k = rng.randint(1, _pick(d, 4, 6, 9))
    ans = Fraction(k * a ** 3, 3)
    curve = "x^2" if k == 1 else f"{k}x^2"
    return build("area_under_curves", d, rng, f"Find the area bounded by y = {curve}, the x-axis and the lines x = 0 and x = {a}.", ans,
                 "Area = integral of kx^2 from 0 to a = k a^3/3.",
                 [(Fraction(k * a * a), "Integrate nahi kiya, sirf y(a) liya."), (Fraction(k * a ** 3, 2), "x^3/3 ki jagah x^3/2."), (Fraction(k * a ** 3), "3 se divide bhool gaye.")],
                 [f"A = integral_0^{a} {curve} dx = [{k}x^3/3]_0^{a}", f"= {k * a ** 3}/3 = {fmt(ans)} sq units"], unit=" sq units")


def g_aod(rng, d):
    b = rng.choice(range(2, 41, 2))
    c = rng.randint(-20, 20)
    x0 = Fraction(b, 2)
    ans = -x0 * x0 + b * x0 + c
    return build("applications_of_derivatives", d, rng, f"Find the maximum value of f(x) = -x^2 + {b}x {'+' if c >= 0 else '-'} {abs(c)}.", ans, "f'(x) = 0 at x = b/2; f''<0 so maximum.",
                 [(x0, "x ki value de di, f(x) ki nahi."), (c, "Sirf constant le liya."), (ans + x0 * x0, "Square term ka sign galat.")],
                 [f"f'(x) = -2x + {b} = 0 => x = {fmt(x0)}", "f''(x) = -2 < 0 => maximum", f"f({fmt(x0)}) = {fmt(ans)}"])


def g_vectors(rng, d):
    a = [rng.randint(-5, 5) for _ in range(3)]
    b = [rng.randint(-5, 5) for _ in range(3)]
    ans = sum(x * y for x, y in zip(a, b))
    v = lambda u: f"{u[0]}i {'+' if u[1] >= 0 else '-'} {abs(u[1])}j {'+' if u[2] >= 0 else '-'} {abs(u[2])}k"  # noqa: E731
    return build("vectors", d, rng, f"Find a . b where a = {v(a)} and b = {v(b)}.", ans, "a.b = a1b1 + a2b2 + a3b3.",
                 [(sum(a) * sum(b), "Components ka sum multiply kar diya."), (sum(abs(x * y) for x, y in zip(a, b)), "Negative signs ignore kar diye."), (ans + 1 if ans != -1 else 3, "Calculation galti.")],
                 [f"a.b = ({a[0]})({b[0]}) + ({a[1]})({b[1]}) + ({a[2]})({b[2]})", f"= {a[0] * b[0]} + {a[1] * b[1]} + {a[2] * b[2]} = {ans}"])


def g_dynamics(rng, d):
    u = rng.choice(range(10, 201, 5))
    th = rng.choice([15, 30, 45, 75])
    kind = rng.choice(_pick(d, ["range"], ["range", "height"], ["range", "height", "time"]))
    if kind == "time":
        th = rng.choice([30, 90])
        s = Fraction(1, 2) if th == 30 else Fraction(1)
        ans = 2 * u * s / 10
        return build("dynamics", d, rng, f"A projectile is fired with speed {u} m/s at {th}° to the horizontal. Find its time of flight (g = 10 m/s^2).", ans,
                     "T = 2u sin(theta)/g.",
                     [(u * s / 10, "2 se multiply bhool gaye."), (2 * u / 10, "sin(theta) bhool gaye." if s != 1 else "Galat formula."), (ans * 2, "Galat factor.")],
                     [f"T = 2 x {u} x sin{th}° / 10 = {fmt(ans)} s"], unit=" s")
    if kind == "height":
        th = rng.choice([30, 90])
        s2 = Fraction(1, 4) if th == 30 else Fraction(1)
        ans = u * u * s2 / 20
        return build("dynamics", d, rng, f"A projectile is fired with speed {u} m/s at {th}° to the horizontal. Find the maximum height reached (g = 10 m/s^2).", ans,
                     "H = u^2 sin^2(theta)/(2g).",
                     [(u * u * s2 / 10, "2g ki jagah g se divide."), (u * u * (s2 if s2 == 1 else Fraction(1, 2)) / 20 if s2 != 1 else ans * 2, "sin^2 ki jagah sin liya."), (u * s2 / 20, "u ka square bhool gaye.")],
                     [f"H = {u}^2 x sin^2({th}°) / (2 x 10) = {u * u} x {fmt(s2)} / 20 = {fmt(ans)} m"], unit=" m")
    if th in (30, 60):
        val = Fraction(u * u, 20)
        ans = f"{fmt(val)}sqrt3"
        return build("dynamics", d, rng, f"A projectile is fired with speed {u} m/s at {th}° to the horizontal. Find its range (g = 10 m/s^2).", ans,
                     f"R = u^2 sin(2 theta)/g = u^2 sin {2 * th}°/g.",
                     [(f"{fmt(Fraction(u * u, 20))}", "sin 60° ki jagah 1/2 le liya."), (f"{fmt(Fraction(u * u, 10))}", "sin(2 theta) ko 1 maan liya."), (f"{fmt(Fraction(u * u, 10))}sqrt3", "2 se divide bhool gaye.")],
                     [f"R = {u}^2 x sin {2 * th}° / 10", f"= {u * u} x (sqrt3/2) / 10 = {ans} m"], unit=" m")
    s2 = {15: Fraction(1, 2), 45: Fraction(1), 75: Fraction(1, 2)}[th]
    ans = Fraction(u * u, 10) * s2
    return build("dynamics", d, rng, f"A projectile is fired with speed {u} m/s at {th}° to the horizontal. Find its range (g = 10 m/s^2).", ans,
                 "R = u^2 sin(2 theta)/g.",
                 [(Fraction(u * u, 10) * (Fraction(1, 2) if th == 45 else Fraction(1)), "sin(2 theta) ki galat value li."), (Fraction(u * u, 20) * s2, "2g se divide kar diya (max height ka formula jaisa)."),
                  (Fraction(u, 10) * s2, "u ka square bhool gaye.")],
                 [f"2 theta = {2 * th}°, sin {2 * th}° = {fmt(s2)}", f"R = {u * u} x {fmt(s2)} / 10 = {fmt(ans)} m"], unit=" m")


def g_statics(rng, d):
    if d == "easy":
        p, q, r = rng.choice(TRIPLES)
        k = rng.randint(1, 12)
        p, q, r = p * k, q * k, r * k
        return build("statics", d, rng, f"Two forces of {p} N and {q} N act at a point at right angles. Find the magnitude of their resultant.", r, "R = sqrt(P^2 + Q^2) at 90°.",
                     [(p + q, "Forces seedhe add kar diye."), (abs(q - p), "Subtract kar diya."), (r * r, "Square root nahi liya.")],
                     [f"R^2 = {p}^2 + {q}^2 = {r * r}", f"R = {r} N"], unit=" N")
    if d == "exam":
        p, q = rng.randint(2, 20), rng.randint(2, 20)
        r2 = p * p + q * q + p * q  # 60 degrees
        return build("statics", d, rng, f"Two forces of {p} N and {q} N act at a point with an angle of 60° between them. Find the square of the resultant (R^2).", r2,
                     "R^2 = P^2 + Q^2 + 2PQ cos60° = P^2 + Q^2 + PQ.",
                     [(p * p + q * q, "cos term chhod diya."), (p * p + q * q + 2 * p * q, "cos60° ko 1 maan liya."), (p * p + q * q - p * q, "cos120° laga diya.")],
                     [f"R^2 = {p}^2 + {q}^2 + 2({p})({q})(1/2)", f"= {p * p} + {q * q} + {p * q} = {r2}"], unit=" N^2")
    p = rng.randint(2, 60)
    return build("statics", d, rng, f"Two equal forces of {p} N each act at a point with an angle of 120° between them. Find the resultant.", p,
                 "R^2 = P^2 + P^2 + 2P^2 cos120° = P^2.",
                 [(2 * p, "Angle ignore karke add kar diya."), (f"{p}sqrt3", "cos120° ki jagah cos60° (+1/2) le liya."), (0, "Opposite forces maan liya.")],
                 [f"R^2 = {p}^2 + {p}^2 + 2({p})({p})(-1/2)", f"= {p * p} + {p * p} - {p * p} = {p * p}", f"R = {p} N"], unit=" N")


def g_sets(rng, d):
    na, nb = rng.randint(15, 60), rng.randint(15, 60)
    nab = rng.randint(3, min(na, nb) - 2)
    ans = na + nb - nab
    return build("sets_basics", d, rng, f"If n(A) = {na}, n(B) = {nb} and n(A ∩ B) = {nab}, find n(A ∪ B).", ans, "n(A u B) = n(A) + n(B) - n(A n B).",
                 [(na + nb, "Intersection ghatana bhool gaye."), (na + nb + nab, "Intersection add kar diya."), (na + nb - 2 * nab, "Intersection do baar ghata diya.")],
                 [f"n(A u B) = {na} + {nb} - {nab} = {ans}"])


def g_ratio(rng, d):
    a, b = rng.sample(range(1, 9), 2)
    total = (a + b) * rng.randint(20, 120)
    ans = total * a // (a + b)
    return build("ratio_proportion", d, rng, f"Rs {total} is divided between X and Y in the ratio {a}:{b}. Find X's share.", ans, "Share = total x a/(a+b).",
                 [(total * b // (a + b), "Y ka share nikal diya."), (total // a if total % a == 0 else ans + 10, "Ratio ko galat tareeke se lagaya."), (total * a // b if total * a % b == 0 else ans - 10, "Denominator (a+b) ki jagah b.")],
                 [f"Total parts = {a} + {b} = {a + b}", f"X = {total} x {a}/{a + b} = Rs {ans}"])


GENERATORS: dict[str, Callable[[random.Random, str], GeneratedMCQ]] = {
    "number_system": g_number_system,
    "indices": g_indices,
    "surds": g_surds,
    "algebraic_identities": g_identities,
    "polynomials": g_polynomials,
    "quadratic_equations": g_quadratic,
    "logarithms": g_logarithms,
    "ratio_proportion": g_ratio,
    "sets_basics": g_sets,
    "percentage_profit_loss": g_percentage,
    "simple_interest": g_simple_interest,
    "compound_interest": g_compound_interest,
    "time_work": g_time_work,
    "speed_time_distance": g_speed,
    "trig_ratios": g_trig,
    "heights_distances": g_heights,
    "coordinate_basics": g_coordinates,
    "straight_lines": g_lines,
    "circles": g_circles,
    "statistics": g_statistics,
    "probability": g_probability,
    "arithmetic_progression": g_ap,
    "geometric_progression": g_gp,
    "harmonic_progression": g_hp,
    "special_series": g_series,
    "permutations_combinations": g_pnc,
    "binomial_theorem": g_binomial,
    "matrices": g_matrices,
    "determinants": g_determinants,
    "complex_numbers": g_complex,
    "limits": g_limits,
    "differentiation": g_differentiation,
    "applications_of_derivatives": g_aod,
    "definite_integrals": g_definite,
    "area_under_curves": g_area,
    "vectors": g_vectors,
    "statics": g_statics,
    "dynamics": g_dynamics,
}


def generate(topic_code: str, difficulty: str, rng: random.Random) -> GeneratedMCQ:
    if topic_code not in GENERATORS:
        raise KeyError(topic_code)
    if difficulty not in DIFFICULTIES:
        raise ValueError(difficulty)
    q = GENERATORS[topic_code](rng, difficulty)
    q.source = f"generator:{topic_code}"
    return q
