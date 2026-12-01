"""Builds retro-game style GitHub stat cards for the profile README.

Runs in GitHub Actions with the built-in GITHUB_TOKEN:
    python3 scripts/game_stats.py <out_dir>
Writes <out_dir>/save-file.svg and <out_dir>/skill-tree.svg.
Use --mock to render with sample data (no network).
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone
from html import escape

USER = os.environ.get("GH_USER", "GL1TCHD")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
FONT = "'Courier New', Consolas, monospace"


def gql(query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "gl1tchd-profile"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch():
    d = gql("""query($login:String!){ user(login:$login){
      createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
      repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, first:100){
        totalCount nodes{ stargazerCount forkCount
          languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } }
      contributionsCollection{ contributionYears } } }""", {"login": USER})["user"]
    commits = contribs = 0
    for y in d["contributionsCollection"]["contributionYears"]:
        c = gql("""query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
          contributionsCollection(from:$from,to:$to){ totalCommitContributions restrictedContributionsCount
            contributionCalendar{ totalContributions } } } }""",
                {"login": USER, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}
                )["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        contribs += c["contributionCalendar"]["totalContributions"]
    langs = {}
    for r in d["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or "#a855f7"])[0] += e["size"]
    return dict(
        repos=d["repositories"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in d["repositories"]["nodes"]),
        forks=sum(r["forkCount"] for r in d["repositories"]["nodes"]),
        followers=d["followers"]["totalCount"], prs=d["pullRequests"]["totalCount"],
        issues=d["issues"]["totalCount"], commits=commits, xp=contribs,
        since=int(d["createdAt"][:4]), langs=langs)


MOCK = dict(repos=30, stars=12, forks=4, followers=18, prs=9, issues=5, commits=640, xp=820, since=2019,
            langs={"Vue": [420000, "#41b883"], "JavaScript": [380000, "#f1e05a"], "Python": [300000, "#3572A5"],
                   "Jupyter Notebook": [250000, "#DA5B0B"], "TypeScript": [120000, "#3178c6"],
                   "C": [60000, "#555555"], "HTML": [50000, "#e34c26"], "C++": [30000, "#f34b7d"]})


def frame(w, h, title, right, body):
    corners = "".join(f'<rect x="{x}" y="{y}" width="12" height="12" fill="#00f0ff"/>'
                      for x, y in [(6, 6), (w - 18, 6), (6, h - 18), (w - 18, h - 18)])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d0620"/><stop offset="1" stop-color="#1c0a33"/></linearGradient>
<pattern id="sc" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.2" fill="#000"/></pattern></defs>
<style>text{{font-family:{FONT};font-weight:700}}
.t{{font-size:14px;fill:#ff2bd6;letter-spacing:4px;font-weight:900}} .r{{font-size:13px;fill:#00f0ff;letter-spacing:3px}}
.k{{font-size:13px;fill:#c9b8ff}} .v{{font-size:22px;fill:#fff;font-weight:900}} .s{{font-size:12px;fill:#e9e6ff}}
.fill{{transform-box:fill-box;transform-origin:left;animation:g 1.4s cubic-bezier(.2,.8,.2,1) both}}
@keyframes g{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
.pop{{animation:p .5s ease-out both}} @keyframes p{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1}}}}
.bl{{animation:b 1.1s steps(1) infinite}} @keyframes b{{50%{{opacity:0}}}}</style>
<rect width="{w}" height="{h}" rx="6" fill="url(#bg)"/>
<rect x="6" y="6" width="{w-12}" height="{h-12}" fill="none" stroke="#ff2bd6" stroke-width="2.5"/>
<rect x="13" y="13" width="{w-26}" height="{h-26}" fill="none" stroke="#00f0ff" stroke-opacity=".45"/>
{corners}
<text x="34" y="46" class="t">{title}</text><text x="{w-34}" y="46" text-anchor="end" class="r">{right}</text>
{body}
<rect width="{w}" height="{h}" fill="url(#sc)" opacity=".12"/></svg>"""


