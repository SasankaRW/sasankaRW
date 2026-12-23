"""Draws assets/contributions.svg from the last year of GitHub contributions.

Run by .github/workflows/contributions.yml. Needs GITHUB_TOKEN and GITHUB_LOGIN.
Pass a JSON file of weeks ([[{"date": ..., "count": ...}, ...], ...]) to skip the API.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

FONT = "'Inter','Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
LEVELS = ["#2b2b2b", "#2747ff", "#19b56b", "#ffd21f", "#ff5b3a"]
DIGITS = {
    "0": "01110 10001 10001 10001 10001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "10010 10010 10010 11111 00010 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 11110 10001 10001 10001 01110", "7": "11111 00001 00010 00100 00100 00100 00100",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    ",": "00 00 00 00 00 01 10",
}


def fetch():
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"login": os.environ["GITHUB_LOGIN"]}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[{"date": d["date"], "count": d["contributionCount"]} for d in w["contributionDays"]] for w in weeks]


def level(n):
    return 0 if n == 0 else 1 if n < 4 else 2 if n < 10 else 3 if n < 20 else 4


def text(x, y, s, size, fill="#fff", weight=600, anchor="start"):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def draw(weeks):
    days = [d for w in weeks for d in w]
    total, best = sum(d["count"] for d in days), max(days, key=lambda d: d["count"])
    streak = longest = 0
    for d in days:
        streak = streak + 1 if d["count"] else 0
        longest = max(longest, streak)
    left, top, step = 56, 232, 1088 / len(weeks)
    size, secs, out = step * 0.86, 18, []
    x = left
    for ch in f"{total:,}":
        rows = DIGITS[ch].split()
        out += [f'<rect x="{x + c * 12}" y="{56 + r * 12}" width="10.4" height="10.4" rx="1.5" fill="#ffd21f"/>'
                for r, row in enumerate(rows) for c, v in enumerate(row) if v == "1"]
        x += (len(rows[0]) + 1) * 12
    out.append(text(x + 14, 104, "contributions", 28, weight=800) + text(x + 14, 136, "in the last year", 21, "#bdbdbd", 500))
    when = dt.date.fromisoformat(best["date"])
    for x, big, small in ((880, f"{longest} days", "Longest streak"), (1144, f"{best['count']}", f"Best day, {when.day} {when:%b}")):
        out.append(text(x, 104, big, 28, weight=800, anchor="end") + text(x, 136, small, 21, "#bdbdbd", 500, "end"))
    last, last_x = None, -99
    for i, week in enumerate(weeks):
        x = left + i * step
        first = dt.date.fromisoformat(week[0]["date"])
        if first.month != last and i < len(weeks) - 2:
            if x - last_x > 50 and i:
                out.append(text(x, top + 7 * step + 26, f"{first:%b}", 18, "#bdbdbd", 500))
                last_x = x
            last = first.month
        cells = "".join(
            f'<rect x="{x:.1f}" y="{top + ((dt.date.fromisoformat(d["date"]).weekday() + 1) % 7) * step:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2.5" fill="{LEVELS[level(d["count"])]}"/>'
            for d in week)
        # Each column dips when the character walks over it
        out.append(f'<g class="k" style="animation-delay:{(i + 0.5) / len(weeks) * secs * 0.94 - secs * 0.02:.2f}s">{cells}</g>')
    out.append(f'<g class="walk"><g class="step"><rect x="{left - 6}" y="{top - 34}" width="32" height="32" rx="5" fill="#ffd21f"/>'
               f'<g class="eye"><rect x="{left + 4}" y="{top - 24}" width="5" height="9" fill="#111"/><rect x="{left + 15}" y="{top - 24}" width="5" height="9" fill="#111"/></g></g></g>')
    css = (f"text{{font-family:{FONT}}}@keyframes k{{0%,5%,100%{{transform:none}}2%{{transform:translateY(6px)}}}}.k{{animation:k {secs}s linear infinite}}"
           f"@keyframes walk{{0%{{transform:none}}94%,97%{{transform:translateX(1064px);opacity:1}}98%{{transform:translateX(1064px);opacity:0}}99%{{transform:none;opacity:0}}}}.walk{{animation:walk {secs}s linear infinite}}"
           "@keyframes step{50%{transform:translateY(-4px)}}.step{animation:step .45s ease-in-out infinite}"
           "@keyframes eye{0%,94%,100%{opacity:1}96%{opacity:0}}.eye{animation:eye 3.5s step-end infinite}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    height = round(top + 7 * step + 52)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}"><style>{css}</style>'
            f'<rect width="1200" height="{height}" rx="20" fill="#161616"/>{"".join(out)}</svg>')


if __name__ == "__main__":
    weeks = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "contributions.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(weeks))
