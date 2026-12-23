"""Usage: python3 tools/caregiver_planner.py
Builds planner/caregiver2027/planner.html: a dated, hyperlinked 2027 yearly planner for caregivers."""
import calendar, datetime as dt, json, os
from dateutil.easter import easter
Y = 2027
D = dt.date
MN = list(calendar.month_name)[1:]; MA = [m[:3] for m in MN]
def nth(month, weekday, n):  # n-th weekday (Mon=0) of month; n=-1 for last
    days = [d for d in (D(Y, month, i) for i in range(1, calendar.monthrange(Y, month)[1] + 1)) if d.weekday() == weekday]
    return days[n if n < 0 else n - 1]
HOL = {D(Y, 1, 1): "New Year's Day", nth(1, 0, 3): "Martin Luther King Jr. Day", D(Y, 2, 14): "Valentine's Day",
       nth(2, 0, 3): "Presidents' Day", nth(3, 6, 2): "Daylight saving time begins", easter(Y): "Easter",
       nth(5, 6, 2): "Mother's Day", nth(5, 0, -1): "Memorial Day", nth(6, 6, 3): "Father's Day", D(Y, 6, 19): "Juneteenth",
       D(Y, 7, 4): "Independence Day", nth(9, 0, 1): "Labor Day", nth(10, 0, 2): "Columbus Day / Indigenous Peoples' Day",
       D(Y, 10, 31): "Halloween", nth(11, 6, 1): "Daylight saving time ends", D(Y, 11, 11): "Veterans Day",
       nth(11, 3, 4): "Thanksgiving", D(Y, 12, 24): "Christmas Eve", D(Y, 12, 25): "Christmas Day", D(Y, 12, 31): "New Year's Eve"}
SHORT = {"Martin Luther King Jr. Day": "MLK Jr. Day", "Columbus Day / Indigenous Peoples' Day": "Indigenous Peoples' Day",
         "Daylight saving time begins": "Clocks forward", "Daylight saving time ends": "Clocks back"}
sh = lambda h: SHORT.get(h, h)
PROMPT = ["Start small. One kind thing for yourself counts.", "Asking for help is part of caring well.", "Rest is not something you have to earn.",
          "Some days are about getting through. That is enough.", "Notice one good moment each day, even a small one.",
          "Say yes to help. Say no to one thing that can wait.", "Your feelings make sense, all of them.", "Call the friend who always checks on you.",
          "Routines carry you through the hard days.", "You're allowed to laugh, even now.",
          "November is National Family Caregivers Month. What you do matters.", "Look back at everything you carried this year. Be proud."]
# weeks: Monday-start, every week that touches 2027
mon = D(Y, 1, 1) - dt.timedelta(D(Y, 1, 1).weekday()); WEEKS = []
while mon <= D(Y, 12, 31):
    WEEKS.append(mon); mon += dt.timedelta(7)
wmonth = lambda m0: m0.month if m0.year == Y else 1
def fmt_range(a):
    b = a + dt.timedelta(6)
    if a.year != b.year: return f"{MA[a.month-1]} {a.day}, {a.year} – {MA[b.month-1]} {b.day}, {b.year}"
    return f"{MA[a.month-1]} {a.day} – {b.day}, {Y}" if a.month == b.month else f"{MA[a.month-1]} {a.day} – {MA[b.month-1]} {b.day}, {Y}"

pages = []
def page(html, cls="", pid=""): pages.append((cls, pid, html))
def tabs(active=None):
    t = '<nav class="tabs"><a href="#year" class="yr">2027</a>' + "".join(
        f'<a href="#m{i+1}"{" class=on" if active == i + 1 else ""}>{MA[i]}</a>' for i in range(12)) + '<a href="#notes" class="yr">Notes</a></nav>'
    return t
def lines(n, cls="ln"): return "".join(f'<div class="{cls}"></div>' for _ in range(n))
def box(title, body, flex=1, extra=""): return f'<div class="bx" style="flex:{flex}"{extra}><h4>{title}</h4>{body}</div>'
def chk(n): return "".join('<div class="ck"><i></i><span></span></div>' for _ in range(n))
cal = calendar.Calendar(firstweekday=6)  # Sunday-first month grids

