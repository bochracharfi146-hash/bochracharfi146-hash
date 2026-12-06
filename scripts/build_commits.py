"""Draws assets/commits.svg: the 'A year of building' card with your real GitHub activity.

Run by .github/workflows/update-commit-log.yml every day. Uses only the Python standard library.
Locally:  GITHUB_TOKEN=xxx GH_USER=bochracharfi146-hash python3 scripts/build_commits.py
Without a token it draws the card in a "syncing" state.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "bochracharfi146-hash")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = Path(__file__).resolve().parent.parent / "assets" / "commits.svg"

BG0, BG1, CARD, CARD2, BORDER = "#12070d", "#22091a", "#1b0a14", "#241020", "#3d1a2e"
ACCENT, ACCENT2, TEXT, MUTED, DIM = "#e0457b", "#ff7aa8", "#f6e7ee", "#b08a9c", "#6f4d5f"
LEVELS = ["#2a1220", "#5c1a3a", "#8f2453", "#c8346c", "#ff5c93"]
LEVEL_OF = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
SERIF = "Georgia, 'Times New Roman', Times, serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]["user"]


def streaks(days):
    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, cur)
    # current streak: allow today to be empty (day not over yet)
    current = 0
    seq = days[:-1] if days and days[-1]["contributionCount"] == 0 else days
    for d in reversed(seq):
        if d["contributionCount"] > 0:
            current += 1
        else:
            break
    return longest, current


def build(user):
    W, H = 860, 470
    o = []
    o.append(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub commit log">
<title>A year of building — GitHub activity of {escape(USER)}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
  <radialGradient id="halo" cx="0.85" cy="0.5" r="0.75"><stop offset="0" stop-color="{ACCENT}" stop-opacity=".3"/><stop offset=".5" stop-color="{ACCENT}" stop-opacity=".06"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>
  <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CARD2}"/><stop offset="1" stop-color="{CARD}"/></linearGradient>
  <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#ffffff" stroke-opacity=".035"/></pattern>
</defs>
<style>
  .serif {{ font-family: {SERIF}; }} .mono {{ font-family: {MONO}; }}
  @keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .3; }} }}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="url(#bg)" stroke="{BORDER}"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="url(#grid)"/>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="url(#halo)"/>
<text class="mono" x="36" y="46" font-size="11" letter-spacing="2.2" fill="{ACCENT2}">04 · COMMIT LOG</text>
<line x1="36" y1="56" x2="62" y2="56" stroke="{ACCENT}" stroke-width="2"/>
<text class="serif" x="36" y="98" font-size="36" fill="{TEXT}">A year of building<tspan fill="{ACCENT}">.</tspan></text>
<text class="serif" x="36" y="124" font-size="15" font-style="italic" fill="{MUTED}">One square at a time.</text>
<text class="mono" x="{W-36}" y="46" font-size="10" letter-spacing="1.6" fill="{MUTED}" text-anchor="end"><tspan fill="#5be39a" style="animation: pulse 2s infinite">●</tspan> LIVE · UPDATED {dt.date.today().strftime('%d %b %Y').upper()}</text>
<rect x="36" y="146" width="788" height="170" rx="14" fill="url(#card)" stroke="{BORDER}"/>""")

    if user:
        cal = user["contributionsCollection"]["contributionCalendar"]
        weeks = cal["weeks"][-53:]
        days = [d for w in weeks for d in w["contributionDays"]]
        total = cal["totalContributions"]
        commits = user["contributionsCollection"]["totalCommitContributions"]
        repos = user["repositories"]["totalCount"]
        active = sum(1 for d in days if d["contributionCount"] > 0)
        longest, current = streaks(days)
    else:
        today = dt.date.today()
        start = today - dt.timedelta(days=today.weekday() + 1 + 52 * 7)
        weeks = [{"contributionDays": [{"date": (start + dt.timedelta(days=w * 7 + d)).isoformat(), "contributionCount": 0,
                                        "contributionLevel": "NONE"} for d in range(7)
                                       if start + dt.timedelta(days=w * 7 + d) <= today]} for w in range(53)]
        total = commits = repos = active = longest = current = None

    cell, gap = 10.5, 3.1
    gx, gy = 84, 186
    last_month = None
    for wi, w in enumerate(weeks):
        x = gx + wi * (cell + gap)
        for d in w["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            wd = (date.weekday() + 1) % 7  # Sunday = 0, like GitHub
            y = gy + wd * (cell + gap)
            lvl = LEVEL_OF.get(d["contributionLevel"], 0)
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{LEVELS[lvl]}"><title>{d["contributionCount"]} on {d["date"]}</title></rect>')
            if date.day <= 7 and wd == 0 and date.month != last_month and wi < 52:
                last_month = date.month
                o.append(f'<text class="mono" x="{x:.1f}" y="{gy-10}" font-size="9.5" fill="{MUTED}">{date.strftime("%b")}</text>')
    for wd, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        o.append(f'<text class="mono" x="{gx-10}" y="{gy + wd*(cell+gap) + 9}" font-size="9.5" fill="{MUTED}" text-anchor="end">{lab}</text>')
    # legend
    lx = 824 - 24 - 5 * 15 - 60
    o.append(f'<text class="mono" x="{lx-8}" y="{gy + 7*(cell+gap) + 18}" font-size="9.5" fill="{MUTED}" text-anchor="end">Less</text>')
    for i, c in enumerate(LEVELS):
        o.append(f'<rect x="{lx + i*15}" y="{gy + 7*(cell+gap) + 8}" width="11" height="11" rx="2.5" fill="{c}"/>')
    o.append(f'<text class="mono" x="{lx + 5*15 + 4}" y="{gy + 7*(cell+gap) + 18}" font-size="9.5" fill="{MUTED}">More</text>')
    if user is None:
        o.append(f'<text class="mono" x="80" y="{gy + 7*(cell+gap) + 18}" font-size="9.5" fill="{ACCENT2}">SYNCING — RUN THE "UPDATE COMMIT LOG" WORKFLOW ONCE</text>')

    def fmt(v):
        return "—" if v is None else f"{v:,}"

    tiles = [(fmt(total), "contributions", "last 12 months"), (fmt(commits), "commits", "last 12 months"),
             (fmt(active), "active days", "last 12 months"), (fmt(longest), "longest streak", "days in a row"),
             (fmt(current), "current streak", "days in a row"), (fmt(repos), "public repos", "and counting")]
    tw = (788 - 5 * 12) / 6
    for i, (v, a, b) in enumerate(tiles):
        x = 36 + i * (tw + 12)
        o.append(f'<rect x="{x:.1f}" y="332" width="{tw:.1f}" height="104" rx="12" fill="url(#card)" stroke="{BORDER}"/>')
        o.append(f'<text class="mono" x="{x+16:.1f}" y="356" font-size="9" letter-spacing="1.2" fill="{ACCENT2}">{escape(a.upper())}</text>')
        o.append(f'<text class="serif" x="{x+16:.1f}" y="398" font-size="32" fill="{TEXT}">{v}</text>')
        o.append(f'<text class="mono" x="{x+16:.1f}" y="420" font-size="9" fill="{MUTED}">{escape(b)}</text>')
    o.append("</svg>\n")
    return "\n".join(o)


def main():
    user = None
    if TOKEN:
        try:
            user = fetch()
        except Exception as ex:  # keep the old card rather than break the profile
            print("GitHub API error:", ex, file=sys.stderr)
            if OUT.exists():
                return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(user), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
