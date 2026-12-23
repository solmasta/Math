"""Usage: python3 tools/lesson_plans.py
Builds lessons/grade7/lessons.html (20 Grade 7 lessons: teacher page + student sheet each,
pacing guide, unit test, answer keys) and lessons/grade7/problems.json for tools/verify_lessons.py."""
import json, random, re, os
from fractions import Fraction as F

M = "\u2212"  # minus sign
def s(n):  # signed number, no parentheses
    return (M + str(-n)) if n < 0 else str(n)
def p(n):  # parenthesize negatives
    return f"({s(n)})" if n < 0 else str(n)
def fq(q):  # fraction markup: integers, [n/d], mixed w[n/d]
    q = F(q); sg = M if q < 0 else ""; q = abs(q)
    if q.denominator == 1: return sg + str(q.numerator)
    w, r = divmod(q.numerator, q.denominator)
    return sg + (f"{w}[{r}/{q.denominator}]" if w else f"[{r}/{q.denominator}]")
def fd(q):  # exact decimal string
    q = F(q); sg = M if q < 0 else ""; q = abs(q); k = 0
    while (q * 10**k).denominator != 1: k += 1
    t = f"{q.numerator * 10**k // q.denominator:0{k+1}d}"
    return sg + (t[:-k] + "." + t[-k:] if k else t)
def money(x): return ("−$" if x < 0 else "$") + f"{abs(x):,.2f}"
def num(x):  # tidy number for word answers
    x = round(x, 2); return f"{int(x):,}" if x == int(x) else f"{x:g}"
def lin(a, b, v="x"):  # a*v + b
    t = "" if a == 0 else (v if a == 1 else M + v if a == -1 else f"{s(a)}{v}")
    if b == 0: return t or "0"
    if not t: return s(b)
    return f"{t} + {b}" if b > 0 else f"{t} {M} {-b}"
def nz(r, a, b):
    while True:
        n = r.randint(a, b)
        if n: return n
P = lambda kind, q, a, chk=None: dict(kind=kind, q=q, a=a, chk=chk)

# ---------------- generators: each returns one problem ----------------
def g_abs(r):
    a, b = r.randint(2, 20), r.randint(2, 20); f = r.randint(0, 2)
    if f == 0: return P("v", f"|{M}{a}|", str(a))
    if f == 1: return P("v", f"|{M}{a}| + |{b}|", str(a + b))
    return P("v", f"{M}|{M}{a}|", s(-a))
def g_add(r):
    while True:
        a, b = nz(r, -20, 20), nz(r, -20, 20)
        if a < 0 or b < 0: break
    return P("v", f"{s(a)} + {p(b)}", s(a + b))
def g_sub(r):
    a, b = nz(r, -20, 20), nz(r, -20, 20)
    return P("v", f"{s(a)} {M} {p(b)}", s(a - b))
def g_mul(r):
    if r.random() < 0.25:
        a, b, c = nz(r, -6, 6), nz(r, -5, 5), nz(r, -4, 4)
        return P("v", f"{p(a)} × {p(b)} × {p(c)}", s(a * b * c))
    while True:
        a, b = nz(r, -12, 12), nz(r, -12, 12)
        if a < 0 or b < 0: break
    return P("v", f"{p(a)} × {p(b)}", s(a * b))
def g_div(r):
    while True:
        q, b = nz(r, -12, 12), nz(r, -12, 12)
        if (q < 0 or b < 0) and abs(b) > 1: break
    return P("v", f"{s(q * b)} ÷ {p(b)}", s(q))
def g_ops(r):
    f = r.randint(0, 4)
    if f == 0:
        a, b, c = nz(r, -15, 15), nz(r, -9, 9), nz(r, -9, 9); return P("v", f"{s(a)} + {p(b)} × {p(c)}", s(a + b * c))
    if f == 1:
        a, b, c = nz(r, -12, 12), nz(r, -12, 12), nz(r, -6, 6); return P("v", f"({s(a)} + {p(b)}) × {p(c)}", s((a + b) * c))
    if f == 2:
        a, b = nz(r, -9, 9), r.randint(1, 20)
        if a > 0 or a == -1: return g_ops(r)
        return P("v", f"{p(a)}² {M} {b}", s(a * a - b))
    if f == 3:
        c, q, b = nz(r, -6, 6), nz(r, -9, 9), nz(r, -12, 12); a = q * c + b
        if abs(c) < 2 or abs(q) < 2: return g_ops(r)
        return P("v", f"({s(a)} {M} {p(b)}) ÷ {p(c)}", s(q))
    a, b, c, d = nz(r, -9, 9), nz(r, -9, 9), nz(r, -9, 9), nz(r, -9, 9)
    return P("v", f"{p(a)} × {p(b)} {M} {p(c)} × {p(d)}", s(a * b - c * d))
def g_frac(r):
    while True:
        d1, d2 = r.choice([2, 3, 4, 5, 6, 8, 10, 12]), r.choice([2, 3, 4, 6, 8, 12])
        x, y = F(r.randint(1, d1 - 1), d1), F(r.randint(1, d2 - 1), d2)
        if x.denominator == d1 and y.denominator == d2 and d1 != d2: break
    x *= r.choice([1, -1]); y *= r.choice([1, -1]); op = r.choice(["+", M])
    res = x + y if op == "+" else x - y
    ys = fq(y) if y > 0 else f"({fq(y)})"
    return P("v", f"{fq(x)} {op} {ys}", fq(res))
def g_dec(r):
    f = r.randint(0, 3); dd = lambda: F(r.randint(1, 99), r.choice([10, 100]))
    if f < 2:
        a, b = dd() * r.choice([1, -1]) * r.randint(1, 3), dd() * r.choice([1, -1])
        if f == 0: return P("v", f"{fd(a)} + {'(' + fd(b) + ')' if b < 0 else fd(b)}", fd(a + b))
        return P("v", f"{fd(a)} {M} {'(' + fd(b) + ')' if b < 0 else fd(b)}", fd(a - b))
    a, b = F(nz(r, -9, 9) * r.randint(1, 9), 10), F(nz(r, -9, 9), 10) if r.random() < .5 else F(nz(r, -9, 9))
    if a > 0 and b > 0: a = -a
    bs = f"({fd(b)})" if b < 0 else fd(b)
    if f == 2: return P("v", f"{fd(a)} × {bs}", fd(a * b))
    return P("v", f"{fd(a * b)} ÷ {bs}", fd(a))
def join(terms):  # [(coef, body)] -> "3x − 4(x + 2) + 5"
    out = ""
    for i, (c, b) in enumerate(terms):
        mag = abs(c); t = (("" if mag == 1 else str(mag)) + b) if b else str(mag)
        out += (M + t if c < 0 else t) if i == 0 else (f" + {t}" if c > 0 else f" {M} {t}")
    return out
def g_simp(r):
    while True:
        f = r.randint(0, 2); a, b, c, d, e = nz(r, -6, 6), nz(r, -9, 9), nz(r, -7, 7), nz(r, -9, 9), nz(r, -12, 12)
        if f == 0: q, m, k = join([(a, f"({lin(1, b)})"), (c, "x")]), a + c, a * b
        elif f == 1: q, m, k = join([(a, f"({lin(c, b)})"), (d, "x")]), a * c + d, a * b
        else: q, m, k = join([(c, "x"), (a, f"({lin(1, b)})"), (e, "")]), c + a, a * b + e
        if m != 0 and abs(m) <= 15 and abs(a) > 1: return P("s", q, lin(m, k))
def g_eq1(r):
    a, x, b = r.randint(2, 9), r.randint(1, 12), nz(r, -20, 20)
    c = a * x + b
    if c <= 0: return g_eq1(r)
    return P("eq", f"{lin(a, b)} = {c}", f"x = {x}")
