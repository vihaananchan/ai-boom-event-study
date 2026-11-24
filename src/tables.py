"""LaTeX tables and number macros for the paper, built from the CSV files in data/."""
import re

import pandas as pd

from src.config import DATA, EVENTS, ROOT

TABLES = ROOT / "paper" / "tables"
MINUS = r"\textminus{}"
EVENT_IDS = [e["id"] for e in EVENTS]
NAME = {"chatgpt": "Chatgpt", "gpt4": "Gptfour", "nvidia": "Nvidia", "deepseek": "Deepseek", "cowork": "Cowork", "astra": "Astra"}
SHORT = {
    "chatgpt": "ChatGPT", "gpt4": "GPT-4", "nvidia": "Nvidia results",
    "deepseek": "DeepSeek-R1", "cowork": "Claude Cowork", "astra": "GPT-6 Astra",
}
WIN = {"primary": "P", "wide": "W", "short": "S"}


def signed(x, digits=1, scale=100.0):
    v = round(x * scale, digits)
    text = f"{abs(v):.{digits}f}"
    return (MINUS if v < 0 else "+") + text if v != 0 else text


def plain(x, digits=1, scale=100.0):
    return f"{abs(x * scale):.{digits}f}"


def pval(p):
    return r"$<$0.001" if p < 0.001 else f"{p:.3f}"


def stars(p):
    return "**" if p < 0.01 else ("*" if p < 0.05 else "")


def write(name, text):
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / name).write_text(text)


