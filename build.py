#!/usr/bin/env python3
"""Rebuild README.md, index.html, llms.txt and conferences-2027.ics from conferences.csv.

Usage: python3 build.py "25 December 2026"   (the date shown as "Updated")
"""
import csv, html, re, sys
from datetime import date, timedelta

UPDATED = sys.argv[1] if len(sys.argv) > 1 else date.today().strftime("%d %B %Y").lstrip("0")
rows = list(csv.DictReader(open("conferences.csv", encoding="utf-8")))
MON = "January February March April May June July August September October November December".split()
D = date.fromisoformat

def when(r):
    if not r["start"]: return r["when"]
    a, b = D(r["start"]), D(r["end"])
    m = lambda d: MON[d.month-1][:3]
    return f"{m(a)} {a.day}-{b.day}" if a.month == b.month else f"{m(a)} {a.day} - {m(b)} {b.day}"

def month(r):
    if r["start"]: return MON[D(r["start"]).month-1]
    for i, m in enumerate(MON):
        if r["when"].startswith(m[:3]): return MON[i]
    return "Date to be announced"

def place(r):
    if r["city"] == "TBA": return "City to be announced, " + (r["country"] or r["region"])
    return r["city"] if r["city"] == r["country"] else f'{r["city"]}, {r["country"]}'.replace("United States", "USA").replace("United Kingdom", "UK")

groups = [(m, [r for r in rows if month(r) == m]) for m in MON + ["Date to be announced"]]
groups = [g for g in groups if g[1]]
assert sum(len(g[1]) for g in groups) == len(rows)

def cfp_md(r):
    if not r["cfp"]: return "-"
    t = f'[{r["cfp"]}]({r["cfp_url"]})' if r["cfp_url"] else r["cfp"]
    return f"**{t}**" if r["cfp"].startswith("Open now") else t

table = ""
for m, rs in groups:
    table += f"### {m}{'' if m.startswith('Date') else ' 2027'}\n\n| Conference | Dates | Location | CFP |\n|---|---|---|---|\n"
    for r in rs:
        table += f'| [**{r["name"]}**]({r["url"]}) | {when(r)} | {place(r)} | {cfp_md(r)} |\n'
    table += "\n"

E = html.escape
page = ""
for m, rs in groups:
    n = f"{len(rs)} conference" + ("s" if len(rs) > 1 else "")
    page += f'<section class="group"><div class="gh"><h3>{m}</h3><p>{n}</p></div><ul>\n'
    for r in rs:
        c = ""
        if r["cfp"]:
            t = f'<a href="{E(r["cfp_url"])}">{E(r["cfp"])}</a>' if r["cfp_url"] else E(r["cfp"])
            c = f'<p class="cfp{" on" if r["cfp"].startswith("Open now") else ""}">{"" if r["cfp"].startswith("No CFP") else "CFP: "}{t}</p>'
        page += f'<li><span class="d">{when(r)}</span><div><a class="tn" href="{E(r["url"])}">{E(r["name"])}</a><p>{E(place(r))}</p>{c}</div></li>\n'
    page += "</ul></section>\n"

for src, out, body in (("templates/README.md", "README.md", table), ("templates/index.html", "index.html", page)):
    s = open(src, encoding="utf-8").read()
    s = s.replace("{{LIST}}", body.rstrip()).replace("{{UPDATED}}", UPDATED).replace("{{COUNT}}", str(len(rows)))
    open(out, "w", encoding="utf-8").write(s)

esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
def fold(l):
    out = l[:74]; l = l[74:]
    while l: out += "\r\n " + l[:73]; l = l[73:]
    return out
ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//anshug//global-cybersecurity-conferences//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Global Cybersecurity Conferences 2027"]
for r in rows:
    if not r["start"]: continue
    slug = re.sub(r"[^a-z0-9]+", "-", r["name"].lower()).strip("-")
    ics += ["BEGIN:VEVENT", f"UID:{slug}-2027@global-cybersecurity-conferences", f"DTSTAMP:{date.today():%Y%m%d}T000000Z",
            f'DTSTART;VALUE=DATE:{D(r["start"]):%Y%m%d}', f'DTEND;VALUE=DATE:{D(r["end"])+timedelta(1):%Y%m%d}',
            "SUMMARY:" + esc(r["name"]), "LOCATION:" + esc(place(r)), "URL:" + r["url"], "TRANSP:TRANSPARENT", "END:VEVENT"]
ics.append("END:VCALENDAR")
open("conferences-2027.ics", "w", encoding="utf-8", newline="").write("\r\n".join(map(fold, ics)) + "\r\n")
# llms.txt: a plain summary of the site for AI assistants
SITE = "https://anshug.github.io/global-cybersecurity-conferences/"
lines = [f"- [{r['name']}]({r['url']}): {when(r)}, {place(r)}" + (f". CFP: {r['cfp']}" if r["cfp"] and not r["cfp"].startswith("No CFP") else f". {r['cfp']}" if r["cfp"] else "") for _, rs in groups for r in rs]
open("llms.txt", "w", encoding="utf-8").write(f"""# Global Cybersecurity Conferences 2027

> {len(rows)} security conferences around the world in 2027, with dates, locations, call for papers (CFP) deadlines and official links. Curated by Anshu Gupta. Updated {UPDATED}. Licensed under CC BY 4.0, attribution to Anshu Gupta required.

## Files

- [Web page]({SITE})
- [Calendar file (.ics)]({SITE}conferences-2027.ics)
- [Spreadsheet (.csv)]({SITE}conferences.csv)
- [Source on GitHub](https://github.com/anshug/global-cybersecurity-conferences)

## Conferences

""" + "\n".join(lines) + """

## Related

- [Bay Area Cyber Map](https://anshug.github.io/bay-area-cyber-map/)
- [New York City Cyber Map](https://anshug.github.io/nyc-cyber-map/)
- [Washington DC Cyber Map](https://anshug.github.io/washington-dc-cyber-map/)
- [Boston Cyber Map](https://anshug.github.io/boston-cyber-map/)
- [Tejas Cyber Network](https://www.tejascybernetwork.com/)
- [Anshu Gupta](https://www.anshugupta.com/)
""")
print(len(rows), "conferences,", sum(bool(r["start"]) for r in rows), "with dates")
