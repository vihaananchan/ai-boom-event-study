"""Write site/index.html, the one page summary, from the CSV files in data/.

Run with  python -m scripts.make_site
The page is plain HTML and CSS with a few lines of script for the theme switch. No build step is needed to host it.
"""
import shutil

import pandas as pd
from PIL import Image

from src.config import DATA, EVENTS, ROOT
from src.tables import SHORT

SITE = ROOT / "site"
MINUS = "&minus;"

CSS = """
:root{--page:#F6F5F1;--surface:#FFFFFF;--surface2:#F0EFEA;--ink:#0F1B2D;--ink2:#4A5568;--ink3:#7B8494;--line:#E4E2DC;--line-strong:#CFCCC4;--primary:#1E4E79;--primary-hover:#173E61;--on-primary:#FFFFFF;--accent:#B8801A;--focus:#2B6CB0;--pos:#2B6CB0;--neg:#C05621;--shadow:0 1px 2px rgba(15,27,45,0.06)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--page:#0B1220;--surface:#111A2B;--surface2:#18233A;--ink:#E8ECF2;--ink2:#A3AEC0;--ink3:#75819A;--line:#22304A;--line-strong:#34425E;--primary:#6FA0D8;--primary-hover:#8DB5E3;--on-primary:#0B1220;--accent:#C9932F;--focus:#6FA0D8;--pos:#4F8FD6;--neg:#DD7040;--shadow:none}}
:root[data-theme="dark"]{--page:#0B1220;--surface:#111A2B;--surface2:#18233A;--ink:#E8ECF2;--ink2:#A3AEC0;--ink3:#75819A;--line:#22304A;--line-strong:#34425E;--primary:#6FA0D8;--primary-hover:#8DB5E3;--on-primary:#0B1220;--accent:#C9932F;--focus:#6FA0D8;--pos:#4F8FD6;--neg:#DD7040;--shadow:none}
@font-face{font-family:Inter;font-weight:400;font-display:swap;src:url(fonts/Inter-Regular.woff2) format("woff2")}
@font-face{font-family:Inter;font-weight:500;font-display:swap;src:url(fonts/Inter-Medium.woff2) format("woff2")}
@font-face{font-family:Inter;font-weight:600;font-display:swap;src:url(fonts/Inter-SemiBold.woff2) format("woff2")}
*{box-sizing:border-box}
html{color-scheme:light dark}
body{margin:0;background:var(--page);color:var(--ink);font:400 16px/1.6 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
a{color:var(--primary)}
a:hover{color:var(--primary-hover)}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:4px}
.skip{position:absolute;left:-999px;top:8px;background:var(--surface);padding:8px 12px;border:1px solid var(--line-strong);border-radius:4px}
.skip:focus{left:8px;z-index:10}
.wrap{max-width:880px;margin:0 auto;padding:0 24px}
header.top{display:flex;justify-content:space-between;align-items:center;padding:16px 0;border-bottom:1px solid var(--line);font-size:14px;color:var(--ink2)}
button.theme{font:500 14px Inter,system-ui,sans-serif;color:var(--ink);background:var(--surface);border:1px solid var(--line-strong);border-radius:4px;padding:6px 12px;cursor:pointer}
button.theme:hover{background:var(--surface2)}
.hero{padding:48px 0 24px}
.rule{width:48px;height:2px;background:var(--accent);margin-bottom:16px}
h1{font:600 32px/1.2 Inter,system-ui,sans-serif;margin:0 0 12px;letter-spacing:-0.01em}
.lede{font-size:20px;line-height:1.5;color:var(--ink2);margin:0 0 24px;max-width:46em}
.buttons{display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-block;font:500 14px Inter,system-ui,sans-serif;padding:10px 16px;border-radius:4px;text-decoration:none;border:1px solid var(--primary)}
.btn.primary{background:var(--primary);color:var(--on-primary)}
.btn.primary:hover{background:var(--primary-hover);border-color:var(--primary-hover);color:var(--on-primary)}
.btn.secondary{background:transparent;color:var(--primary)}
.btn.secondary:hover{background:var(--surface2)}
h2{font:600 24px/1.3 Inter,system-ui,sans-serif;margin:48px 0 12px}
h3{font:600 16px/1.4 Inter,system-ui,sans-serif;margin:0 0 4px}
p{margin:0 0 16px;max-width:46em}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin:24px 0}
.card{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:16px;box-shadow:var(--shadow)}
.card .lab{font:500 12px/1.4 Inter,system-ui,sans-serif;color:var(--ink3);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:8px}
.card .num{font:600 32px/1.1 Inter,system-ui,sans-serif;margin-bottom:8px}
.card .num.neg{color:var(--neg)}
.card p{font-size:14px;color:var(--ink2);margin:0}
.tablewrap{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:6px;box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;font-size:14px;min-width:620px}
caption{text-align:left;padding:12px 16px;color:var(--ink2);font-size:14px}
th,td{padding:8px 16px;text-align:right;border-top:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
thead th{font-weight:600;color:var(--ink2);background:var(--surface2);border-top:1px solid var(--line)}
tbody tr:nth-child(even){background:var(--surface2)}
tr.key td:first-child{box-shadow:inset 3px 0 0 var(--accent)}
td.pos{color:var(--pos);font-weight:600}
td.neg{color:var(--neg);font-weight:600}
td small{color:var(--ink3)}
figure{margin:24px 0;background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:16px;box-shadow:var(--shadow)}
figure img{display:block;width:100%;height:auto;border-radius:4px}
figcaption{font-size:14px;color:var(--ink2);margin-top:12px}
.fig-dark{display:none}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .fig-light{display:none}:root:not([data-theme="light"]) .fig-dark{display:block}}
:root[data-theme="dark"] .fig-light{display:none}
:root[data-theme="dark"] .fig-dark{display:block}
ul{max-width:46em;padding-left:20px;margin:0 0 16px}
li{margin-bottom:8px}
.note{font-size:14px;color:var(--ink2)}
code{font:400 14px ui-monospace,"JetBrains Mono",SFMono-Regular,Menlo,monospace;background:var(--surface2);padding:1px 4px;border-radius:4px}
footer{margin-top:64px;padding:24px 0 48px;border-top:1px solid var(--line);font-size:14px;color:var(--ink2)}
@media (max-width:560px){h1{font-size:24px}.lede{font-size:16px}}
"""