# ---- front matter ----
page("""<div class="kicker">2027 · For the person who helps</div>
<h1>The Caregiver's<br>Yearly Planner</h1>
<p>A calm place to plan a busy year of caring for someone, and to make room for yourself too.</p>
<div class="rule"></div>
<div class="field"><label>This planner belongs to</label><span></span></div>
<div class="field"><label>I'm caring for</label><span></span></div>
<div class="contents"><div>Year at a glance</div><div>Dates to remember</div><div>My year, our year</div><div>Care team</div><div>Yearly care checklist</div><div>Care costs tracker</div><div>Help and rest plan</div><div>12 monthly calendars</div><div>12 monthly plans</div><div>53 weekly pages</div><div>Year in review</div><div>Notes</div></div>
<div class="brand">Kind Keeping With Love</div>""", "cover")

page("""<div class="ph"><h2>How to use this planner</h2><span class="tag">Start here</span></div>
<div class="intro">
<p>Caring for someone fills every corner of the week: appointments, refills, rides, bills, phone calls and a hundred small things nobody else sees. This planner gives all of it a home, a year at a time, a month at a time and a week at a time.</p>
<ol><li><b>Start with the year.</b> Fill in the dates to remember, your care team and the yearly care checklist. It takes about 30 minutes and saves hours later.</li>
<li><b>Each month,</b> fill in the calendar and the monthly plan: what to schedule, what's due and who you can ask for help.</li>
<li><b>Each week,</b> write the appointments and refills, pick your top three priorities and check in with yourself.</li>
<li><b>At the end of the year,</b> look back with the year in review. You did more than you think.</li></ol>
<h3 class="hh">Printing or digital, you choose</h3>
<p>Print the whole planner, or just the pages you need, on US Letter paper. Or use it on a tablet in an app like GoodNotes or Notability: the planner is <b>hyperlinked</b>. Tap a month tab on the right side of any page to jump there, tap a week on a monthly calendar to open that week, and tap “2027” to return to the year.</p>
<h3 class="hh">Be gentle with yourself</h3>
<p>Blank pages are fine. Skipped weeks are fine. This planner is here to carry some of the load, not to add to it.</p>
<p class="note">This planner is for organizing and planning. It is not medical, legal or financial advice.</p></div>""")

def mini(m):
    rows = cal.monthdatescalendar(Y, m)
    h = f'<a class="mini" href="#m{m}"><b>{MN[m-1]}</b><div class="mg">' + "".join(f"<span class=dh>{d}</span>" for d in "SMTWTFS")
    for wk in rows:
        for d in wk:
            h += f'<span class="{"h" if d in HOL and d.month == m else ""}{" o" if d.month != m else ""}">{d.day if d.month == m else ""}</span>'
    return h + "</div></a>"
page('<div class="ph"><h2>2027 at a glance</h2><span class="tag">Year</span></div><div class="yag">' + "".join(mini(m) for m in range(1, 13)) +
     '</div><p class="sub" style="margin-top:12px">Highlighted dates are holidays and clock changes. Tap a month to open it.</p>' + tabs(), "tabbed", "year")

hl = sorted(HOL.items())
page('<div class="ph"><h2>Dates to remember</h2><span class="tag">Year</span></div>'
     '<div class="dates">' + "".join(
        f'<div class="dm"><b>{MN[m-1]}</b>' + "".join(f'<div class="hd">{d.day} · {sh(h)}</div>' for d, h in hl if d.month == m) +
        lines(4 - sum(1 for d, _ in hl if d.month == m) + 2, "ln s") + "</div>" for m in range(1, 13)) +
     '</div><p class="sub" style="margin-top:8px">Add birthdays, anniversaries, regular appointments and renewal dates.</p>' + tabs(), "tabbed")

page('<div class="ph"><h2>My year, our year</h2><span class="tag">Intentions</span></div><div class="col">' +
     box("For the person I care for, I hope this year brings…", lines(5)) + box("For me, I hope this year brings…", lines(5)) +
     box("For our family", lines(4)) + box("Things I will let go of this year", lines(4)) +
     box("One word for my year", '<div class="ln"></div>', .5) + "</div>" + tabs(), "tabbed")

