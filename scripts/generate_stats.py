#!/usr/bin/env python3
"""Generates assets/activity.svg, assets/trophies.svg and assets/top-repos.svg
from GitHub's GraphQL API (no third-party servers).

Usage:
  GITHUB_TOKEN=... python3 scripts/generate_stats.py Powerfulcourt274
  python3 scripts/generate_stats.py Powerfulcourt274 --mock         # fake data, for design preview
  python3 scripts/generate_stats.py Powerfulcourt274 --placeholder  # "sync pending" cards
"""
import sys, os, json, urllib.request, random, datetime
from xml.sax.saxutils import escape as esc

CYAN, VIOLET, PINK, LIME = "#78DCCB", "#A78BFA", "#F2A7C6", "#F4C98B"
TEXT, MUTED, STROKE = "#F2F2FA", "#A5A9C4", "#343451"
MONO = "'JetBrains Mono','Fira Code','SF Mono',Consolas,'DejaVu Sans Mono',monospace"
DISPLAY = "'Orbitron','Rajdhani','Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  pullRequests{totalCount}
  issues{totalCount}
  repositories(ownerAffiliations:[OWNER],isFork:false,first:100){
    totalCount nodes{stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}
  }
  contributionsCollection{
    totalCommitContributions
    contributionCalendar{ totalContributions weeks{contributionDays{date contributionCount}} }
    commitContributionsByRepository(maxRepositories:6){
      repository{name url primaryLanguage{name color}}
      contributions{totalCount}
    }
  }
}}"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats"})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    if "errors" in d:
        raise SystemExit(d["errors"])
    u = d["data"]["user"]
    cc = u["contributionsCollection"]
    days = [x for w in cc["contributionCalendar"]["weeks"] for x in w["contributionDays"]]
    best = cur = 0
    for x in days:
        cur = cur + 1 if x["contributionCount"] else 0
        best = max(best, cur)
    langs = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            nm = e["node"]["name"]
            cur = langs.setdefault(nm, [0, e["node"]["color"] or CYAN])
            cur[0] += e["size"]
    return dict(
        langs=sorted(([k, v[0], v[1]] for k, v in langs.items()), key=lambda x: -x[1]),
        days=[(x["date"], x["contributionCount"]) for x in days],
        total=cc["contributionCalendar"]["totalContributions"],
        commits=cc["totalCommitContributions"],
        prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
        repos=u["repositories"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        followers=u["followers"]["totalCount"], streak=best,
        top=[dict(name=r["repository"]["name"], url=r["repository"]["url"],
                  lang=(r["repository"]["primaryLanguage"] or {}).get("name", "—"),
                  color=(r["repository"]["primaryLanguage"] or {}).get("color") or CYAN,
                  n=r["contributions"]["totalCount"])
             for r in cc["commitContributionsByRepository"]])


def mock():
    random.seed(4)
    base = datetime.date.today() - datetime.timedelta(days=364)
    days = [((base + datetime.timedelta(days=i)).isoformat(), random.choice([0, 0, 1, 2, 3, 5, 8, 12])) for i in range(365)]
    return dict(langs=[['Python',52000,'#3572A5'],['Jupyter Notebook',30000,'#DA5B0B'],['JavaScript',16000,'#f1e05a'],['TypeScript',9000,'#3178c6'],['HTML',6000,'#e34c26'],['CSS',4000,'#563d7c']], days=days, total=sum(c for _, c in days), commits=412, prs=17, issues=6, repos=24, stars=9, followers=14, streak=19,
                top=[dict(name=n, url="", lang=l, color=c, n=k) for n, l, c, k in [
                    ("KrishiMitra_AI", "Python", "#3572A5", 164), ("AI-Traffic-Management", "Python", "#3572A5", 97),
                    ("AI_Flood_Prediction", "Jupyter Notebook", "#DA5B0B", 61), ("Powerfulcourt274", "Markdown", "#083fa1", 33),
                    ("portfolio", "TypeScript", "#3178c6", 21)]])


# --------------------------------------------------------------- shared bits
def head(w, h, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" font-family="{MONO}">'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#11162B"/><stop offset="1" stop-color="#1B1A35"/></linearGradient>'
            f'<linearGradient id="hl" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="0.55" stop-color="{VIOLET}"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></linearGradient>'
            f'<pattern id="gr" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#343451" stroke-width="0.6" opacity="0.35"/></pattern>'
            f'<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'{defs}</defs>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#bg)" stroke="{STROKE}" stroke-width="1.5"/>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#gr)"/>')


def title(w, text, right):
    return (f'<text x="30" y="44" font-family="{DISPLAY}" font-size="17" font-weight="800" letter-spacing="4" fill="{CYAN}">{esc(text)}</text>'
            f'<text x="{w-30}" y="43" text-anchor="end" font-size="12" letter-spacing="2" fill="{MUTED}">{esc(right)}</text>'
            f'<rect x="30" y="56" width="{w-60}" height="1.6" fill="url(#hl)" opacity="0.8"/>'
            f'<rect y="55.2" width="60" height="3.2" rx="1.6" fill="#fff" filter="url(#gl)"><animate attributeName="x" values="30;{w-90}" dur="3.6s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" dur="3.6s" repeatCount="indefinite"/></rect>')


# ------------------------------------------------------------------ activity
def activity(d):
    W, H = 900, 330
    days = d["days"][-30:]
    vals = [c for _, c in days]
    mx = max(max(vals), 1)
    x0, x1, y0, y1 = 70, W - 40, 96, H - 52
    pts = [(x0 + i * (x1 - x0) / (len(vals) - 1), y1 - (v / mx) * (y1 - y0)) for i, v in enumerate(vals)]
    path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        mxp = (ax + bx) / 2
        path += f" C{mxp:.1f},{ay:.1f} {mxp:.1f},{by:.1f} {bx:.1f},{by:.1f}"
    area = path + f" L{pts[-1][0]:.1f},{y1} L{pts[0][0]:.1f},{y1} Z"
    o = [head(W, H, f'<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIOLET}" stop-opacity="0.55"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></linearGradient>'
                    f'<linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="0.6" stop-color="{VIOLET}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>'),
         title(W, "CONTRIBUTION SIGNAL", f"LAST 30 DAYS  ·  {sum(vals)} CONTRIBUTIONS")]
    for i in range(5):
        y = y1 - i * (y1 - y0) / 4
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{STROKE}" stroke-dasharray="3 6"/>'
                 f'<text x="{x0-12}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="{MUTED}">{round(mx*i/4)}</text>')
    o.append(f'<path d="{area}" fill="url(#ar)"><animate attributeName="opacity" values="0;1" dur="1.6s" begin="0.8s" fill="freeze"/></path>')
    o.append(f'<path d="{path}" pathLength="1" fill="none" stroke="url(#ln)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" filter="url(#gl)" stroke-dasharray="1" stroke-dashoffset="1">'
             f'<animate attributeName="stroke-dashoffset" values="1;0" dur="2.2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.3 0 0.2 1"/></path>')
    for i, ((px, py), v) in enumerate(zip(pts, vals)):
        if v:
            o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="#fff" opacity="0"><animate attributeName="opacity" values="0;1" dur="0.3s" begin="{0.8+i*0.05:.2f}s" fill="freeze"/>'
                     f'<animate attributeName="r" values="3;5;3" dur="{2.5+(i%4)*0.5}s" begin="{2+i*0.05:.2f}s" repeatCount="indefinite"/></circle>')
    for i in range(0, len(days), 5):
        dt = days[i][0][5:]
        o.append(f'<text x="{pts[i][0]:.1f}" y="{H-24}" text-anchor="middle" font-size="11" fill="{MUTED}">{dt}</text>')
    o.append(f'<circle r="5" fill="{PINK}" filter="url(#gl)"><animateMotion path="{path}" dur="6s" repeatCount="indefinite" begin="2.2s"/></circle>')
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------------ trophies
RANKS = ["C", "B", "A", "S"]
RCOL = {"-": "#3A4570", "C": "#4DA3FF", "B": LIME, "A": VIOLET, "S": PINK}