def g_eq2(r):
    if r.random() < 0.35:
        a, k, b = r.randint(2, 6), nz(r, -9, 9), nz(r, -12, 12); x = a * k
        return P("eq", f"[x/{a}] {'+' if b > 0 else M} {abs(b)} = {s(k + b)}", f"x = {s(x)}")
    a, x, b = nz(r, -9, 9), nz(r, -12, 12), nz(r, -20, 20)
    if abs(a) < 2 or a > 0 and x > 0: return g_eq2(r)
    return P("eq", f"{lin(a, b)} = {s(a * x + b)}", f"x = {s(x)}")
def g_eq3(r):
    a, b, x = nz(r, -6, 6), nz(r, -9, 9), nz(r, -10, 10)
    if abs(a) < 2: return g_eq3(r)
    if r.random() < 0.5: return P("eq", f"{s(a)}({lin(1, b)}) = {s(a * (x + b))}", f"x = {s(x)}")
    c = nz(r, -12, 12); return P("eq", f"{s(a)}({lin(1, b)}) {'+' if c > 0 else M} {abs(c)} = {s(a * (x + b) + c)}", f"x = {s(x)}")
def g_ineq(r):
    a, x, b = nz(r, -8, 8), nz(r, -10, 10), nz(r, -15, 15)
    if abs(a) < 2: return g_ineq(r)
    i = r.randint(0, 3); op = ["<", ">", "≤", "≥"][i]; flip = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}
    return P("in", f"{lin(a, b)} {op} {s(a * x + b)}", f"x {flip[op] if a < 0 else op} {s(x)}")
def g_prop(r):
    f = r.randint(0, 2)
    if f == 0:
        c, k, b = r.randint(2, 9), r.randint(2, 6), r.randint(1, 12)
        if F(b, c).denominator != c: return g_prop(r)
        return P("eq", f"[x/{c * k}] = [{b}/{c}]", f"x = {b * k}")
    if f == 1:
        a, m, b = r.randint(2, 9), r.randint(2, 6), r.randint(2, 12)
        if F(a, b).denominator != b: return g_prop(r)
        return P("eq", f"[{a}/{b}] = [{a * m}/x]", f"x = {b * m}")
    a, b, m = r.randint(2, 9), r.randint(2, 15), r.randint(2, 5)
    if F(a, b).denominator != b: return g_prop(r)
    return P("eq", f"[{a * m}/{b * m}] = [x/{b * r.choice([2, 3, 4])}]".replace("x/", "x/"), None)
def g_prop_fix(r):
    while True:
        q = g_prop(r)
        if q["a"]: return q
def g_pct(r):
    f = r.randint(0, 3)
    if f == 0:
        pc, w = r.choice([5, 10, 15, 20, 25, 30, 35, 40, 45, 60, 75, 80]), r.choice(range(20, 401, 4))
        return P("w", f"What is {pc}% of {w}?", num(pc * w / 100), f"{pc}/100*{w}")
    if f == 1:
        w = r.choice([20, 25, 40, 50, 60, 80, 120, 200]); pc = r.choice([5, 10, 15, 20, 25, 30, 40, 45, 60, 75, 90])
        part = pc * w // 100
        if part * 100 != pc * w: return g_pct(r)
        return P("w", f"{part} is what percent of {w}?", f"{pc}%", f"{part}/{w}*100")
    if f == 2:
        pc = r.choice([10, 20, 25, 40, 50, 75]); w = r.choice(range(8, 200, 4)); part = pc * w // 100
        if part * 100 != pc * w: return g_pct(r)
        return P("w", f"{part} is {pc}% of what number?", num(w), f"{part}/({pc}/100)")
    o = r.choice([20, 25, 40, 50, 60, 80, 120, 200]); pc = r.choice([10, 15, 20, 25, 30, 40, 50]) * r.choice([1, -1])
    n = o * (100 + pc) // 100
    if n * 100 != o * (100 + pc): return g_pct(r)
    return P("w", f"Percent change from {o} to {n}?", f"{abs(pc)}% {'increase' if pc > 0 else 'decrease'}", f"{'' if pc > 0 else '-'}({n}-{o})/{o}*100")
def g_money(r):
    f = r.randint(0, 4)
    if f == 0:
        pr, pc = r.choice(range(12, 160, 4)), r.choice([10, 15, 20, 25, 30, 40, 50])
        return P("w", f"A ${pr} item is {pc}% off. What is the sale price?", money(pr * (100 - pc) / 100), f"{pr}*(1-{pc}/100)")
    if f == 1:
        pr, pc = r.choice(range(10, 90)) + r.choice([0, .5, .25]), r.choice([5, 6, 7, 8])
        if (F(pr) * pc) % 1 == F(1, 2): return g_money(r)  # avoid exact half-cent rounding
        return P("w", f"Sales tax is {pc}%. What is the total cost of a {money(pr)} item?", money(round(pr * (100 + pc) / 100 + 1e-9, 2)), f"{pr}*(1+{pc}/100)")
    if f == 2:
        b, pc = r.choice(range(20, 120, 2)), r.choice([15, 18, 20])
        return P("w", f"A meal costs ${b}. You leave a {pc}% tip. How much is the tip?", money(round(b * pc / 100 + 1e-9, 2)), f"{b}*{pc}/100")
    if f == 3:
        c, pc = r.choice(range(20, 300, 10)), r.choice([20, 25, 30, 40, 50, 60])
        return P("w", f"A store buys a lamp for ${c} and marks it up {pc}%. What is the selling price?", money(c * (100 + pc) / 100), f"{c}*(1+{pc}/100)")
    pp, rt, t = r.choice([200, 300, 400, 500, 600, 800, 1000, 1200, 1500]), r.choice([2, 3, 4, 5, 6]), r.randint(2, 6)
    return P("w", f"${pp:,} earns {rt}% simple interest per year. How much interest after {t} years?", money(pp * rt * t / 100), f"{pp}*{rt}/100*{t}")
def g_circ(r):
    u = r.choice(["cm", "in", "m", "ft"]); n = r.randint(2, 20)
    if r.random() < .5: return P("w", f"Radius {n} {u}. Find the circumference.", f"{num(2 * 3.14 * n)} {u}", f"2*3.14*{n}")
    return P("w", f"Diameter {n} {u}. Find the circumference.", f"{num(3.14 * n)} {u}", f"3.14*{n}")
def g_area(r):
    u = r.choice(["cm", "in", "m", "ft"]); n = r.randint(2, 15); f = r.randint(0, 3)
    if f <= 1: return P("w", f"Radius {n} {u}. Find the area.", f"{num(3.14 * n * n)} {u}²", f"3.14*{n}**2")
    if f == 2:
        d = 2 * r.randint(2, 12); return P("w", f"Diameter {d} {u}. Find the area.", f"{num(3.14 * (d // 2) ** 2)} {u}²", f"3.14*({d}/2)**2")
    return P("w", f"Circumference {num(2 * 3.14 * n)} {u}. Find the radius.", f"{n} {u}", f"{num(2 * 3.14 * n)}/(2*3.14)")