page('<div class="ph"><h2>Care team</h2><span class="tag">Quick contacts</span></div>'
     '<table class="tb"><tr><th style="width:24%">Name</th><th style="width:22%">Role</th><th style="width:24%">Phone</th><th>Notes</th></tr>' +
     "".join(f"<tr><td>{r}</td><td></td><td></td><td></td></tr>" for r in ["", "", "", "", "", "", "", "", "", "", "", "", "", ""]) +
     "</table>" + '<div class="row2">' + box("Pharmacy", lines(3)) + box("Insurance member ID and phone", lines(2)) + "</div>" + tabs(), "tabbed tbpage teampg")

tasks = ["Annual checkup", "Dental", "Eye exam", "Vaccines / flu shot", "Specialist visits", "Lab work", "Medication review", "Insurance renewal",
         "Open enrollment (fall)", "Benefits paperwork", "Taxes and receipts", "Update emergency info", "Home safety check", "", "", ""]
page('<div class="ph"><h2>Yearly care checklist</h2><span class="tag">Plan ahead</span></div><p class="sub">Write the date or a check in the month each task is due or done.</p>'
     '<table class="tb grid12"><tr><th style="width:22%">Task</th>' + "".join(f"<th>{m[0]}</th>" for m in MA) + "</tr>" +
     "".join(f"<tr><td>{t}</td>" + "<td></td>" * 12 + "</tr>" for t in tasks) + "</table>" + tabs(), "tabbed tbpage")

cats = ["Doctor and hospital", "Prescriptions", "Supplies and equipment", "Travel and parking", "Paid help", "Other", "Monthly total"]
page('<div class="ph"><h2>Care costs tracker</h2><span class="tag">Year</span></div><p class="sub">Keep receipts with this page. Out-of-pocket medical costs can matter at tax time, so ask a tax professional what applies to you.</p>'
     '<table class="tb costs"><tr><th style="width:12%">Month</th>' + "".join(f"<th>{c}</th>" for c in cats) + "</tr>" +
     "".join(f"<tr><td>{m}</td>" + "<td></td>" * len(cats) + "</tr>" for m in MN) + "<tr><td><b>Year</b></td>" + "<td></td>" * len(cats) + "</tr></table>" + tabs(), "tabbed tbpage")

page('<div class="ph"><h2>Help and rest plan</h2><span class="tag">Because you matter too</span></div>'
     '<table class="tb"><tr><th style="width:28%">Who can step in</th><th style="width:22%">Phone</th><th>What they can help with</th></tr>' + "<tr><td></td><td></td><td></td></tr>" * 7 + "</table>"
     '<div class="q4">' + "".join(box(f"Breaks I'll plan · {q}", '<div class="mini-l">' + lines(4) + "</div>") for q in ["Jan – Mar", "Apr – Jun", "Jul – Sep", "Oct – Dec"]) + "</div>"
     '<div class="row2">' + box("Signs I need a break", lines(4)) + box("Things that refill me", lines(4)) + "</div>" + tabs(), "tabbed helppg")