def booktabs(cols, header, rows):
    lines = [rf"\begin{{tabular}}{{{cols}}}", r"\toprule", header + r" \\", r"\midrule"]
    lines += [r + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_all():
    firms = pd.read_csv(DATA / "firms.csv", dtype={"sic": str})
    exp = pd.read_csv(DATA / "exposure.csv")
    cov = pd.read_csv(DATA / "price_coverage.csv")
    log = pd.read_csv(DATA / "universe_log.csv")
    hml = pd.read_csv(DATA / "hml_results.csv")
    chk = pd.read_csv(DATA / "hml_checks.csv")
    reg = pd.read_csv(DATA / "regression_results.csv")
    placebo = pd.read_csv(DATA / "placebo_hml.csv")
    llm_hml = pd.read_csv(DATA / "llm_hml.csv")
    llm_reg = pd.read_csv(DATA / "llm_regression.csv")
    agree = pd.read_csv(DATA / "llm_agreement.csv").iloc[0]
    usage = pd.read_csv(DATA / "llm_usage.csv").iloc[0]
    runs = pd.read_csv(DATA / "llm_runs.csv").pivot(index="yahoo_ticker", columns="run", values="rating")
    filings = pd.read_csv(DATA / "business_filings.csv")
    esample = pd.read_csv(DATA / "event_sample.csv").set_index("event")

    macros = {}

    def put(name, value):
        macros[name] = str(value)

    used = firms[firms["yahoo_ticker"].isin(cov.loc[cov["status"] == "ok", "yahoo_ticker"])]
    put("nMembers", len(log))
    put("nExcluded", int((log["status"] == "excluded").sum()))
    put("nPool", int((log["status"] == "ok").sum()))
    put("nDrawn", len(firms))
    put("nUsed", len(used))
    put("nLost", len(firms) - len(used))
    put("nPlacebo", len(placebo))
    put("nHandNaics", int((pd.read_csv(DATA / "exposure.csv")["method"] == "hand").sum()))
    put("nSuppliers", int(exp["ai_supplier"].sum()))
    put("nLlmRated", int(agree["n_rated"]))
    put("nLlmHigh", int(agree["n_high"]))
    put("nLlmLow", int(agree["n_low"]))
    put("nLlmNoText", int((filings["status"] != "ok").sum() - 0))
    put("rhoLlm", f"{agree['spearman_rho']:.2f}")
    put("llmAgree", f"{(runs.nunique(axis=1) == 1).mean() * 100:.0f}")
    put("llmCost", f"{usage['dollars']:.2f}")
    put("llmCalls", int(usage["calls"]))
    h0 = hml[(hml["event"] == "chatgpt") & (hml["window"] == "primary")].iloc[0]
    put("nHigh", int(h0["n_high"]))
    put("nLow", int(h0["n_low"]))

    # headline numbers
    for _, r in hml.iterrows():
        k = NAME[r["event"]] + WIN[r["window"]]
        put("hmlDiff" + k, signed(r["car_diff"]))
        put("hmlAbs" + k, plain(r["car_diff"]))
        put("hmlHigh" + k, signed(r["car_high"]))
        put("hmlLow" + k, signed(r["car_low"]))
        put("hmlT" + k, f"{r['t_diff']:.2f}".replace("-", MINUS))
        put("hmlP" + k, pval(r["p_diff"]))
        put("hmlWelch" + k, pval(r["welch_p"]))
        put("hmlPosHigh" + k, f"{r['pos_high'] * 100:.0f}")
        put("hmlPosLow" + k, f"{r['pos_low'] * 100:.0f}")
        put("hmlMed" + k, signed(r["median_diff"]))
        put("hmlPl" + k, "$<$0.002" if r["placebo_p"] == 0 else f"{r['placebo_p']:.3f}")
    for _, r in reg.iterrows():
        k = NAME[r["event"]] + WIN[r["window"]] + r["spec"]
        put("reg" + k, signed(r["coef"]))
        put("regAbs" + k, plain(r["coef"]))
        put("regSe" + k, plain(r["se"]))
        put("regP" + k, pval(r["p"]))
        if r["spec"] in ("C", "D"):
            put("sup" + k, signed(r["supplier_coef"]))
            put("supAbs" + k, plain(r["supplier_coef"]))
            put("supP" + k, pval(r["supplier_p"]))
    for _, r in chk.iterrows():
        tag = {"all firms": "All", "without financials": "NoFin", "without Nvidia": "NoNvda", "without AI suppliers": "NoSup"}[r["sample"]]
        k = NAME[r["event"]] + WIN[r["window"]] + tag
        put("chkDiff" + k, signed(r["car_diff"]))
        put("chkP" + k, pval(r["p_diff"]))
        put("chkN" + k, int(r["n_firms"]))
    for _, r in llm_hml.iterrows():
        k = NAME[r["event"]] + WIN[r["window"]]
        put("llmDiff" + k, signed(r["car_diff"]))
        put("llmP" + k, pval(r["p_diff"]))
    for _, r in llm_reg.iterrows():
        k = NAME[r["event"]] + WIN[r["window"]] + r["spec"]
        put("llmReg" + k, signed(r["coef"]))
        put("llmRegP" + k, pval(r["p"]))
    for ev, r in esample.iterrows():
        put("estDays" + NAME[ev], int(r["estimation_days_kept"]))
    secs = pd.read_csv(DATA / "sector_car.csv")
    secs = secs[secs["window"] == "primary"]
    for ev, g in secs.groupby("event"):
        g = g.sort_values("mean_car")
        put("secWorst" + NAME[ev], g.iloc[0]["sector"])
        put("secWorstVal" + NAME[ev], signed(g.iloc[0]["mean_car"]))
        put("secBest" + NAME[ev], g.iloc[-1]["sector"])
        put("secBestVal" + NAME[ev], signed(g.iloc[-1]["mean_car"]))
    cow = pd.read_csv(DATA / "car_firms.csv")
    cow = cow[cow["event"] == "cowork"].dropna(subset=["car_primary"]).sort_values("car_primary").head(5)
    names = firms.set_index("yahoo_ticker")["name"]

    def tidy(n):
        n = re.sub(r"[,.]", "", n.title())
        n = re.sub(r"\s+(Inc|Corp|Co|Corporation|Plc|Holdings)$", "", n).strip()
        return n.replace("Costar", "CoStar").replace("Factset", "FactSet")

    put("coworkWorstFive", ", ".join(tidy(names[t]) for t in cow["yahoo_ticker"]))
    lo, hi = placebo["car_primary"].quantile([0.025, 0.975])
    put("placeboLo", plain(lo))
    put("placeboHi", plain(hi))
    put("placeboSd", plain(placebo["car_primary"].std()))

    # tables
    sec = used.merge(exp[["yahoo_ticker", "aiie", "ai_supplier"]], on="yahoo_ticker")
    g = sec.groupby("sector").agg(n=("yahoo_ticker", "size"), aiie=("aiie", "mean")).sort_values("aiie", ascending=False)
    rows = [f"{s} & {int(r['n'])} & {signed(r['aiie'], 2, 1)} " for s, r in g.iterrows()]
    rows.append(rf"\midrule All firms & {len(sec)} & {signed(sec['aiie'].mean(), 2, 1)} ")
    body = booktabs("lrr", "Sector & Firms & Mean AIIE", rows)
    write("sample.tex", body)

    p = hml[hml["window"] == "primary"].set_index("event").loc[EVENT_IDS]
    rows = []
    for ev, r in p.iterrows():
        rows.append(
            f"{SHORT[ev]} & {signed(r['car_high'])} & {signed(r['car_low'])} & {signed(r['car_diff'])} & "
            f"{r['t_diff']:.2f} & {pval(r['p_diff'])} & {'$<$0.002' if r['placebo_p'] == 0 else f'{r['placebo_p']:.3f}'} & {pval(r['welch_p'])}".replace(" -", f" {MINUS}")
        )
    body = booktabs("lrrrrrrr", r"Event & High & Low & Diff. & $t$ & $p$ & Placebo $p$ & Welch $p$", rows)
    write("main.tex", body)

    rows = []
    for ev in EVENT_IDS:
        cells = []
        for w in ("primary", "wide", "short"):
            r = hml[(hml["event"] == ev) & (hml["window"] == w)].iloc[0]
            cells.append(f"{signed(r['car_diff'])} & {pval(r['p_diff'])} & {'$<$0.002' if r['placebo_p'] == 0 else f'{r['placebo_p']:.3f}'}")
        rows.append(f"{SHORT[ev]} & " + " & ".join(cells))
    head = r"Event & \multicolumn{3}{c}{Day 0 to +3} & \multicolumn{3}{c}{Day $-$1 to +5} & \multicolumn{3}{c}{Day 0 to +1} \\" + "\n" + \
        r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}" + "\n" + r" & Diff. & $p$ & Placebo & Diff. & $p$ & Placebo & Diff. & $p$ & Placebo"
    body = booktabs("lrrrrrrrrr", head, rows)
    write("windows.tex", body)

    rows = []
    for ev in EVENT_IDS:
        cells = []
        for spec in ("A", "B", "C"):
            r = reg[(reg["event"] == ev) & (reg["window"] == "primary") & (reg["spec"] == spec)].iloc[0]
            cells.append(f"{signed(r['coef'])}{stars(r['p'])} ({plain(r['se'])})")
        rows.append(f"{SHORT[ev]} & " + " & ".join(cells))
    body = booktabs("lrrr", r"Event & No controls & Sector dummies & Sectors and supplier flag", rows)
    write("regression.tex", body)

    rows = []
    for ev in EVENT_IDS:
        cells = []
        for label in ("all firms", "without financials", "without Nvidia", "without AI suppliers"):
            r = chk[(chk["event"] == ev) & (chk["window"] == "primary") & (chk["sample"] == label)].iloc[0]
            cells.append(f"{signed(r['car_diff'])} ({pval(r['p_diff'])})")
        rows.append(f"{SHORT[ev]} & " + " & ".join(cells))
    body = booktabs("lrrrr", r"Event & All firms & No financials & No Nvidia & No AI suppliers", rows)
    write("checks.tex", body)

    rows = []
    for ev in EVENT_IDS:
        a = hml[(hml["event"] == ev) & (hml["window"] == "primary")].iloc[0]
        h = llm_hml[(llm_hml["event"] == ev) & (llm_hml["window"] == "primary")].iloc[0]
        ra = llm_reg[(llm_reg["event"] == ev) & (llm_reg["window"] == "primary") & (llm_reg["spec"] == "A")].iloc[0]
        rb = llm_reg[(llm_reg["event"] == ev) & (llm_reg["window"] == "primary") & (llm_reg["spec"] == "B")].iloc[0]
        rows.append(
            f"{SHORT[ev]} & {signed(a['car_diff'])} ({pval(a['p_diff'])}) & {signed(h['car_diff'])} ({pval(h['p_diff'])}) & "
            f"{signed(ra['coef'])} ({pval(ra['p'])}) & {signed(rb['coef'])} ({pval(rb['p'])})"
        )
    head = r"Event & AIIE high minus low & Rating high minus low & Rating slope & Rating slope, sector dummies"
    body = booktabs("lrrrr", head, rows)
    write("llm.tex", body)

    out = ["% Written by src/tables.py. Do not edit by hand."]
    out += [rf"\newcommand{{\{k}}}{{{v}}}" for k, v in macros.items()]
    (ROOT / "paper" / "numbers.tex").write_text("\n".join(out) + "\n")
    return macros


if __name__ == "__main__":
    build_all()