SCRIPT = """
(function(){var r=document.documentElement,b=document.getElementById('theme');
try{var s=localStorage.getItem('theme');if(s){r.setAttribute('data-theme',s)}}catch(e){}
function now(){var t=r.getAttribute('data-theme');if(t)return t;return window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}
function label(){b.textContent=now()==='dark'?'Switch to light':'Switch to dark'}
b.addEventListener('click',function(){var n=now()==='dark'?'light':'dark';r.setAttribute('data-theme',n);try{localStorage.setItem('theme',n)}catch(e){}label()});
label()})();
"""


def tag(value):
    return f'<td class="{"pos" if value >= 0 else "neg"}">'


def html_signed(x, digits=1):
    v = round(x * 100, digits)
    if v == 0:
        return f"{0:.{digits}f}"
    return (MINUS if v < 0 else "+") + f"{abs(v):.{digits}f}"


def html_p(p):
    return "&lt;&thinsp;0.001" if p < 0.001 else f"{p:.3f}"


def figure(name, alt, caption):
    light = f"img/{name}.png"
    dark = f"img/{name}_dark.png"
    w, h = Image.open(ROOT / "figures" / f"{name}.png").size
    return f"""<figure>
<img class="fig-light" src="{light}" width="{w}" height="{h}" loading="lazy" alt="{alt}">
<img class="fig-dark" src="{dark}" width="{w}" height="{h}" loading="lazy" alt="{alt}">
<figcaption>{caption}</figcaption>
</figure>"""


