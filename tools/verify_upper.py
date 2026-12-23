# Usage: python3 tools/verify_upper.py dump.json
# Independently re-solves every printed problem (read from the page text) with SymPy and compares it with the printed answer key.
from sympy import *
import json, re, sys, math
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, rationalize

TR = standard_transformations + (implicit_multiplication_application, rationalize)
x, y, k, m, n = symbols('x y k m n')
LD = {'x': x, 'y': y, 'k': k, 'm': m, 'n': n, 'E': E, 'I': I, 'pi': pi, 'cbrt': lambda z: real_root(z, 3)}
RA = lambda s: Rational(s.replace('\u2212', '-'))

def fix_logs(s):
    out, i = '', 0
    while i < len(s):
        mm = re.match(r'log_\(([^)]*)\)\s*|log\s+|ln\s+', s[i:])
        if mm and (i == 0 or not s[i - 1].isalpha()):
            g = mm.group(0)
            base = mm.group(1) if g.startswith('log_') else ('10' if g.startswith('log') else None)
            j = i + len(g)
            if s[j] == '(':
                d, q = 0, j
                while True:
                    if s[q] == '(': d += 1
                    elif s[q] == ')':
                        d -= 1
                        if d == 0: break
                    q += 1
                arg = s[j:q + 1]; j = q + 1
            else:
                arg = re.match(r'[^\s=]+', s[j:]).group(0); j += len(arg)
            out += f'log({arg},{base})' if base else f'log({arg})'
            i = j; continue
        out += s[i]; i += 1
    return out

def N(s, cplx=False, deg=True):
    s = s.replace('\u2212', '-').replace('\u2011', '-').replace('–', '-').replace('×', '*').replace('·', '*').replace('÷', '/')
    s = s.replace('π', 'pi').replace('≤', '<=').replace('≥', '>=').replace('√(', 'sqrt(').replace('∛(', 'cbrt(')
    s = re.sub(r'(sin|cos|tan)\^\(-1\)\(', r'a\1(', s)
    s = fix_logs(s)
    s = re.sub(r'(\d),(?=\d{3}\b)', r'\1', s)
    s = re.sub(r'(\d+(?:\.\d+)?)% of', r'(\1/100)*', s)
    if deg: s = re.sub(r'(\d+(?:\.\d+)?)°', r'(\1*pi/180)', s)
    s = s.replace('^', '**')
    s = re.sub(r'(?<![A-Za-z])e(?![A-Za-z(])', 'E', s)
    if cplx: s = re.sub(r'(?<![A-Za-z])i(?![A-Za-z])', 'I', s)
    return s.strip().rstrip('=').strip()

P = lambda s, cplx=False: parse_expr(N(s, cplx), transformations=TR, local_dict=LD)
def same(a, b):
    try:
        d = simplify(a - b)
        if d == 0: return True
        return bool(d.is_number) and abs(complex(d.evalf(30))) < 1e-9
    except Exception: return False
num = lambda s: [Rational(v) for v in re.findall(r'-?\d+(?:\.\d+)?', N(s))]
def keynum(s):
    s = s.replace('$', '').replace('%', '').replace('°', '')
    s = re.sub(r'\s+(cm|in|ft|m)(\^\(\d\))?$', '', s.strip())
    return P(s)
def close(a, b, tol): return abs(float(a) - float(b)) <= tol + 1e-9
def pts(t): return [(RA(a), Rational(b)) for a, b in re.findall(r'\((-?[\d.]+), (-?[\d.]+)\)', N(t))]
def plusminus(e):
    return [e.replace('±', '+', 1), e.replace('±', '-', 1)] if '±' in e else [e]
def matrices(t):
    return [Matrix(eval(mm)) for mm in re.findall(r'\[\[.*?\]\]', N(t))]

