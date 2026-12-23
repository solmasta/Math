"""Usage: python3 tools/verify_lessons.py lessons/grade7/problems.json
Re-solves every printed problem from its display text with SymPy and compares it with the printed answer."""
import json, re, sys
from sympy import Abs, Rational, S, Symbol, expand, floor, ceiling, nsimplify, solve, solve_univariate_inequality, Eq, Lt, Gt, Le, Ge
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, rationalize
T = standard_transformations + (implicit_multiplication_application, rationalize)
x = Symbol("x", real=True)
SUP = {"²": "**2", "³": "**3", "⁴": "**4", "⁵": "**5"}
def py(t):
    t = t.replace("\u2212", "-").replace("×", "*").replace("÷", "/")
    t = re.sub(r"(\d+)\[([^\]/]+)/([^\]]+)\]", r"(\1+(\2)/(\3))", t)
    t = re.sub(r"\[([^\]/]+)/([^\]]+)\]", r"((\1)/(\2))", t)
    t = re.sub(r"\|([^|]+)\|", r"Abs(\1)", t)
    for k, v in SUP.items(): t = t.replace(k, v)
    return t
E = lambda t: parse_expr(py(t), local_dict={"x": x, "Abs": Abs}, transformations=T)
OPS = {"<": Lt, ">": Gt, "≤": Le, "≥": Ge}
def first_num(a):
    a = a.replace("\u2212", "-").replace(",", "")
    f = re.search(r"-?(\d+)?\[\d+/\d+\]", a)
    if f: return E(f.group(0))
    m = re.search(r"-?\$?-?\d+(\.\d+)?(\[\d+/\d+\])?", a)
    t = m.group(0).replace("$", "")
    if t.startswith("--"): t = t[1:]
    return E(t) if "[" not in t else E(t)
def check(q):
    k, Q, A = q["kind"], q["q"], q["a"]
    if k == "v": return E(Q) - E(A) == 0
    if k == "s": return expand(E(Q) - E(A)) == 0 and "(" not in A
    if k == "eq":
        l, r = Q.split("="); sol = solve(Eq(E(l), E(r)), x)
        return len(sol) == 1 and A.startswith("x = ") and sol[0] == E(A[4:])
    if k == "in":
        op = next(o for o in OPS if o in Q); l, r = Q.split(op)
        got = solve_univariate_inequality(OPS[op](E(l), E(r)), x, relational=False)
        aop = next(o for o in OPS if o in A); al, ar = A.split(aop)
        want = solve_univariate_inequality(OPS[aop](E(al), E(ar)), x, relational=False)
        return got == want
    if k == "w":
        v = parse_expr(q["chk"], local_dict={"floor": floor, "ceiling": ceiling}, transformations=T)
        a = first_num(A)
        if "−$" in A or A.strip().startswith("−"): a = -abs(a)
        return abs(float(v) - float(a)) < 0.005
    raise ValueError(k)
d = json.load(open(sys.argv[1])); bad = 0
for q in d:
    try: ok = check(q)
    except Exception as e: ok = False; print("ERR", q["where"], q["q"], "→", q["a"], e)
    else:
        if not ok: print("WRONG", q["where"], q["q"], "→", q["a"])
    bad += not ok
print(f"{sys.argv[1]}: checked {len(d)} problems, {bad} errors")