def rank(v, th):
    r = "-"
    for t, name in zip(th, RANKS):
        if v >= t: r = name
    return r


def trophies(d):
    items = [("CONTRIBUTIONS", d["total"], [50, 200, 500, 1000], "1Y"), ("COMMITS", d["commits"], [25, 100, 300, 800], "1Y"),
             ("PULL REQUESTS", d["prs"], [1, 10, 50, 100], "ALL"), ("ISSUES", d["issues"], [1, 10, 30, 100], "ALL"),
             ("REPOSITORIES", d["repos"], [1, 5, 15, 30], "OWN"), ("STARS", d["stars"], [1, 10, 50, 100], "ALL"),
             ("FOLLOWERS", d["followers"], [1, 10, 30, 100], "ALL"), ("LONGEST STREAK", d["streak"], [3, 7, 14, 30], "DAYS")]
    W, H = 900, 330
    o = [head(W, H), title(W, "ACHIEVEMENTS", "RANKS  C · B · A · S")]
    tw, th_, gap = 198, 112, 16
    for i, (lab, v, th, unit) in enumerate(items):
        r = rank(v, th)
        c = RCOL[r]
        x = 30 + (i % 4) * (tw + gap)
        y = 82 + (i // 4) * (th_ + gap)
        beg = 0.15 * i
        hexp = "M0,-26 L22.5,-13 L22.5,13 L0,26 L-22.5,13 L-22.5,-13 Z"
        o.append(
            f'<g transform="translate({x} {y})" opacity="0"><animate attributeName="opacity" values="0;1" dur="0.6s" begin="{beg:.2f}s" fill="freeze"/>'
            f'<rect width="{tw}" height="{th_}" rx="14" fill="#20243B" stroke="{c}" stroke-opacity="0.5" stroke-width="1.3"><animate attributeName="stroke-opacity" values="0.25;0.9;0.25" dur="{3+i*0.3:.1f}s" repeatCount="indefinite"/></rect>'
            f'<g transform="translate(46 50)"><path d="{hexp}" fill="{c}" fill-opacity="0.14" stroke="{c}" stroke-width="2" filter="url(#gl)"><animateTransform attributeName="transform" type="scale" values="1;1.07;1" dur="{3+i*0.2:.1f}s" repeatCount="indefinite"/></path>'
            f'<text y="9" text-anchor="middle" font-family="{DISPLAY}" font-size="24" font-weight="900" fill="#fff">{r}</text></g>'
            f'<text x="86" y="44" font-size="26" font-weight="800" fill="#fff">{v}</text>'
            f'<text x="88" y="62" font-size="10" letter-spacing="1.5" fill="{MUTED}">{unit}</text>'
            f'<text x="18" y="{th_-16}" font-size="11.5" font-weight="700" letter-spacing="2" fill="{c}">{lab}</text></g>')
    o.append("</svg>")
    return "".join(o)


# ----------------------------------------------------------------- top repos
def top_repos(d):
    top = d["top"][:5]
    rh = 54
    W, H = 900, 84 + rh * max(len(top), 1) + 20
    o = [head(W, H), title(W, "TOP REPOSITORIES", "BY COMMITS  ·  LAST 12 MONTHS")]
    mx = max([t["n"] for t in top] or [1])
    for i, t in enumerate(top):
        y = 84 + i * rh
        bw = (W - 60 - 250) * t["n"] / mx
        beg = 0.2 * i
        o.append(
            f'<g transform="translate(30 {y})" opacity="0"><animate attributeName="opacity" values="0;1" dur="0.5s" begin="{beg:.1f}s" fill="freeze"/>'
            f'<text x="0" y="20" font-size="11" fill="{MUTED}">{i+1:02d}</text>'
            f'<text x="34" y="20" font-size="15" font-weight="700" fill="#fff">{esc(t["name"][:26])}</text>'
            f'<circle cx="36" cy="36" r="4.5" fill="{t["color"]}"/><text x="48" y="40" font-size="11" fill="{MUTED}">{esc(t["lang"])}</text>'
            f'<rect x="250" y="14" width="{W-60-250}" height="12" rx="6" fill="#252943"/>'
            f'<rect x="250" y="14" width="0" height="12" rx="6" fill="url(#bar{i})" filter="url(#gl)"><animate attributeName="width" values="0;{bw:.1f}" dur="1.4s" begin="{beg+0.3:.1f}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/></rect>'
            f'<text x="{W-60}" y="42" text-anchor="end" font-size="12" font-weight="700" fill="{CYAN}">{t["n"]} commits</text></g>')
    defs = "".join(f'<linearGradient id="bar{i}" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>' for i in range(len(top)))
    o[0] = o[0].replace("</defs>", defs + "</defs>", 1)
    o.append("</svg>")
    return "".join(o)



# ---------------------------------------------------------------- stats card
def stats_card(d):
    W, H = 440, 330
    rows = [("Contributions (1y)", d["total"], CYAN), ("Commits (1y)", d["commits"], CYAN), ("Pull requests", d["prs"], VIOLET),
            ("Issues", d["issues"], VIOLET), ("Stars earned", d["stars"], PINK), ("Repositories", d["repos"], PINK),
            ("Followers", d["followers"], LIME)]
    o = [head(W, H), title(W, "GITHUB STATS", "LIVE")]
    for i, (lab, v, c) in enumerate(rows):
        y = 92 + i * 33
        o.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" dur="0.5s" begin="{i*0.12:.2f}s" fill="freeze"/>'
                 f'<circle cx="38" cy="{y-4}" r="4" fill="{c}" filter="url(#gl)"><animate attributeName="opacity" values="1;0.3;1" dur="{2+i*0.3:.1f}s" repeatCount="indefinite"/></circle>'
                 f'<text x="54" y="{y}" font-size="13.5" fill="#E2E4F4">{esc(lab)}</text>'
                 f'<line x1="{54+len(lab)*8.4+8:.0f}" x2="{W-110}" y1="{y-4}" y2="{y-4}" stroke="{STROKE}" stroke-dasharray="2 5"/>'
                 f'<text x="{W-30}" y="{y}" text-anchor="end" font-size="16" font-weight="800" fill="{c}">{v}</text></g>')
    o.append("</svg>")
    return "".join(o)