def check(v, t, a):
    tt = t.replace('\u2212', '-').replace('\u2011', '-')
    hid = tt.split('§')[1].split() if '§' in tt else None
    if v in ('eval', 'evalC'):
        p = P(t, v == 'evalC')
        if a.strip() == 'undefined': return p.has(zoo) or p == nan or not p.is_finite
        return same(p, P(a, v == 'evalC'))
    if v == 'simp': return same(P(t), P(a))
    if v == 'expand': A = P(a); return same(P(t), A) and expand(A) == A
    if v == 'factor': A = P(a); return factor(expand(P(t))) == A and (A.is_Mul or A.is_Pow)
    if v == 'rad':
        ok = same(P(t), P(a))
        for kind, arg in re.findall(r'([√∛])\((\d+)\)', a):
            nn = int(arg); pw = 2 if kind == '√' else 3
            ok &= all(nn % (f ** pw) for f in range(2, nn + 1) if f ** pw <= nn)
        return ok
    if v in ('solve', 'solveC'):
        L, Rr = tt.split('§')[0].split('=')
        L, Rr = P(L, v == 'solveC'), P(Rr, v == 'solveC')
        sols = solve(Eq(L, Rr), x)
        if v == 'solve':
            good = []
            for s_ in sols:
                val = complex((L - Rr).subs(x, s_).evalf(30))
                if abs(complex(s_.evalf()).imag) < 1e-12 and abs(val) < 1e-9:
                    lv, rv = complex(L.subs(x, s_).evalf()), complex(Rr.subs(x, s_).evalf())
                    if abs(lv.imag) < 1e-9 and abs(rv.imag) < 1e-9: good.append(s_)
            sols = good
        keyv = []
        for part in a.split(', '):
            e = part.split('=', 1)[1]
            keyv += [P(z, v == 'solveC') for z in plusminus(e)]
        return len(keyv) == len(sols) and all(any(same(kv, s_) for s_ in sols) for kv in keyv)
    if v == 'ineq':
        return solveset(P(t), x, S.Reals) == solveset(P(a), x, S.Reals)
    if v == 'system':
        e1, e2 = t.split(';')
        sol = solve([Eq(P(e.split('=')[0]), P(e.split('=')[1])) for e in (e1, e2)], [x, y], dict=True)
        (X, Y), = pts(a)
        return len(sol) == 1 and same(sol[0][x], X) and same(sol[0][y], Y)
    if v == 'rewrite':
        L, Rr = t.split('=')
        return same(solve(Eq(P(L), P(Rr)), y)[0], P(a.split('=', 1)[1]))
    if v == 'sci':
        ok = same(P(t), P(a))
        if '10^' in a: mant = float(re.match(r'\s*(-?[\d.]+)', a).group(1)); ok &= 1 <= abs(mant) < 10
        else: ok &= '×' not in a
        return ok
    if v == 'gcf': p, q = [int(z) for z in num(t)]; return int(a) == math.gcd(p, q)
    if v == 'lcm': p, q = [int(z) for z in num(t)]; return int(a) == p * q // math.gcd(p, q)
    if v == 'ratio':
        L, Rr = tt.split('=')
        (p1, q1), (p2, q2) = [[None if '☐' in z else Rational(z.strip()) for z in side.split(':')] for side in (L, Rr)]
        A = RA(a)
        if p1 is None: return A == p2 * q1 / q2
        if p2 is None: return A == p1 * q2 / q1
        if q2 is None: return A == q1 * p2 / p1
    if v == 'rate': X, Y = num(tt.replace('$', ''))[:2]; return RA(a.replace('$', '')) == X / Y
    if v == 'subs':
        expr, cond = tt.split(', when ')
        sub = {Symbol(s_): Rational(val) for s_, val in re.findall(r'([a-z]) = (-?\d+)', cond)}
        return same(P(expr).subs(sub), P(a))
    if v == 'area':
        nums = num(tt); shape = tt.split()[0]
        if tt.strip().endswith('Perimeter'): val = 2 * (nums[0] + nums[1])
        elif shape == 'Rectangle' or shape == 'Parallelogram': val = nums[0] * nums[1]
        elif shape == 'Triangle': val = nums[0] * nums[1] / 2
        elif shape == 'Trapezoid': val = (nums[0] + nums[1]) * nums[2] / 2
        return same(keynum(a), val)
    if v == 'pct':
        nums = num(tt.replace('$', ''))
        if 'Sale price' in tt: val = nums[0] * (1 - nums[1] / 100)
        elif 'Tip' in tt: val = nums[0] * nums[1] / 100
        elif 'Total' in tt: val = nums[0] * (1 + nums[1] / 100)
        elif 'increase' in tt: val = (nums[1] - nums[0]) / nums[0] * 100
        else: val = (nums[0] - nums[1]) / nums[0] * 100
        return close(keynum(a), val, 0.005)
    if v == 'circ314':
        r = num(tt)[0] / (2 if 'Diameter' in tt else 1)
        val = Rational('3.14') * (r * r if 'Area' in tt else 2 * r)
        return same(keynum(a), val)
    if v == 'slope': (x1, y1), (x2, y2) = pts(t); return same(P(a), (y2 - y1) / (x2 - x1))
    if v == 'line2': r = P(a.split('=', 1)[1]); return all(same(r.subs(x, X), Y) for X, Y in pts(t))
    if v == 'pyth':
        _, vv, hh, cc, rd = hid
        if cc == 'x': val = sqrt(Rational(vv) ** 2 + Rational(hh) ** 2)
        elif vv == 'x': val = sqrt(Rational(cc) ** 2 - Rational(hh) ** 2)
        else: val = sqrt(Rational(cc) ** 2 - Rational(vv) ** 2)
        return close(RA(a), val, 0.05) if rd == '1' else same(P(a), val)
    if v == 'vol':
        nums = num(tt); sh = tt.split(' · ')[0]
        if 'Surface' in tt:
            if sh == 'Rectangular prism': l, w, h = nums; val = 2 * (l * w + l * h + w * h)
            elif sh == 'Cylinder': r, h = nums; val = 2 * pi * r * r + 2 * pi * r * h
            elif sh == 'Sphere': val = 4 * pi * nums[0] ** 2
            elif sh == 'Cube': val = 6 * nums[0] ** 2
        else:
            if sh == 'Rectangular prism': l, w, h = nums; val = l * w * h
            elif sh == 'Cylinder': r, h = nums; val = pi * r * r * h
            elif sh == 'Cone': r, h = nums; val = pi * r * r * h / 3
            elif sh == 'Sphere': val = Rational(4, 3) * pi * nums[0] ** 3
            elif sh == 'Square pyramid': s_, h = nums; val = s_ * s_ * h / 3
        return same(keynum(a), val)
    if v == 'feval':
        mm = re.match(r'f\(x\) = (.*)\. Find f\((.*)\)\.', tt.strip())
        return same(P(mm.group(1)).subs(x, P(mm.group(2))), P(a))
    if v == 'angle':
        nums = num(tt.replace('°', ''))
        if tt.startswith('Complement'): val = 90 - nums[0]
        elif tt.startswith('Supplement'): val = 180 - nums[0]
        elif tt.startswith('Triangle'): val = 180 - nums[0] - nums[1]
        elif tt.startswith('Vertical'): val = nums[0]
        elif tt.startswith('Isosceles'): val = (180 - nums[0]) / 2
        return RA(a.replace('°', '')) == val
    if v == 'polyang':
        names = {'triangle': 3, 'quadrilateral': 4, 'pentagon': 5, 'hexagon': 6, 'octagon': 8, 'nonagon': 9, 'decagon': 10, 'dodecagon': 12}
        nn = names[re.search(r'(\w+) =', tt).group(1)]
        val = (nn - 2) * 180 if 'sum' in tt else Rational((nn - 2) * 180, nn) if 'interior' in tt else Rational(360, nn)
        return RA(a.replace('°', '')) == val
    if v == 'circpi':
        nums = num(tt.replace('°', ''))
        r = nums[0] / 2 if tt.startswith('Diameter') else nums[0]
        if 'Circumference' in tt: val = 2 * pi * r
        elif 'Arc' in tt: val = 2 * pi * r * nums[1] / 360
        elif 'Sector' in tt: val = pi * r * r * nums[1] / 360
        else: val = pi * r * r
        return same(keynum(a), val)
    if v == 'special':
        parts = [z.strip() for z in tt.split('·')]
        tri = 45 if parts[0].startswith('45') else 30
        ratio = {'leg': 1, 'hypotenuse': sqrt(2)} if tri == 45 else {'short leg': 1, 'long leg': sqrt(3), 'hypotenuse': 2}
        gname, gval = parts[1].split(' = '); fname = parts[2].rstrip(' =').strip()
        unit = P(gval) / ratio[gname]
        return same(P(a), unit * ratio[fname])
    if v == 'trig3':
        o, ad, hy = [Rational(z) for z in hid[1:]]
        assert o ** 2 + ad ** 2 == hy ** 2
        ks = [P(z) for z in a.split(', ')]
        return same(ks[0], o / hy) and same(ks[1], ad / hy) and same(ks[2], o / ad)
    if v == 'trigx':
        if hid[0] == 'trigang': o, ad = float(hid[1]), float(hid[2]); return close(float(a.replace('°', '')), math.degrees(math.atan(o / ad)), 0.05)
        th, known, val, find = math.radians(float(hid[1])), hid[2], float(hid[3]), hid[4]
        f = {('hyp', 'opp'): lambda: val * math.sin(th), ('hyp', 'adj'): lambda: val * math.cos(th), ('adj', 'opp'): lambda: val * math.tan(th),
             ('opp', 'hyp'): lambda: val / math.sin(th)}[(known, find)]()
        return close(float(a), f, 0.05)
    if v == 'dist': (x1, y1), (x2, y2) = pts(t); return same(P(a), sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2))
    if v == 'mid': (x1, y1), (x2, y2) = pts(t); (X, Y), = pts(a); return X == (x1 + x2) / 2 and Y == (y1 + y2) / 2
    if v == 'similar':
        given = dict((p_, Rational(q_)) for p_, q_ in re.findall(r'([A-F]{2}) = (\d+)', tt))
        ask = re.search(r'([A-F]{2}) =\s*$', tt).group(1)
        pairs = [('AB', 'DE'), ('BC', 'EF'), ('AC', 'DF')]
        kk = next(given[q_] / given[p_] for p_, q_ in pairs if p_ in given and q_ in given)
        for p_, q_ in pairs:
            if ask == q_: return RA(a) == given[p_] * kk
            if ask == p_: return RA(a) == given[q_] / kk
    if v == 'parperp':
        slope = Poly(P(tt.split('y = ')[1]), x).coeff_monomial(x)
        want = -1 / slope if 'perpendicular' in tt else slope
        return same(P(a), want)
    if v == 'transf':
        (X, Y) = pts(tt.split('→')[0])[0]; (A_, B_), = pts(a)
        if 'x-axis' in tt: w = (X, -Y)
        elif 'y-axis' in tt: w = (-X, Y)
        elif 'y = x' in tt: w = (Y, X)
        elif 'translated' in tt: (dx, dy), = pts(tt.split('by')[1]); w = (X + dx, Y + dy)
        elif '90°' in tt: w = (-Y, X)
        elif '180°' in tt: w = (-X, -Y)
        elif '270°' in tt: w = (Y, -X)
        elif 'dilated' in tt: s_ = num(tt.split('factor of')[1])[0]; w = (s_ * X, s_ * Y)
        return (A_, B_) == w
    if v == 'fops':
        mm = re.match(r'f\(x\) = (.*), g\(x\) = (.*)\.;?\s*Find (.*)\.', tt.replace(';', ' ').strip())
        F, G, req = P(mm.group(1)), P(mm.group(2)), mm.group(3).strip()
        f = lambda z: F.subs(x, z); g = lambda z: G.subs(x, z)
        r_ = re.match(r'f\(g\((.*)\)\)$', req) or re.match(r'g\(f\((.*)\)\)$', req) or re.match(r'\(f (.) g\)\((.*)\)$', req)
        if req.startswith('f(g('): val = f(g(P(r_.group(1))))
        elif req.startswith('g(f('): val = g(f(P(r_.group(1))))
        else:
            op, z = r_.group(1), P(r_.group(2))
            val = f(z) + g(z) if op == '+' else f(z) - g(z) if op == '-' else f(z) * g(z)
        return same(val, P(a))
    if v == 'inv':
        F = P(tt.split('=', 1)[1]); Gi = P(a.split('=', 1)[1])
        return all(same(F.subs(x, Gi.subs(x, z)), z) for z in (-7, -1, 1, 2, 5)) and all(same(Gi.subs(x, F.subs(x, z)), z) for z in (-3, 1, 2, 5))
    if v == 'seq':
        terms = [Rational(z) for z in re.findall(r'-?\d+', tt.split(':')[1].split('...')[0])]
        nn = int(re.search(r'a_\((\d+)\)', tt).group(1))
        if tt.startswith('Arithmetic'): d = terms[1] - terms[0]; assert all(terms[i + 1] - terms[i] == d for i in range(3)); val = terms[0] + (nn - 1) * d
        else: r = terms[1] / terms[0]; assert all(terms[i + 1] == terms[i] * r for i in range(3)); val = terms[0] * r ** (nn - 1)
        return RA(a) == val
    if v == 'degrad':
        if '°' in tt: return same(P(a), Rational(num(tt.replace('°', ''))[0]) * pi / 180)
        return RA(a.replace('°', '')) == simplify(P(t) * 180 / pi)
    if v == 'laws':
        g = dict((p_, float(q_)) for p_, q_ in re.findall(r'([ABCabc]) = ([\d.]+)', tt)); R_ = math.radians
        if 'Find b' in tt: val = g['a'] * math.sin(R_(g['B'])) / math.sin(R_(g['A']))
        elif 'Find c' in tt: val = math.sqrt(g['a'] ** 2 + g['b'] ** 2 - 2 * g['a'] * g['b'] * math.cos(R_(g['C'])))
        else: val = math.degrees(math.acos((g['a'] ** 2 + g['b'] ** 2 - g['c'] ** 2) / (2 * g['a'] * g['b'])))
        return close(float(a.replace('°', '')), val, 0.05)
    if v == 'money':
        mm = re.match(r'\$([\d,]+) at (\d+)% compounded (\w+) for (\d+) years', tt)
        Pp, r, nm, tY = float(mm.group(1).replace(',', '')), float(mm.group(2)) / 100, mm.group(3), float(mm.group(4))
        nn = {'yearly': 1, 'quarterly': 4, 'monthly': 12}.get(nm)
        val = Pp * (1 + r / nn) ** (nn * tY) if nn else Pp * math.exp(r * tY)
        return close(float(a.replace('$', '').replace(',', '')), val, 0.005)
    if v == 'series':
        s_ = N(tt)
        if s_.startswith('Sum of the first'):
            nn = int(re.search(r'first (\d+) terms', s_).group(1)); terms = [Rational(z) for z in re.findall(r'-?\d+', s_.split(':')[1])]
            if terms[1] - terms[0] == terms[2] - terms[1]: d = terms[1] - terms[0]; val = sum(terms[0] + i * d for i in range(nn))
            else: r = terms[1] / terms[0]; assert terms[2] == terms[1] * r; val = sum(terms[0] * r ** i for i in range(nn))
        elif s_.startswith('Σ'):
            mm = re.match(r'Σ_\(k=(\d+)\)\*\*\((\d+)\)\s*(.*)$', s_)
            val = summation(P(mm.group(3)), (k, int(mm.group(1)), int(mm.group(2))))
        else:
            terms = [Rational(z.replace(' ', '')) for z in re.findall(r'-?\s?\d+', s_.split('...')[0])]
            r = terms[1] / terms[0]; assert terms[2] == terms[1] * r and abs(r) < 1; val = terms[0] / (1 - r)
        return same(P(a), val)
    if v == 'det': M, = matrices(t); return Integer(int(N(a))) == M.det()
    if v == 'mat':
        s_ = N(t)
        expr = re.sub(r'\[\[.*?\]\]', lambda mm: f'Matrix({mm.group(0)})', s_)
        expr = re.sub(r'(\d)Matrix', r'\1*Matrix', expr).replace('-Matrix', '-1*Matrix').replace('**(-1)', '.inv()')
        val = eval(expr, {'Matrix': Matrix})
        rows = [[Rational(z) for z in r.split(', ')] for r in N(a).strip('[]').split('; ')]
        return Matrix(rows) == val
    if v == 'vec':
        vs = re.findall(r'⟨(-?\d+), (-?\d+)⟩', tt); u, w = [Matrix([int(p_), int(q_)]) for p_, q_ in vs[:2]]
        req = tt.split('Find ')[1].rstrip('.').strip()
        if req == '|u|': val = sqrt(u.dot(u))
        elif req == 'u · v': val = u.dot(w)
        elif req == 'u + v': val = u + w
        else: mm = re.match(r'(\d*)u - (\d*)v', req); val = int(mm.group(1) or 1) * u - int(mm.group(2) or 1) * w
        if isinstance(val, Matrix): (p_, q_), = re.findall(r'⟨(-?\d+), (-?\d+)⟩', a.replace('\u2212', '-')); return Matrix([int(p_), int(q_)]) == val
        return same(P(a), val)
    if v == 'lim':
        mm = re.match(r'lim_\(x→(.+?)\)\s*(.*?)\s*=?\s*$', tt)
        pt_ = oo if mm.group(1) == '∞' else P(mm.group(1))
        return same(limit(P(mm.group(2)), x, pt_), P(a))
    if v == 'deriv':
        mm = re.match(r'\(?\(d\)/\(dx\)\)?\((.*)\)\s*$', tt.strip())
        return same(diff(P(mm.group(1)), x), P(a))
    raise Exception('no checker for ' + v)