def main():
    hml = pd.read_csv(DATA / "hml_results.csv")
    prim = hml[hml["window"] == "primary"].set_index("event").loc[[e["id"] for e in EVENTS]]
    cow = prim.loc["cowork"]
    nvd = prim.loc["nvidia"]
    sample = pd.read_csv(DATA / "event_sample.csv")
    n_used = int(sample["firms_in_sample"].iloc[0])
    n_placebo = len(pd.read_csv(DATA / "placebo_hml.csv"))
    llm = pd.read_csv(DATA / "llm_hml.csv")
    llm_cow = llm[(llm["event"] == "cowork") & (llm["window"] == "primary")].iloc[0]
    day0 = {e["id"]: pd.Timestamp(e["day0"]).strftime("%-d %b %Y") for e in EVENTS}

    rows = []
    for ev, r in prim.iterrows():
        key = ' class="key"' if ev == "cowork" else ""
        placebo = "&lt;0.002" if r["placebo_p"] == 0 else f"{r['placebo_p']:.3f}"
        rows.append(
            f'<tr{key}><td>{SHORT[ev]}</td><td>{day0[ev]}</td><td>{html_signed(r["car_high"])}</td>'
            f'<td>{html_signed(r["car_low"])}</td>{tag(r["car_diff"])}{html_signed(r["car_diff"])}</td>'
            f'<td>{html_p(r["p_diff"])}</td><td>{placebo}</td></tr>'
        )

    figs = "\n".join([
        figure("hml_primary",
               f"Bar chart of the gap in cumulative abnormal return between high and low AI exposure firms for six events. "
               f"Only the Claude Cowork bar, at {html_signed(cow['car_diff']).replace(MINUS, 'minus ')} per cent, falls outside the grey band that holds 95 per cent of random dates.",
               "Gap in cumulative abnormal return from day 0 to +3, high exposure minus low exposure. Whiskers show 95% intervals. The grey band holds 95% of the gaps found on random dates."),
        figure("placebo",
               "Histogram of the high minus low gap on 500 random dates, centred close to zero. Six event gaps are marked. The Claude Cowork gap lies far to the left of every random date.",
               f"The same gap on {n_placebo} random dates when no AI event happened, with the six real events marked."),
        figure("paths",
               "Six small line charts of the average cumulative abnormal return of high and low exposure firms from day minus 1 to day plus 5. In the Claude Cowork chart the low exposure line rises to about 8 per cent while the high exposure line stays near zero.",
               "Average cumulative abnormal return of the high and low exposure groups from day -1 to +5."),
        figure("sector_car",
               "Six small bar charts of mean cumulative abnormal return by sector. In the Claude Cowork chart materials, energy and consumer staples gain most and communication services is the only sector that falls.",
               "Mean CAR from day 0 to +3 by sector, with 95% intervals across firms. Sectors run from highest to lowest mean AI exposure."),
    ])

    html = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>How did the stock market price the AI boom?</title>
<meta name="description" content="An event study of six AI moments between 2022 and 2026. Did firms with high AI exposure earn different returns from firms with low exposure?">
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#main">Skip to the summary</a>
<div class="wrap">
<header class="top"><span>Independent finance research</span><button class="theme" id="theme" type="button">Switch to dark</button></header>
<main id="main">
<section class="hero">
<div class="rule"></div>
<h1>How did the stock market price the AI boom?</h1>
<p class="lede">An event study of six AI moments between 2022 and 2026. When big AI news arrived, did firms with high AI exposure earn different returns from firms with low exposure?</p>
<div class="buttons"><a class="btn primary" href="paper.pdf">Read the paper (PDF)</a><a class="btn secondary" href="https://github.com/vihaananchan/ai-boom-event-study">Code and data</a></div>
</section>