def languages_card(d):
    W, H = 440, 330
    langs = d["langs"][:6]
    tot = sum(x[1] for x in d["langs"]) or 1
    o = [head(W, H), title(W, "TOP LANGUAGES", "BY CODE SIZE")]
    bx, bw = 30, W - 60
    o.append(f'<rect x="{bx}" y="82" width="{bw}" height="14" rx="7" fill="#252943"/>')
    x = bx
    for i, (n, sz, c) in enumerate(langs):
        w = bw * sz / tot
        o.append(f'<rect x="{x:.1f}" y="82" width="0" height="14" fill="{c}"><animate attributeName="width" values="0;{max(w-1,1):.1f}" dur="0.9s" begin="{i*0.2:.1f}s" fill="freeze"/></rect>')
        x += w
    for i, (n, sz, c) in enumerate(langs):
        y = 130 + i * 30
        pct = 100 * sz / tot
        o.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1" dur="0.5s" begin="{0.3+i*0.12:.2f}s" fill="freeze"/>'
                 f'<circle cx="38" cy="{y-4}" r="5" fill="{c}" filter="url(#gl)"/>'
                 f'<text x="54" y="{y}" font-size="13.5" fill="#E2E4F4">{esc(n)}</text>'
                 f'<rect x="200" y="{y-12}" width="140" height="8" rx="4" fill="#252943"/>'
                 f'<rect x="200" y="{y-12}" width="0" height="8" rx="4" fill="{c}"><animate attributeName="width" values="0;{140*pct/100:.1f}" dur="1s" begin="{0.5+i*0.12:.2f}s" fill="freeze"/></rect>'
                 f'<text x="{W-30}" y="{y}" text-anchor="end" font-size="13" font-weight="800" fill="#fff">{pct:.1f}%</text></g>')
    o.append("</svg>")
    return "".join(o)