def check_wp(v, a):
    if v.startswith('str:'): return a.replace('\u2212', '-') == v[4:]
    if v.startswith('sym:'): return same(P(a), P(v[4:]))
    if v.startswith('symy:'): return same(P(a.split('=', 1)[1]), P(v[5:]))
    val = eval(v, {**math.__dict__, 'round': round, 'pi': math.pi})
    s_ = a.replace('$', '').replace('%', '').replace('°F', '').replace('°', '').replace('\u2212', '-')
    s_ = N(s_)
    for _ in range(4): s_ = re.sub(r'\s+[a-zA-Z/]+(\*\*\(\d\))?\s*$', '', s_)
    kv = float(parse_expr(s_, transformations=TR, local_dict=LD).evalf())
    return abs(kv - val) <= 1e-6 * max(1, abs(val))

def main():
    d = json.load(open(sys.argv[1]))
    checked = errors = 0
    if d['errors']: print('PAGE ERRORS', d['errors']); errors += 1
    for sec in d['secs']:
        key = d['keys'].get(sec['t'])
        if key is None: print('MISSING KEY', sec['t']); errors += 1; continue
        if len(key) != len(sec['items']): print('COUNT MISMATCH', sec['t']); errors += 1
        for i, it in enumerate(sec['items']):
            checked += 1
            try: ok = check(it['v'], it['t'], key[i])
            except Exception as e: ok = False; print('  ERR', e)
            if not ok: errors += 1; print('WRONG:', sec['t'], '#%d' % (i + 1), '|', it['t'], '| key:', key[i])
    for meta in d['meta']:
        if meta['wp']:
            for i, v in enumerate(meta['wp']):
                checked += 1; a = d['keys'][meta['label']][i]
                try: ok = check_wp(v, a)
                except Exception as e: ok = False; print('  ERR', e)
                if not ok: errors += 1; print('WRONG WP:', meta['label'], i + 1, a, v)
    print(f'{sys.argv[1]}: checked {checked} problems, {errors} errors')

if __name__ == '__main__':
    main()
