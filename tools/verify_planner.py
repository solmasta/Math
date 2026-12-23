"""Usage: python3 tools/verify_planner.py planner/caregiver2027
Independently checks the dated planner: calendar grids, weekly pages, holidays and PDF links."""
import re, sys, json, datetime as dt, glob, holidays
from pypdf import PdfReader
d = sys.argv[1]; html = open(f"{d}/planner.html").read(); bad = []
D = dt.date.fromisoformat
# month grids: Sunday-first columns
cells = re.findall(r'data-date="([\d-]+)" data-col="(\d)"', html)
for s, c in cells:
    if (D(s).weekday() + 1) % 7 != int(c): bad.append(f"grid {s} col {c}")
# weekly pages: each 2027 day exactly once, correct weekday
wd = re.findall(r'data-date="([\d-]+)" data-wd="(\d)"', html)
for s, w in wd:
    if D(s).weekday() != int(w): bad.append(f"week {s} wd {w}")
days = [D(s) for s, _ in wd]; y = [x for x in days if x.year == 2027]
if len(y) != 365 or len(set(y)) != 365: bad.append(f"weekly pages cover {len(set(y))} distinct 2027 days ({len(y)} entries)")
# month grids cover each 2027 day exactly once as an in-month cell
inm = re.findall(r'<div class="dc" data-date="([\d-]+)"', html)
if sorted(inm) != [ (dt.date(2027,1,1)+dt.timedelta(i)).isoformat() for i in range(365)]: bad.append("month grids do not cover 2027 exactly")
# holidays vs the holidays package and independent date rules
H = {D(k): v for k, v in json.load(open(f"{d}/holidays.json")).items()}
fed = {k: v for k, v in holidays.US(years=2027, observed=False).items()}
for k, v in fed.items():
    if k not in H: bad.append(f"missing federal holiday {k} {v}")
for k in H:
    if k in fed: continue
    n = H[k]; ok = {"Valentine's Day": k == dt.date(2027, 2, 14), "Halloween": k == dt.date(2027, 10, 31), "Christmas Eve": k == dt.date(2027, 12, 24),
        "New Year's Eve": k == dt.date(2027, 12, 31), "Easter": k == dt.date(2027, 3, 28),
        "Mother's Day": k.month == 5 and k.weekday() == 6 and 8 <= k.day <= 14, "Father's Day": k.month == 6 and k.weekday() == 6 and 15 <= k.day <= 21,
        "Daylight saving time begins": k.month == 3 and k.weekday() == 6 and 8 <= k.day <= 14,
        "Daylight saving time ends": k.month == 11 and k.weekday() == 6 and 1 <= k.day <= 7}.get(n)
    if not ok: bad.append(f"unverified holiday {k} {n}")
# PDF internal links
r = PdfReader(glob.glob(f"{d}/*.pdf")[0]); links = 0; broken = 0
names = set(r.named_destinations.keys())
for pg in r.pages:
    for a in pg.get("/Annots") or []:
        a = a.get_object()
        if a.get("/Subtype") != "/Link": continue
        links += 1; dest = a.get("/Dest") or (a.get("/A") or {}).get("/D")
        if dest is None: broken += 1
        elif isinstance(dest, str) and dest not in names: broken += 1
if broken or links < 1000: bad.append(f"links: {links} found, {broken} broken")
print(f"{len(cells)} grid cells, {len(wd)} weekly days, {len(H)} holidays, {links} PDF links, {len(r.pages)} pages")
print("\n".join(bad) if bad else "all checks passed")