def placeholder(name, sub, h):
    W = 900
    return "".join([head(W, h), title(W, name, "SYNC PENDING"),
                    f'<text x="{W/2}" y="{h/2+30}" text-anchor="middle" font-size="14" fill="{MUTED}" letter-spacing="1.5">{esc(sub)}</text>'
                    f'<circle cx="{W/2}" cy="{h/2-6}" r="9" fill="none" stroke="{CYAN}" stroke-width="3" stroke-dasharray="14 10"><animateTransform attributeName="transform" type="rotate" from="0 {W/2} {h/2-6}" to="360 {W/2} {h/2-6}" dur="2s" repeatCount="indefinite"/></circle></svg>'])


def main():
    login = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    w = lambda n, s: open(os.path.join(OUT, n), "w", encoding="utf-8").write(s)
    if "--placeholder" in sys.argv:
        sub = "Run the 'Update Profile Stats' workflow once from the Actions tab"
        w("activity.svg", placeholder("CONTRIBUTION SIGNAL", sub, 330))
        w("trophies.svg", placeholder("ACHIEVEMENTS", sub, 330))
        w("top-repos.svg", placeholder("TOP REPOSITORIES", sub, 230))
        w("stats.svg", placeholder("GITHUB STATS", sub, 330).replace("width=\"900\"", "width=\"440\"").replace("viewBox=\"0 0 900", "viewBox=\"0 0 440"))
        w("languages.svg", placeholder("TOP LANGUAGES", sub, 330).replace("width=\"900\"", "width=\"440\"").replace("viewBox=\"0 0 900", "viewBox=\"0 0 440"))
        return
    d = mock() if "--mock" in sys.argv else fetch(login)
    w("activity.svg", activity(d)); w("trophies.svg", trophies(d)); w("top-repos.svg", top_repos(d))
    w("stats.svg", stats_card(d)); w("languages.svg", languages_card(d))
    print("generated for", login)


if __name__ == "__main__":
    main()