# ---- months ----
for m in range(1, 13):
    rows = cal.monthdatescalendar(Y, m); wk_of = {w: i + 1 for i, w in enumerate(WEEKS)}
    grid = '<div class="cg"><span class="wn"></span>' + "".join(f"<span class=dh>{d}</span>" for d in ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])
    for wk in rows:
        mo = wk[1]  # Monday of this row
        grid += f'<a class="wn" href="#w{wk_of[mo]}" title="Week {wk_of[mo]}">W{wk_of[mo]}</a>' if mo in wk_of else '<span class="wn"></span>'
        for c, d in enumerate(wk):
            inm = d.month == m
            grid += (f'<div class="dc{" o" if not inm else ""}" data-date="{d.isoformat()}" data-col="{c}"><b>{d.day}</b>' +
                     (f'<em>{sh(HOL[d])}</em>' if inm and d in HOL else "") + "</div>")
    grid += "</div>"
    page(f'<div class="ph"><h2>{MN[m-1]} {Y}</h2><span class="tag">{PROMPT[m-1]}</span></div>{grid.replace("cg", "cg r" + str(len(rows)), 1)}'
         '<div class="row2 low">' + box("Focus this month", lines(3)) + box("Don't forget", lines(3)) + "</div>" + tabs(m), "tabbed", f"m{m}")
    page(f'<div class="ph"><h2>{MN[m-1]} plan</h2><span class="tag">Month {m} of 12</span></div><div class="pg">' +
         box("Appointments to make or keep", '<div class="appt">' + "".join('<div><span></span><span></span></div>' for _ in range(7)) + "</div>", 1.25) +
         box("Bills and paperwork due", chk(7), 1.25) + box("Refills and renewals", chk(5)) + box("Help I can ask for", '<div class="appt who">' + "".join('<div><span></span><span></span></div>' for _ in range(5)) + "</div>") +
         box("Just for me", chk(4)) + box("Notes", lines(4)) + "</div>" +
         '<div class="row2 low">' + box("What went well", lines(2)) + box("What I need next month", lines(2)) + "</div>" + tabs(m), "tabbed", f"p{m}")
    for i, w in enumerate(WEEKS):
        if wmonth(w) != m: continue
        days = "".join(
            f'<div class="day{" we" if k >= 5 else ""}" data-date="{(w + dt.timedelta(k)).isoformat()}" data-wd="{k}"><div class="dl"><b>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][k]}</b><span>{(w + dt.timedelta(k)).day}</span></div>'
            f'<div class="dw">' + (f'<em>{sh(HOL[w + dt.timedelta(k)])}</em>' if (w + dt.timedelta(k)) in HOL else "") + lines(3 if k < 5 else 2, "ln s") + "</div></div>" for k in range(7))
        side = (box("Top 3 this week", '<div class="t3"><div>1</div><div>2</div><div>3</div></div>') +
                box("Appointments", '<div class="appt sm">' + "".join('<div><span></span><span></span></div>' for _ in range(4)) + "</div>") +
                box("Meds and refills", chk(3)) +
                box("Caring for me", '<table class="sc"><tr><td></td>' + "".join(f"<th>{d}</th>" for d in "MTWTFSS") + "</tr>" +
                    "".join(f"<tr><td>{r}</td>" + "<td><i></i></td>" * 7 + "</tr>" for r in ["Rest", "Water", "Move", "Fresh air", "Talk to a friend"]) + "</table>") +
                box("Someone who helped", lines(1)) + box("A good moment", lines(1)) + box("Notes", lines(6)))
        page(f'<div class="ph"><h2>Week {i + 1}</h2><span class="tag"><a href="#m{m}">{fmt_range(w)}</a></span></div><div class="wk"><div class="days">{days}</div><div class="side">{side}</div></div>' + tabs(m), "tabbed", f"w{i + 1}")

page('<div class="ph"><h2>Year in review</h2><span class="tag">December</span></div><div class="col">' +
     box("The hardest part of this year", lines(4)) + box("What helped the most", lines(4)) + box("People I want to thank", lines(3)) +
     box("Something I'm proud of", lines(3)) + box("What I want next year to feel like", lines(3)) + "</div>" + tabs(), "tabbed")
for k in range(2):
    page(f'<div class="ph"><h2>Notes</h2><span class="tag">{k + 1} of 2</span></div><div class="lines notes">' + "<div></div>" * 26 + "</div>" + tabs(), "tabbed", "notes" if k == 0 else "")

css = open(os.path.join(os.path.dirname(__file__), "caregiver_planner.css")).read()
foot = lambda n: f'<div class="foot"><span>The Caregiver\'s Yearly Planner 2027 · Kind Keeping With Love</span><span>{n}</span></div>'
html = ("<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><title>The Caregiver's Yearly Planner 2027</title>"
        "<link rel='stylesheet' href='../../caregiver/style.css'><style>" + css + "</style></head><body>" +
        "".join(f'<section class="page {c}"{f" id={chr(34)}{pid}{chr(34)}" if pid else ""}>{h}{foot(i + 1) if i else ""}</section>' for i, (c, pid, h) in enumerate(pages)) + "</body></html>")
os.makedirs("planner/caregiver2027", exist_ok=True)
open("planner/caregiver2027/planner.html", "w").write(html)
json.dump({d.isoformat(): h for d, h in HOL.items()}, open("planner/caregiver2027/holidays.json", "w"), indent=0)
print(len(pages), "pages,", len(WEEKS), "weeks")