def g_wrat(r):
    f = r.randint(0, 5)
    if f == 0:
        t, d = nz(r, -15, 5), r.randint(6, 20)
        return P("w", f"It was {s(t)}°F at noon. By midnight the temperature had dropped {d} degrees. What was the temperature at midnight?", f"{s(t - d)}°F", f"{t}-{d}")
    if f == 1:
        a, u = r.randint(30, 120), r.randint(10, 60)
        return P("w", f"A diver is at {M}{a} ft. She swims up {u} ft. What is her new depth?", f"{s(u - a)} ft", f"-{a}+{u}")
    if f == 2:
        b, n, c = r.randint(20, 80), r.randint(2, 6), r.randint(8, 25) + .5
        return P("w", f"Lena's account has {money(b)}. She buys {n} tickets for {money(c)} each. What is her new balance?", money(b - n * c), f"{b}-{n}*{c}")
    if f == 3:
        l, d = r.randint(2, 9) + r.choice([.25, .5, .75]), r.randint(3, 8)
        return P("w", f"A stock lost {money(l)} each day for {d} days. What was the total change in value?", money(-l * d), f"-{l}*{d}")
    if f == 4:
        a, b = r.choice([F(1, 2), F(1, 3), F(1, 4), F(2, 3), F(3, 4)]), r.choice([F(1, 6), F(1, 8), F(1, 12), F(5, 12), F(3, 8)])
        if (a + b) >= 1: return g_wrat(r)
        return P("w", f"Sam ate {fq(a)} of a pizza and Kai ate {fq(b)} of it. What fraction of the pizza did they eat in all?", fq(a + b), f"{a}+{b}")
    n = r.randint(4, 7); sc = [nz(r, -4, 3) for _ in range(n)]
    tot = sum(sc)
    if tot % n: return g_wrat(r)
    return P("w", "A golfer's scores were " + ", ".join(s(x) for x in sc[:-1]) + f" and {s(sc[-1])}. What is the mean score?", s(tot // n), "(" + "+".join(f"({x})" for x in sc) + f")/{n}")
def g_weq(r):
    f = r.randint(0, 4)
    if f == 0:
        fee, per, n = r.choice([15, 20, 25, 30, 40]), r.choice([5, 6, 8, 10, 12, 15]), r.randint(3, 12)
        return P("w", f"A gym charges ${fee} to join plus ${per} per class. Mia paid ${fee + per * n} in all. How many classes did she take?", f"{n} classes", f"({fee + per * n}-{fee})/{per}")
    if f == 1:
        st, sp, n = r.choice([60, 80, 100, 120, 150]), r.choice([4, 5, 6, 8, 10]), r.randint(3, 10)
        return P("w", f"Noah has ${st} and spends ${sp} each week. After how many weeks will he have ${st - sp * n} left?", f"{n} weeks", f"({st}-{st - sp * n})/{sp}")
    if f == 2:
        n = r.randint(5, 40); return P("w", f"The sum of three consecutive integers is {3 * n + 3}. What is the smallest one?", str(n), f"({3 * n + 3}-3)/3")
    if f == 3:
        bud, fee, per = r.choice([50, 60, 75, 80, 100]), r.choice([4, 5, 6, 8]), r.choice([7, 9, 11, 12, 13])
        n = (bud - fee) // per
        return P("w", f"You have ${bud}. Tickets cost ${per} each plus a ${fee} fee for the order. At most how many tickets can you buy?", f"{n} tickets", f"floor(({bud}-{fee})/{per})")
    have, per, goal = r.choice([20, 30, 40, 50]), r.choice([8, 10, 12, 15]), r.choice([150, 180, 200, 240])
    n = -(-(goal - have) // per)
    return P("w", f"Ava has ${have} and earns ${per} for each lawn she mows. She wants at least ${goal}. What is the fewest lawns she must mow?", f"{n} lawns", f"ceiling(({goal}-{have})/{per})")
def g_review(r):
    return r.choice([g_add, g_sub, g_mul, g_div, g_ops, g_frac, g_dec, g_simp, g_eq2, g_eq3, g_ineq, g_prop_fix])(r)

# ---------------- lesson content ----------------
L = []
def lesson(**k): L.append(k)
SHORT = (4, 4, 8, 3); WORDY = (2, 2, 4, 2)
lesson(unit="Unit 1 · Integers", title="Adding Integers", std="7.NS.A.1", gen=g_add, warm=g_abs,
  obj="add integers using a number line and the sign rules.",
  vocab="integer, opposite, absolute value, additive inverse", mat="Number line (−20 to 20), two-color counters (optional)",
  key="<b>Same signs:</b> add the absolute values and keep the sign. <b>Different signs:</b> subtract the absolute values and keep the sign of the number with the larger absolute value. A number plus its opposite is 0.",
  ex=[P("v", f"{M}8 + ({M}5)", f"{M}13") | dict(steps=["Same signs, so add the absolute values: 8 + 5 = 13.", "Both numbers are negative, so the sum is negative."]),
      P("v", f"{M}9 + 14", "5") | dict(steps=["Different signs, so subtract: 14 − 9 = 5.", "14 has the larger absolute value and it is positive."])],
  watch=["Adding the absolute values when the signs are different.", "Dropping the negative sign on the answer.", "Mixing up the operation sign with the sign of a number."],
  support="Walk it on a number line: start at the first number, move right for a positive, left for a negative.",
  ch=P("v", f"{M}17 + 9 + ({M}6) + 14", "0"))
lesson(unit="Unit 1 · Integers", title="Subtracting Integers", std="7.NS.A.1c", gen=g_sub, warm=g_add,
  obj="subtract integers by adding the opposite.", vocab="opposite, difference, distance", mat="Number line, “Keep, change, change” card",
  key="Subtracting a number is the same as adding its opposite: <b>a − b = a + (−b)</b>. Keep the first number, change subtraction to addition, change the second number to its opposite, then use the adding rules.",
  ex=[P("v", f"6 {M} 11", f"{M}5") | dict(steps=["Add the opposite: 6 + (−11).", "Different signs: 11 − 6 = 5. The larger absolute value is negative."]),
      P("v", f"{M}4 {M} ({M}10)", "6") | dict(steps=["Add the opposite: −4 + 10.", "Different signs: 10 − 4 = 6. The larger absolute value is positive."])],
  watch=["Changing the sign of the first number too.", "Forgetting to change subtraction to addition.", "Believing subtraction always gives a smaller number."],
  support="Keep, change, change: keep the first number, change − to +, change the second number's sign.",
  ch=P("w", "How far apart are −13 and 8 on a number line?", "21", "abs(-13-8)"))
lesson(unit="Unit 1 · Integers", title="Multiplying Integers", std="7.NS.A.2a", gen=g_mul, warm=g_sub,
  obj="multiply two or more integers using the sign rules.", vocab="product, factor", mat="Sign-rule chart",
  key="<b>Same signs → positive. Different signs → negative.</b> With more than two factors, count the negative factors: an even number of negatives gives a positive product, an odd number gives a negative product.",
  ex=[P("v", f"({M}7) × ({M}6)", "42") | dict(steps=["7 × 6 = 42.", "Same signs, so the product is positive."]),
      P("v", f"({M}2) × 5 × ({M}3) × ({M}1)", f"{M}30") | dict(steps=["2 × 5 × 3 × 1 = 30.", "Three negative factors (odd), so the product is negative."])],
  watch=["Using the adding rule (“negative plus negative is negative”) for multiplication.", "Losing track of signs with three or more factors."],
  support="Show the pattern: 3 × (−2) = −6, 2 × (−2) = −4, 1 × (−2) = −2, 0 × (−2) = 0, so (−1) × (−2) must be 2.",
  ch=P("v", f"({M}1)⁵ × ({M}2)³", "8"))
lesson(unit="Unit 1 · Integers", title="Dividing Integers", std="7.NS.A.2b", gen=g_div, warm=g_mul,
  obj="divide integers and explain why the sign rules match multiplication.", vocab="quotient, dividend, divisor, undefined", mat="Fact-family cards",
  key="Division uses the same sign rules as multiplication: <b>same signs → positive, different signs → negative.</b> Zero divided by a nonzero number is 0. Dividing by zero is undefined.",
  ex=[P("v", f"{M}72 ÷ 9", f"{M}8") | dict(steps=["72 ÷ 9 = 8.", "Different signs, so the quotient is negative. Check: −8 × 9 = −72."]),
      P("v", f"[{M}45/{M}5]", "9") | dict(steps=["A fraction bar means divide: 45 ÷ 5 = 9.", "Same signs, so the quotient is positive."])],
  watch=["Dividing in the wrong order.", "Sign errors when both numbers are negative.", "Saying 0 ÷ 5 is undefined (it is 0; 5 ÷ 0 is undefined)."],
  support="Use fact families: since −8 × 9 = −72, we know −72 ÷ 9 = −8.",
  ch=P("w", "Find the mean of −6, 4, −11, −3 and 1.", f"{M}3", "(-6+4-11-3+1)/5"))
lesson(unit="Unit 1 · Integers", title="Order of Operations with Integers", std="7.NS.A.3", gen=g_ops, warm=g_div,
  obj="evaluate expressions with integers using the order of operations.", vocab="order of operations, exponent, grouping symbols", mat="Order-of-operations chart",
  key="Parentheses, then exponents, then multiply and divide from left to right, then add and subtract from left to right. Watch the difference: <b>(−3)² = 9</b> but <b>−3² = −9</b>.",
  ex=[P("v", f"{M}4 + 6 × ({M}3)", f"{M}22") | dict(steps=["Multiply first: 6 × (−3) = −18.", "Then add: −4 + (−18) = −22."]),
      P("v", f"({M}8 + 2)² ÷ ({M}4)", f"{M}9") | dict(steps=["Parentheses: −8 + 2 = −6.", "Exponent: (−6)² = 36.", "Divide: 36 ÷ (−4) = −9."])],
  watch=["Working left to right without following the order.", "Treating −3² as (−3)².", "Sign slips when rewriting each step."],
  support="Underline the step being done, then rewrite the whole expression on the next line.",
  ch=P("v", f"{M}2 × (5 {M} 9)² + 3 × ({M}7)", f"{M}53"))
lesson(unit="Unit 2 · Rational Numbers", title="Adding and Subtracting Fractions", std="7.NS.A.1d", gen=g_frac, warm=g_ops,
  obj="add and subtract positive and negative fractions.", vocab="rational number, common denominator, mixed number", mat="Fraction strips or a number line in twelfths",
  key="Find a common denominator and rewrite each fraction. Then use the integer rules on the numerators. Simplify, and write answers greater than 1 as mixed numbers.",
  ex=[P("v", f"{M}[2/3] + [1/4]", f"{M}[5/12]") | dict(steps=["Common denominator 12: −[8/12] + [3/12].", "−8 + 3 = −5, so the answer is −[5/12]."]),
      P("v", f"[3/4] {M} ({M}[5/6])", "1[7/12]") | dict(steps=["Add the opposite: [3/4] + [5/6].", "[9/12] + [10/12] = [19/12] = 1[7/12]."])],
  watch=["Adding the denominators.", "Sign errors when subtracting a negative fraction.", "Not simplifying the answer."],
  support="Model with fraction strips first, then connect each step to the written work.",
  ch=P("v", f"{M}2[1/2] + 3[2/3] {M} [5/6]", "[1/3]"))
lesson(unit="Unit 2 · Rational Numbers", title="Operations with Signed Decimals", std="7.NS.A.2c", gen=g_dec, warm=g_frac,
  obj="add, subtract, multiply and divide positive and negative decimals.", vocab="decimal, place value, terminating decimal", mat="Place-value chart",
  key="Do the decimal arithmetic as usual, then apply the integer sign rules. Line up decimal points to add or subtract, count decimal places to multiply, and move the decimal point in the divisor to divide.",
  ex=[P("v", f"{M}3.75 + 1.2", f"{M}2.55") | dict(steps=["Different signs: 3.75 − 1.20 = 2.55.", "−3.75 has the larger absolute value, so the answer is negative."]),
      P("v", f"{M}4.8 ÷ ({M}0.6)", "8") | dict(steps=["Move both decimal points one place: −48 ÷ (−6).", "Same signs, so the answer is positive: 8."])],
  watch=["Lining up the last digits instead of the decimal points.", "Placing the decimal point in a product.", "Forgetting the sign rules."],
  support="Write zeros so both numbers have the same number of decimal places, and estimate first.",
  ch=P("v", f"{M}0.5 × (2.4 {M} 6.8)", "2.2"))
lesson(unit="Unit 3 · Expressions and Equations", title="Simplifying Expressions", std="7.EE.A.1", gen=g_simp, warm=g_dec,
  obj="use the distributive property and combine like terms.", vocab="term, coefficient, constant, like terms, distributive property", mat="Algebra tiles (optional), colored pencils",
  key="Use the distributive property, <b>a(b + c) = ab + ac</b>, to remove parentheses. Then combine like terms: terms with the same variable part. Each term keeps the sign in front of it.",
  ex=[P("s", "4(x − 3) + 2x", "6x − 12") | dict(steps=["Distribute: 4x − 12 + 2x.", "Combine like terms: 4x + 2x = 6x, giving 6x − 12."]),
      P("s", f"{M}3(2x {M} 5) + 7x {M} 4", "x + 11") | dict(steps=["Distribute −3: −6x + 15 + 7x − 4.", "x-terms: −6x + 7x = x. Constants: 15 − 4 = 11."])],
  watch=["Distributing to only the first term in the parentheses.", "Losing the negative when distributing a negative number.", "Combining x-terms with constants."],
  support="Draw an arrow from the outside number to each term inside. Circle like terms in the same color.",
  ch=P("s", f"[1/2](8x {M} 6) {M} 3(x {M} 2)", "x + 3"))
lesson(unit="Unit 3 · Expressions and Equations", title="Two-Step Equations", std="7.EE.B.4a", gen=g_eq1, warm=g_simp,
  obj="solve two-step equations of the form px + q = r.", vocab="equation, variable, inverse operation, solution", mat="Balance scale picture or algebra tiles",
  key="Undo the operations in reverse order: first undo adding or subtracting, then undo multiplying or dividing. Whatever you do to one side, do to the other. Check by substituting the answer.",
  ex=[P("eq", "3x + 7 = 25", "x = 6") | dict(steps=["Subtract 7 from both sides: 3x = 18.", "Divide both sides by 3: x = 6.", "Check: 3(6) + 7 = 25 ✓"]),
      P("eq", f"5x {M} 4 = 31", "x = 7") | dict(steps=["Add 4 to both sides: 5x = 35.", "Divide both sides by 5: x = 7.", "Check: 5(7) − 4 = 31 ✓"])],
  watch=["Dividing before subtracting.", "Doing an operation to one side only.", "Skipping the check."],
  support="Use a balance-scale drawing: remove the same amount from both pans.",
  ch=P("w", "Four more than twice a number is 30. Write and solve an equation to find the number.", "13", "(30-4)/2"))
lesson(unit="Unit 3 · Expressions and Equations", title="Two-Step Equations with Negatives", std="7.EE.B.4a", gen=g_eq2, warm=g_eq1,
  obj="solve two-step equations with negative numbers and division.", vocab="reciprocal, inverse operation", mat="Sign-rule chart",
  key="Same two steps, but watch the signs. If the variable is divided by a number, multiply both sides by that number. Dividing both sides by a negative changes the sign of the answer.",
  ex=[P("eq", f"{M}4x + 9 = {M}15", "x = 6") | dict(steps=["Subtract 9 from both sides: −4x = −24.", "Divide both sides by −4: x = 6."]),
      P("eq", f"[x/3] {M} 5 = {M}9", f"x = {M}12") | dict(steps=["Add 5 to both sides: [x/3] = −4.", "Multiply both sides by 3: x = −12."])],
  watch=["Dividing by 4 instead of −4.", "Sign slips such as −15 − 9.", "Dividing by 3 instead of multiplying when x is divided by 3."],
  support="Rewrite subtraction as adding a negative before starting.",
  ch=P("eq", f"[2x/5] + 3 = {M}7", f"x = {M}25"))
lesson(unit="Unit 3 · Expressions and Equations", title="Equations with Parentheses", std="7.EE.B.4a", gen=g_eq3, warm=g_eq2,
  obj="solve equations of the form p(x + q) = r.", vocab="distributive property, equivalent equations", mat="Student sheet",
  key="Two ways to solve <b>a(x + b) = c</b>: divide both sides by a first, or distribute first. Choose whichever keeps the numbers simpler. If a number is added outside the parentheses, undo it first.",
  ex=[P("eq", f"3(x {M} 4) = 18", "x = 10") | dict(steps=["Divide both sides by 3: x − 4 = 6.", "Add 4 to both sides: x = 10."]),
      P("eq", f"{M}2(x + 5) + 4 = 12", f"x = {M}9") | dict(steps=["Subtract 4: −2(x + 5) = 8.", "Divide by −2: x + 5 = −4.", "Subtract 5: x = −9."])],
  watch=["Distributing to x but not to the constant.", "Undoing the parentheses before the number outside them."],
  support="Cover the parentheses with a sticky note: “something times 3 is 18”, so the something is 6.",
  ch=P("w", "A rectangle's length is 3 cm more than its width. Its perimeter is 46 cm. Find the width.", "10 cm", "(46/2-3)/2"))
lesson(unit="Unit 3 · Expressions and Equations", title="Solving Inequalities", std="7.EE.B.4b", gen=g_ineq, warm=g_eq3,
  obj="solve two-step inequalities and graph the solutions.", vocab="inequality, solution set, open circle, closed circle", mat="Number lines",
  key="Solve like an equation. The one new rule: <b>when you multiply or divide both sides by a negative number, flip the inequality sign.</b> Graph with an open circle for &lt; or &gt; and a closed circle for ≤ or ≥.",
  ex=[P("in", f"2x {M} 5 < 9", "x < 7") | dict(steps=["Add 5 to both sides: 2x < 14.", "Divide by 2: x < 7. Open circle at 7, shade left."]),
      P("in", f"{M}3x + 4 ≥ 19", f"x ≤ {M}5") | dict(steps=["Subtract 4: −3x ≥ 15.", "Divide by −3 and flip the sign: x ≤ −5. Closed circle at −5, shade left."])],
  watch=["Forgetting to flip the sign when dividing by a negative.", "Flipping the sign when it isn't needed, such as when subtracting.", "Mixing up open and closed circles."],
  support="Test one number from the shaded part in the original inequality.",
  ch=P("w", "You have $60. Movie tickets cost $9 each plus a $6 booking fee. At most how many tickets can you buy?", "6 tickets", "floor((60-6)/9)"))
lesson(unit="Unit 4 · Ratios and Percents", title="Solving Proportions", std="7.RP.A.2", gen=g_prop_fix, warm=g_ineq,
  obj="solve proportions using cross products or scale factors.", vocab="ratio, proportion, cross products, scale factor", mat="Student sheet",
  key="A proportion says two ratios are equal. In a proportion, the cross products are equal: if [a/b] = [c/d], then ad = bc. When setting up a word problem, keep matching units in the same positions.",
  ex=[P("eq", "[x/15] = [4/6]", "x = 10") | dict(steps=["Cross multiply: 6x = 4 × 15 = 60.", "Divide by 6: x = 10."]),
      P("eq", "[3/8] = [12/x]", "x = 32") | dict(steps=["Cross multiply: 3x = 8 × 12 = 96.", "Divide by 3: x = 32. (Scale factor: 3 × 4 = 12, so 8 × 4 = 32.)"])],
  watch=["Setting up ratios with units in different positions.", "Multiplying straight across instead of crosswise."],
  support="Look for a scale factor first: what times the known numerator gives the other numerator?",
  ch=P("w", "A car uses 3 gallons of gas to go 87 miles. How many gallons does it need to go 203 miles?", "7 gallons", "3*203/87"))
lesson(unit="Unit 4 · Ratios and Percents", title="Percent Problems", std="7.RP.A.3", gen=g_pct, warm=g_prop_fix, counts=(3, 3, 8, 3), cols=(3, 3, 4, 3),
  obj="find a part, a percent, a whole, and a percent change.", vocab="percent, part, whole, percent increase, percent decrease", mat="Percent bar model",
  key="Part = percent × whole. To find a part, multiply. To find a percent, divide part ÷ whole and multiply by 100. To find a whole, divide part ÷ percent. <b>Percent change = (new − original) ÷ original × 100.</b>",
  ex=[P("w", "What is 35% of 60?", "21", "0.35*60") | dict(steps=["Change 35% to 0.35.", "0.35 × 60 = 21."]),
      P("w", "27 is what percent of 36?", "75%", "27/36*100") | dict(steps=["Divide part by whole: 27 ÷ 36 = 0.75.", "0.75 × 100 = 75%."])],
  watch=["Dividing by the new amount in a percent change (always use the original).", "Forgetting to change the percent to a decimal."],
  support="Use 10% as a benchmark: 10% of 60 is 6, so 30% is 18 and 5% is 3.",
  ch=P("w", "A $100 price goes up 20%, then down 20%. What is the final price?", "$96.00", "100*1.2*0.8"))
lesson(unit="Unit 4 · Ratios and Percents", title="Discounts, Tax, Tips and Interest", std="7.RP.A.3", gen=g_money, warm=g_pct, counts=WORDY + (), cols=(2, 2, 2, 2),
  obj="solve multi-step percent problems about money.", vocab="discount, sales tax, tip, markup, simple interest", mat="Store ads or menus (optional)",
  key="<b>Discount:</b> subtract from the price, or multiply by (100% − rate). <b>Tax, tip, markup:</b> add to the price, or multiply by (100% + rate). <b>Simple interest:</b> I = P × r × t. Round money to the nearest cent.",
  ex=[P("w", "A $48 shirt is 25% off. What is the sale price?", "$36.00", "48*0.75") | dict(steps=["Discount: 0.25 × 48 = $12.", "Sale price: 48 − 12 = $36. (Or 0.75 × 48.)"]),
      P("w", "$500 earns 3% simple interest per year. How much interest after 4 years?", "$60.00", "500*0.03*4") | dict(steps=["I = P × r × t = 500 × 0.03 × 4.", "I = $60."])],
  watch=["Stopping after finding the discount instead of the sale price.", "Using 3 instead of 0.03 for 3%.", "Rounding money too early."],
  support="Make a two-column table: “amount of change” and “new price”.",
  ch=P("w", "An $80 jacket is 30% off, then 6% sales tax is added. What is the total?", "$59.36", "80*0.7*1.06"))
lesson(unit="Unit 5 · Circles", title="Circumference", std="7.G.B.4", gen=g_circ, warm=g_money, counts=(2, 3, 6, 3), cols=(2, 3, 3, 3),
  obj="find the circumference of a circle from its radius or diameter.", vocab="circle, radius, diameter, circumference, π", mat="String, rulers, round objects",
  key="Circumference is the distance around a circle: <b>C = πd</b> or <b>C = 2πr</b>. The diameter is twice the radius. Use 3.14 for π.",
  ex=[P("w", "Radius 5 in. Find the circumference.", "31.4 in", "2*3.14*5") | dict(steps=["C = 2 × 3.14 × 5.", "C = 31.4 in."]),
      P("w", "Diameter 12 cm. Find the circumference.", "37.68 cm", "3.14*12") | dict(steps=["C = 3.14 × 12.", "C = 37.68 cm."])],
  watch=["Using the radius in C = πd.", "Mixing up the area and circumference formulas.", "Leaving off units."],
  support="Wrap string around round objects, measure it, and divide by the diameter: the result is always about 3.14.",
  ch=P("w", "A circle's circumference is 43.96 m. Find its radius.", "7 m", "43.96/(2*3.14)"))
lesson(unit="Unit 5 · Circles", title="Area of a Circle", std="7.G.B.4", gen=g_area, warm=g_circ, counts=(3, 3, 6, 3), cols=(3, 3, 3, 3),
  obj="find the area of a circle and solve problems with circles.", vocab="area, square units, semicircle", mat="Grid paper, compass",
  key="<b>A = πr².</b> Square the radius first, then multiply by π (3.14). If you know the diameter, halve it first. Area is measured in square units.",
  ex=[P("w", "Radius 4 ft. Find the area.", "50.24 ft²", "3.14*4**2") | dict(steps=["r² = 4 × 4 = 16.", "A = 3.14 × 16 = 50.24 ft²."]),
      P("w", "Diameter 10 m. Find the area.", "78.5 m²", "3.14*5**2") | dict(steps=["r = 10 ÷ 2 = 5, so r² = 25.", "A = 3.14 × 25 = 78.5 m²."])],
  watch=["Squaring the diameter.", "Computing 3.14 × r and then squaring.", "Writing 2r instead of r²."],
  support="Draw a circle on grid paper and count squares to estimate the area, then compare.",
  ch=P("w", "A semicircle has a diameter of 8 cm. What is its area?", "25.12 cm²", "3.14*4**2/2"))
lesson(unit="Unit 6 · Problem Solving", title="Rational Number Word Problems", std="7.NS.A.3", gen=g_wrat, warm=g_area, counts=WORDY, cols=(2, 2, 2, 2),
  obj="solve real-world problems with positive and negative rational numbers.", vocab="gain, loss, elevation, balance, mean", mat="Highlighters",
  key="Use five steps: <b>1)</b> What is asked? <b>2)</b> Which numbers matter, and what are their signs? (below, loss, drop, owe → negative) <b>3)</b> Choose the operation. <b>4)</b> Solve. <b>5)</b> Does the answer make sense?",
  ex=[P("w", "It is −7°F at 6 a.m. The temperature rises 3.5°F each hour for 4 hours. What is the temperature then?", "7°F", "-7+3.5*4") | dict(steps=["Total rise: 3.5 × 4 = 14.", "−7 + 14 = 7°F."]),
      P("w", "A stock lost $2.25 each day for 6 days. What was the total change?", "−$13.50", "-2.25*6") | dict(steps=["A loss is negative: −2.25 × 6.", "Total change: −$13.50."])],
  watch=["Using the wrong sign for words like below, loss or drop.", "Answering a different question than the one asked."],
  support="Highlight the question, circle the numbers, and write the sign above each one.",
  ch=P("w", "Lena's balance is $35.50. She buys 3 books for $12.75 each. What is her new balance?", "−$2.75", "35.50-3*12.75"))
lesson(unit="Unit 6 · Problem Solving", title="Equation and Inequality Word Problems", std="7.EE.B.4", gen=g_weq, warm=g_wrat, counts=WORDY, cols=(2, 2, 2, 2),
  obj="write and solve equations and inequalities for real-world problems.", vocab="variable, equation, inequality, at least, at most", mat="Highlighters",
  key="Let a variable stand for the unknown. <b>“Each” or “per”</b> → a number times the variable. <b>“Plus a fee”</b> → add a constant. <b>“At least”</b> → ≥. <b>“At most”</b> → ≤. Solve, then answer in a sentence with units.",
  ex=[P("w", "A phone plan is $30 plus $15 per month. Kim has paid $165. How many months is that?", "9 months", "(165-30)/15") | dict(steps=["30 + 15m = 165.", "15m = 135, so m = 9 months."]),
      P("w", "Ava has $40 and earns $12 per lawn. She wants at least $160. How many lawns?", "10 lawns", "(160-40)/12") | dict(steps=["40 + 12x ≥ 160.", "12x ≥ 120, so x ≥ 10: at least 10 lawns."])],
  watch=["Mixing up the starting amount and the rate.", "Giving a decimal number of tickets or lawns (round to whole numbers in context)."],
  support="Fill in a frame: start + rate × number = total.",
  ch=P("w", "The sum of three consecutive even integers is 84. What are they?", "26, 28, 30", "(84-6)/3"))
lesson(unit="Review", title="Review and Practice", std="All units", gen=g_review, warm=g_review,
  obj="review integers, rational numbers, expressions, equations, inequalities and proportions.", vocab="All unit vocabulary", mat="Timer, sticky notes",
  key="Run the practice as <b>stations</b>: put each section of the student sheet at a table and rotate every 8 minutes. Students check their answers with a partner before moving on. Note which skills need a quick reteach before the unit test.",
  ex=[P("eq", f"{M}3(x {M} 2) = 21", f"x = {M}5") | dict(steps=["Divide both sides by −3: x − 2 = −7.", "Add 2: x = −5."]),
      P("w", "What is a 15% tip on $36?", "$5.40", "36*0.15") | dict(steps=["0.15 × 36 = 5.4.", "The tip is $5.40."])],
  watch=["Rushing: have students circle the sign of each number first.", "Skipping the check step on equations."],
  support="Pair students so each partner explains one problem out loud.",
  ch=P("v", f"{M}[3/4] × 8 + ({M}2)³", f"{M}14"))

rng = random.Random(7_2026)
def make(gen, n):
    seen, out = set(), []
    while len(out) < n:
        q = gen(rng)
        if q["q"] not in seen: seen.add(q["q"]); out.append(q)
    return out
for i, l in enumerate(L):
    c = l.get("counts", SHORT); l["n"] = i + 1
    l["sets"] = [make(l["warm"], c[0]), make(l["gen"], c[1]), make(l["gen"], c[2]), make(l["gen"], c[3])]
TEST = (make(g_add, 1) + make(g_sub, 1) + make(g_mul, 1) + make(g_div, 1) + make(g_ops, 2) + make(g_frac, 2) + make(g_dec, 2) + make(g_simp, 2)
        + make(g_eq1, 1) + make(g_eq2, 1) + make(g_eq3, 1) + make(g_ineq, 1) + make(g_pct, 2) + make(g_money, 2) + make(g_circ, 1) + make(g_area, 1) + make(g_wrat, 1) + make(g_weq, 1))

# ---------------- HTML ----------------
def mk(t, word=False):
    t = re.sub(r"(\d+)\[([^\]/]+)/([^\]]+)\]", r'\1<span class="fr"><span class="nu">\2</span><span class="de">\3</span></span>', t)
    t = re.sub(r"\[([^\]/]+)/([^\]]+)\]", r'<span class="fr"><span class="nu">\1</span><span class="de">\2</span></span>', t)
    if not word: t = re.sub(r"(?<![A-Za-z])x(?![A-Za-z])", "<i>x</i>", t)
    return t
def ans(q): return mk(q["a"], q["kind"] == "w" and not re.match(r"^x ", q["a"]))
foot = lambda n: f'<div class="foot"><span>Grade 7 Math Lesson Plans · Kind Keeping With Love</span><span>{n}</span></div>'
pages = []
def page(html, cls=""): pages.append((cls, html))

page(f"""<div class="kicker">Grade 7 · For teachers and homeschool families</div>
<h1>Grade 7 Math<br>Lesson Plans</h1>
<p>Twenty ready-to-teach lessons, each with a teacher page and a printable student worksheet. Includes a pacing guide, a unit test and every answer.</p>
<div class="rule"></div>
<div class="field"><label>Teacher</label><span></span></div><div class="field"><label>School year</label><span></span></div>
<div class="contents">""" + "".join(f"<div>{l['n']}. {l['title']}</div>" for l in L) + """<div>Unit test and answer key</div></div>
<div class="brand">Kind Keeping With Love</div>""", "cover")

page("""<div class="ph"><h2>How to use these plans</h2><span class="tag">Start here</span></div>
<div class="intro">
<p>Each lesson takes about <b>45 minutes</b> and uses two pages: a <b>teacher page</b> with the plan and answers, and a <b>student worksheet</b> to print.</p>
<div class="flowx">
<div><b>Warm-up · 5 min</b>Review of the previous lesson. Go over the answers quickly.</div>
<div><b>Teach · 15 min</b>Share the key idea and model the two worked examples out loud.</div>
<div><b>Guided practice · 10 min</b>Solve together. Students explain each step.</div>
<div><b>On your own · 10 min</b>Students work alone while you check in.</div>
<div><b>Exit ticket · 5 min</b>Three quick questions to see who's ready to move on.</div></div>
<h3 class="hh">Reading the exit ticket</h3>
<ol><li><b>All correct:</b> ready for the next lesson.</li><li><b>One wrong:</b> review the mistake at the start of the next warm-up.</li><li><b>Two or more wrong:</b> reteach with the “Support” idea on the teacher page before moving on.</li></ol>
<h3 class="hh">Homeschool tips</h3>
<ol><li>Split any lesson over two days: teach and guided practice on day 1, independent practice and exit ticket on day 2.</li>
<li>The challenge problem on each teacher page works well for students who finish early.</li>
<li>Pair these plans with the <b>Grade 7 Math Practice</b> workbook (sold separately) for extra practice. Each teacher page names the matching workbook page.</li></ol>
<h3 class="hh">About the answers</h3>
<p>Every answer in this book was checked by computer. Use 3.14 for π, and round money to the nearest cent.</p>
</div>""")

wb = {1: "Adding integers", 2: "Subtracting integers", 3: "Multiplying and dividing integers · 1", 4: "Multiplying and dividing integers · 2",
      5: "Order of operations with integers", 6: "Adding and subtracting fractions", 7: "Decimals with negative numbers", 8: "Simplifying expressions",
      9: "Two-step equations · 1", 10: "Two-step equations · 2", 11: "Two-step equations · 3", 12: "Solving inequalities", 13: "Solving proportions",
      14: "Percent problems", 15: "Percent problems", 16: "Circumference and area", 17: "Circumference and area", 18: "Word problems 1", 19: "Word problems 2", 20: "Any page for review"}
rows = "".join(f"<tr><td>Week {w + 1}</td>" + "".join(f"<td><b>{L[w * 5 + d]['n']}.</b> {L[w * 5 + d]['title']}</td>" for d in range(5)) + "</tr>" for w in range(4))
stds = [("7.NS.A.1", "Add and subtract rational numbers", "1, 2, 6, 7"), ("7.NS.A.2", "Multiply and divide rational numbers", "3, 4, 7"),
        ("7.NS.A.3", "Solve real-world problems with rational numbers", "5, 18"), ("7.EE.A.1", "Add, subtract, expand linear expressions", "8"),
        ("7.EE.B.3", "Multi-step real-world problems", "15, 18, 19"), ("7.EE.B.4a", "Solve equations px + q = r and p(x + q) = r", "9, 10, 11, 19"),
        ("7.EE.B.4b", "Solve inequalities px + q > r", "12, 19"), ("7.RP.A.2", "Proportional relationships", "13"),
        ("7.RP.A.3", "Percent problems: tax, tips, discounts, interest, percent change", "14, 15"), ("7.G.B.4", "Area and circumference of a circle", "16, 17")]
page(f"""<div class="ph"><h2>Pacing guide</h2><span class="tag">4 weeks + test</span></div>
<table class="pace"><tr><th style="width:70px"></th><th>Day 1</th><th>Day 2</th><th>Day 3</th><th>Day 4</th><th>Day 5</th></tr>{rows}
<tr><td>Week 5</td><td colspan="5"><b>Unit test</b> (2 pages, 24 questions). Answer key included.</td></tr></table>
<div class="ph" style="margin-top:26px"><h2>Standards alignment</h2><span class="tag">Common Core</span></div>
<table class="pace"><tr><th style="width:90px">Standard</th><th>Skill</th><th style="width:110px">Lessons</th></tr>""" +
     "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in stds) + "</table>")

def cells(qs, cols, start, word):
    return f'<div class="cl" style="grid-template-columns:repeat({cols},1fr)">' + "".join(
        f'<div class="c"><span class="n">{start + i}</span><div class="q{" w" if q["kind"] == "w" else ""}">{mk(q["q"], q["kind"] == "w")}</div></div>' for i, q in enumerate(qs)) + "</div>"
for l in L:
    c = l.get("counts", SHORT); cols = l.get("cols", (4, 4, 4, 3)); names = ["Warm-up", "Guided practice", "On your own", "Exit ticket"]
    akey = "".join(f'<div class="ak"><b>{nm}</b>' + "".join(f"<span><i>{sum(c[:j]) + i + 1}.</i> {ans(q)}</span>" for i, q in enumerate(st)) + "</div>" for j, (nm, st) in enumerate(zip(names, l["sets"])))
    exs = "".join(f'<div class="ex"><h4>Example {i + 1}</h4><div class="eq{" w" if e["kind"] == "w" and len(e["q"]) > 45 else ""}">{mk(e["q"], e["kind"] == "w")}</div><ol>' + "".join(f"<li>{mk(t, e['kind'] == 'w')}</li>" for t in e["steps"]) + f'</ol><div class="res">Answer: {ans(e)}</div></div>' for i, e in enumerate(l["ex"]))
    page(f"""<div class="ph"><h2{' class="long"' if len(l["title"]) > 30 else ""}>Lesson {l['n']}: {l['title']}</h2><span class="tag">{l['unit']}</span></div>
<div class="meta"><div><b>Objective</b>Students will be able to {l['obj']}</div><div><b>Standard</b>{l['std']}</div><div><b>Time</b>45 minutes</div></div>
<div class="meta m2"><div><b>Vocabulary</b>{l['vocab']}</div><div><b>Materials</b>{l['mat']}; student worksheet. Workbook page: {wb[l['n']]}.</div></div>
<div class="flow"><div><b>5 min</b>Warm-up</div><div><b>15 min</b>Teach: key idea and examples</div><div><b>10 min</b>Guided practice</div><div><b>10 min</b>On your own</div><div><b>5 min</b>Exit ticket</div></div>
<div class="keyidea"><b>Key idea</b>{mk(l['key'], True)}</div>
<div class="exs">{exs}</div>
<div class="three"><div><h4>Watch for</h4><ul>{''.join(f'<li>{w}</li>' for w in l['watch'])}</ul></div>
<div><h4>Support</h4><p>{l['support']}</p></div>
<div><h4>Challenge</h4><p>{mk(l['ch']['q'], l['ch']['kind'] == 'w')}</p><p class="cha">Answer: {ans(l['ch'])}</p></div></div>
<div class="akey"><h4>Answer key · student worksheet</h4>{akey}</div>""", "tp")
    st, html = 1, ""
    for j, nm in enumerate(names):
        tips = ["Review from last lesson.", "Work these with your teacher.", "Show your work.", "Hand this in when you're done."]
        html += f'<div class="sec{" exit" if j == 3 else ""}" style="flex:{[1, 1, 2, 1][j] if l["gen"] not in (g_wrat, g_weq, g_money) else [1, 1, 2, 1][j]}"><h3>{nm} <span>{tips[j]}</span></h3>{cells(l["sets"][j], cols[j], st, l["gen"])}</div>'
        st += c[j]
    page(f"""<div class="ph"><h2>{l['title']}</h2><span class="tag">Lesson {l['n']} · Student worksheet</span></div>
<div class="namebar"><div class="field"><label>Name</label><span></span></div><div class="field"><label>Date</label><span></span></div></div>
<div class="keyidea small"><b>Remember</b>{mk(l['key'], True)}</div>{html}""", "sp")

for half in range(2):
    qs = TEST[half * 12:(half + 1) * 12]
    page(f"""<div class="ph"><h2>Unit test{' (continued)' if half else ''}</h2><span class="tag">Grade 7 · Page {half + 1} of 2</span></div>
{'<div class="namebar"><div class="field"><label>Name</label><span></span></div><div class="field"><label>Date</label><span></span></div><div class="field" style="flex:.5"><label>Score</label><span></span><label>/ 24</label></div></div>' if not half else '<p class="sub">Show your work. Use 3.14 for π. Round money to the nearest cent.</p>'}
<div class="sec" style="flex:1">{cells(qs, 3, half * 12 + 1, None)}</div>""", "sp test")
page("""<div class="ph"><h2>Unit test answer key</h2><span class="tag">Grade 7</span></div>
<div class="tkey">""" + "".join(f"<div><i>{i + 1}.</i> {ans(q)}</div>" for i, q in enumerate(TEST)) + """</div>
<p class="sub" style="margin-top:20px">Questions 1–2 integers · 3–4 multiplying and dividing · 5–6 order of operations · 7–8 fractions · 9–10 decimals · 11–12 expressions · 13–15 equations · 16 inequalities · 17–18 percents · 19–20 money · 21–22 circles · 23–24 word problems</p>""")
page("""<div class="ph"><h2>Lesson plan template</h2><span class="tag">Make your own</span></div>
<div class="meta"><div><b>Lesson</b><span class="bl"></span></div><div><b>Standard</b><span class="bl"></span></div><div><b>Date</b><span class="bl"></span></div></div>
<div class="tmpl">""" + "".join(f'<div style="flex:{f}"><b>{t}</b></div>' for t, f in [("Objective: students will be able to…", 1), ("Vocabulary and materials", 1), ("Warm-up · 5 min", 1.2), ("Teach · 15 min", 2.4), ("Guided practice · 10 min", 1.5), ("On your own · 10 min", 1.2), ("Exit ticket · 5 min", 1), ("Notes: who needs support or a challenge?", 1.2)]) + "</div>")

css = """
.cover h1{font-size:50pt}.cover .contents{columns:2;font-size:9pt;line-height:1.65}
.brand{position:absolute;bottom:.7in;left:1in;font-size:9pt;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600}
.fr{display:inline-flex;flex-direction:column;align-items:center;vertical-align:middle;line-height:1.05;margin:0 2px;font-size:.92em}
.fr .nu{border-bottom:1.3px solid currentColor;padding:0 2px}.fr .de{padding:0 2px}
.flowx{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:6px 0 18px}.flowx div{border:1px solid var(--line);border-radius:8px;padding:9px 10px;font-size:9pt;line-height:1.45;color:var(--muted)}
.flowx b{display:block;color:var(--accent);font-size:9pt;margin-bottom:4px}
.hh{font-size:10pt;text-transform:uppercase;letter-spacing:.1em;color:var(--accent);margin:16px 0 6px}
.pace td{padding:7px 8px;font-size:9pt;vertical-align:top;line-height:1.35}
.namebar{display:flex;gap:18px;margin-bottom:10px}.namebar .field{flex:1;margin:0}
.flow{display:grid;grid-template-columns:1fr 1.6fr 1.2fr 1fr 1fr;gap:6px;margin-bottom:10px}.flow div{background:#fffdfa;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:9.5pt;line-height:1.3}.flow b{display:block;color:var(--accent);font-size:8pt}
.tp{font-size:10.5pt}.tp .ph h2{font-size:19pt}
.meta{display:grid;grid-template-columns:3fr 1fr 1fr;gap:8px;margin-bottom:8px}.meta.m2{grid-template-columns:1fr 1.6fr}
.meta div{border:1px solid var(--line);border-radius:8px;padding:6px 10px;line-height:1.4}.meta b,.three h4,.ex h4,.akey h4{display:block;font-size:7.5pt;text-transform:uppercase;letter-spacing:.1em;color:var(--accent);margin:0 0 2px}
.tp .keyidea{font-size:11pt;padding:11px 16px}.tp .three>div,.tp .meta div{padding:8px 12px}
.keyidea{background:var(--soft);border-left:4px solid var(--accent);border-radius:6px;padding:9px 14px;line-height:1.55;margin-bottom:10px}.keyidea b:first-child{display:block;font-size:7.5pt;text-transform:uppercase;letter-spacing:.1em;color:var(--accent)}
.keyidea.small{font-size:8.8pt;padding:6px 12px;line-height:1.45;margin-bottom:8px}
.exs{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px}.ex{border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.ex{padding:10px 14px}.ex .eq.w{font-size:11pt;font-weight:500;line-height:1.45}.tp .ph h2.long{font-size:15.5pt;white-space:nowrap}.ex .eq{font-size:14pt;font-weight:600;margin:2px 0 4px;line-height:1.5}.ex ol{margin:0;padding-left:18px;line-height:1.5}.ex .res{margin-top:4px;font-weight:600;color:var(--accent)}
.three{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:10px;margin-bottom:10px}.three>div{border:1px solid var(--line);border-radius:8px;padding:8px 12px;line-height:1.45}
.three ul{margin:0;padding-left:16px}.three p{margin:0}.three .cha{margin-top:5px;font-weight:600;color:var(--accent)}
.akey{border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin-top:auto;margin-bottom:12px}.ak{display:flex;flex-wrap:wrap;gap:3px 16px;line-height:1.6;font-size:10pt;padding:3px 0;border-top:1px solid #efe7de}.ak:first-of-type{border-top:0}
.ak>b{width:100px;font-size:8pt;color:var(--muted)}.ak i,.tkey i{color:var(--muted);font-style:normal;font-size:.85em;margin-right:2px}
.sp .sec{display:flex;flex-direction:column;min-height:0;margin-bottom:8px}.sp .sec h3{margin:0 0 5px;font-size:9pt;text-transform:uppercase;letter-spacing:.1em;color:var(--accent)}
.sp .sec h3 span{text-transform:none;letter-spacing:0;color:var(--muted);font-weight:400;margin-left:6px}
.sec.exit{border:1.5px dashed var(--accent);border-radius:10px;padding:8px 10px 10px}
.cl{flex:1;display:grid;gap:8px;grid-auto-rows:1fr;min-height:0}.c{border:1px solid #ebe2d8;border-radius:8px;padding:6px 10px;display:flex;gap:6px;min-height:0;overflow:hidden}
.c .n{font-size:7.5pt;color:var(--accent);font-weight:700;min-width:12px}.c .q{font-size:12pt;line-height:1.5;font-weight:500}.c .q.w{font-size:10.5pt;font-weight:400;line-height:1.45}
.test .c .q{font-size:11pt}.test .c .q.w{font-size:10pt}
.tkey{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px 20px;font-size:11pt}.tkey div{border-bottom:1px solid #efe7de;padding:6px 0}
.tmpl{flex:1;display:flex;flex-direction:column;gap:8px;margin-bottom:12px}.tmpl div{border:1px solid var(--line);border-radius:8px;padding:8px 12px}.tmpl b{font-size:8pt;text-transform:uppercase;letter-spacing:.1em;color:var(--accent)}
.bl{display:block;height:18px}
"""
html = ("<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><title>Grade 7 Math Lesson Plans</title>"
        "<link rel='stylesheet' href='../../caregiver/style.css'><style>" + css + "</style></head><body>" +
        "".join(f'<section class="page {c}">{h}{foot(i + 1) if i else ""}</section>' for i, (c, h) in enumerate(pages)) + "</body></html>")
os.makedirs("lessons/grade7", exist_ok=True)
open("lessons/grade7/lessons.html", "w").write(html)
allp = []
for l in L:
    for e in l["ex"]: allp.append(dict(e, where=f"L{l['n']} example"))
    allp.append(dict(l["ch"], where=f"L{l['n']} challenge"))
    for j, st in enumerate(l["sets"]):
        for q in st: allp.append(dict(q, where=f"L{l['n']} set{j}"))
for q in TEST: allp.append(dict(q, where="test"))
json.dump([{k: v for k, v in q.items() if k != "steps"} | ({"steps": q["steps"]} if "steps" in q else {}) for q in allp], open("lessons/grade7/problems.json", "w"), ensure_ascii=False, indent=0)
print(len(pages), "pages,", len(allp), "problems")