def save_file(s):
    w, h = 600, 330
    tiles = [("XP", s["xp"], "#ffd34d"), ("COMMITS", s["commits"], "#00f0ff"), ("REPOS", s["repos"], "#ff2bd6"),
             ("STARS", s["stars"], "#ffd34d"), ("PULL REQ", s["prs"], "#7cff6b"), ("FOLLOWERS", s["followers"], "#a78bfa")]
    body = []
    for i, (k, v, c) in enumerate(tiles):
        x, y = 34 + (i % 3) * 180, 66 + (i // 3) * 74
        body.append(f'<g class="pop" style="animation-delay:{i*.08:.2f}s"><rect x="{x}" y="{y}" width="168" height="62" fill="#140a2a" stroke="{c}" stroke-opacity=".7"/>'
                    f'<text x="{x+12}" y="{y+22}" class="k" style="fill:{c}">{k}</text><text x="{x+12}" y="{y+50}" class="v">{v:,}</text></g>')
    years = datetime.now(timezone.utc).year - s["since"]
    ach = [("FIRST BLOOD", "first commit", s["commits"] >= 1), ("COLLECTOR", "10+ repos", s["repos"] >= 10),
           ("HOARDER", "25+ repos", s["repos"] >= 25), ("POLYGLOT", "6+ languages", len(s["langs"]) >= 6),
           ("GRINDER", "500+ commits", s["commits"] >= 500), ("STARGAZER", "10+ stars", s["stars"] >= 10),
           ("VETERAN", f"{years}y on GitHub", years >= 3), ("LEGEND", "1000+ XP", s["xp"] >= 1000)]
    got = sum(a[2] for a in ach)
    body.append(f'<text x="34" y="236" class="t" fill="#ffd34d" style="fill:#ffd34d">ACHIEVEMENTS {got}/{len(ach)}</text>')
    for i, (n, d, ok) in enumerate(ach):
        x, y = 34 + (i % 4) * 134, 248 + (i // 4) * 34
        col, op = ("#ffd34d", "1") if ok else ("#6b5b9a", ".8")
        icon = "★" if ok else "🔒"
        body.append(f'<g opacity="{op}"><rect x="{x}" y="{y}" width="126" height="28" rx="3" fill="#1d1140" stroke="{col}"/>'
                    f'<text x="{x+10}" y="{y+19}" class="s" fill="{col}" style="fill:{col}">{icon} {n}</text><title>{escape(d)}</title></g>')
    return frame(w, h, "SAVE FILE", f'SLOT 1 · {USER}<tspan class="bl">█</tspan>', "\n".join(body))


def skill_tree(s):
    w, h = 600, 330
    top = sorted(s["langs"].items(), key=lambda kv: -kv[1][0])[:8]
    total = sum(v[0] for _, v in top) or 1
    body, bw = [], 300
    for i, (name, (size, col)) in enumerate(top):
        pct = size / total * 100
        y = 74 + i * 30
        body.append(f'<text x="34" y="{y+13}" class="s">{escape(name[:16])}</text>'
                    f'<rect x="190" y="{y}" width="{bw}" height="16" fill="#140a2a" stroke="#3b2a6b"/>'
                    f'<rect x="192" y="{y+2}" width="{max(3,(bw-4)*size/top[0][1][0]):.0f}" height="12" fill="{col}" class="fill" style="animation-delay:{i*.1:.1f}s"/>'
                    f'<text x="{190+bw+12}" y="{y+13}" class="s">{pct:4.1f}%</text>')
    segs = "".join(f'<rect x="{192+k*15}" y="74" width="2" height="{30*len(top)-14}" fill="#0b0518" opacity=".5"/>' for k in range(1, 20))
    return frame(w, h, "SKILL TREE", "TOP LANGUAGES", "\n".join(body) + segs)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0] if args else "dist"
    os.makedirs(out, exist_ok=True)
    stats = MOCK if "--mock" in sys.argv else fetch()
    open(os.path.join(out, "save-file.svg"), "w", encoding="utf-8").write(save_file(stats))
    open(os.path.join(out, "skill-tree.svg"), "w", encoding="utf-8").write(skill_tree(stats))
    print("wrote cards:", {k: v for k, v in stats.items() if k != "langs"}, "langs:", len(stats["langs"]))