<section aria-labelledby="short">
<h2 id="short">The short answer</h2>
<p>Only once. After the Claude Cowork plugins on 3 February 2026, firms with high AI exposure did clearly worse than firms with low exposure. For the other five events, the gap is small enough that random dates could produce it.</p>
<div class="cards">
<div class="card"><div class="lab">Claude Cowork, 3 Feb 2026</div><div class="num neg">{html_signed(cow["car_diff"])} points</div><p>High minus low CAR from day 0 to +3 around the Claude Cowork plugins. Portfolio test p {html_p(cow["p_diff"])}. None of {n_placebo} random dates came close.</p></div>
<div class="card"><div class="lab">Nvidia results, 25 May 2023</div><div class="num">{html_signed(nvd["car_diff"])} points</div><p>The Nvidia results event, the nearest of the other five. Portfolio test p {html_p(nvd["p_diff"])}, placebo p {nvd["placebo_p"]:.3f}. It does not hold up across windows and samples.</p></div>
<div class="card"><div class="lab">Sample</div><div class="num">{n_used} firms</div><p>A random sample of S&amp;P 500 members from November 2022, across six events and two exposure measures.</p></div>
</div>
</section>

<section aria-labelledby="results">
<h2 id="results">Results by event</h2>
<div class="tablewrap">
<table>
<caption>Mean CAR from day 0 to +3 in percentage points. Gap is high minus low. p is the portfolio test. Placebo p comes from {n_placebo} random dates.</caption>
<thead><tr><th scope="col">Event</th><th scope="col">Day 0</th><th scope="col">High</th><th scope="col">Low</th><th scope="col">Gap</th><th scope="col">p</th><th scope="col">Placebo p</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
</div>
<p class="note" style="margin-top:12px">Blue gaps are positive and rust gaps are negative. Every gap also shows its sign. The second exposure measure, a 1 to 5 rating of each firm's business description by a language model, gives a Cowork gap of {html_signed(llm_cow["car_diff"])} points (p {html_p(llm_cow["p_diff"])}).</p>
</section>

<section aria-labelledby="figures">
<h2 id="figures">The figures</h2>
{figs}
</section>

<section aria-labelledby="how">
<h2 id="how">How it was done</h2>
<ul>
<li>The events, firms, measures, windows and tests were written down in <code>docs/pre-analysis.md</code> before any return was looked at.</li>
<li>For every firm and event, a market model on the 120 trading days before the event gives the normal return. The abnormal return is the actual return minus that.</li>
<li>AI exposure comes from the language modelling industry score of Felten, Raj and Seamans, mapped to each firm through its SEC industry code. High is the top third and low is the bottom third.</li>
<li>The standard error comes from the day to day spread of the high minus low gap in the estimation window, so firms that move together are not counted twice. A placebo test on {n_placebo} random dates checks it.</li>
</ul>
</section>

<section aria-labelledby="not">
<h2 id="not">What this does not show</h2>
<ul>
<li>Exposure is not benefit. A high score can mean a firm gains from AI or a firm that AI can replace.</li>
<li>Other news landed on the same days, and two of the six dates were picked because the market had already moved.</li>
<li>The firms are survivors from the 2022 index, and the random draw left out several famous AI names.</li>
<li>The paper compares the work with Eisfeldt, Schubert, Zhang and Taska (<em>Journal of Finance</em>, 2026) and lists these limits in full.</li>
</ul>
</section>
</main>
<footer>
<p>Prices come from Yahoo Finance and are not included here. Index members come from fja05680/sp500 (MIT licence). Industry exposure scores come from Felten, Raj and Seamans (2021, 2023). Business descriptions come from SEC filings. This page uses the Inter font under the SIL Open Font Licence. This is a draft written in November 2026.</p>
</footer>
</div>
<script>{SCRIPT}</script>
</body>
</html>
"""
    (SITE / "img").mkdir(parents=True, exist_ok=True)
    for name in ("hml_primary", "placebo", "paths", "sector_car"):
        for suffix in ("", "_dark"):
            shutil.copy(ROOT / "figures" / f"{name}{suffix}.png", SITE / "img" / f"{name}{suffix}.png")
    shutil.copy(ROOT / "paper" / "paper.pdf", SITE / "paper.pdf")
    (SITE / "index.html").write_text(html)
    print("wrote site/index.html", len(html), "bytes")


if __name__ == "__main__":
    main()
