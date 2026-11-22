"""Rate each firm's business description from 1 to 5 with a language model, three runs per firm.

Run with  python -m scripts.llm_rating
Reads the text in data/raw/business. Writes data/llm_runs.csv (every run),
data/llm_rating.csv (median per firm) and data/llm_usage.csv (tokens and cost).
The model sees the text with the company name removed and nothing else.
"""
import re
from concurrent.futures import ThreadPoolExecutor

import anthropic
import pandas as pd

from src.config import DATA, LLM_MODEL, LLM_RUNS, RAW
from src.sec import load_env

PRICE_IN, PRICE_OUT = 2.0, 10.0  # dollars per million tokens for this model, from the Anthropic pricing page

SYSTEM = (
    "You read the business description of a company and rate how much its main activities consist of "
    "reading, writing, coding, analysing or advising on information, as opposed to physical work, "
    "equipment or land.\n\n"
    "1 = almost all physical work or assets, such as mining, farming, power plants, shipping, factories or restaurants\n"
    "2 = mainly physical, with some information work, such as consumer goods makers, most retailers or airlines\n"
    "3 = a real mix of physical and information work, such as hospitals, equipment makers with large software or service arms\n"
    "4 = mostly information work, with some physical assets or products, such as banks, insurers, payments or media\n"
    "5 = almost entirely information work, such as software, consulting, data, research, brokerage or advice\n\n"
    "Do not name the company. Give your answer by calling the tool."
)


def mask_name(text, name, ticker):
    stem = re.sub(r"[,.]", "", name)
    stem = re.sub(r"\b(inc|corp|corporation|co|company|plc|ltd|limited|holdings|group|llc|lp|nv|de|the|new)\b", "", stem, flags=re.IGNORECASE)
    words = [w for w in stem.split() if len(w) > 2]
    for phrase in [" ".join(words)] + ([words[0]] if words and len(words[0]) >= 4 else []):
        if phrase:
            text = re.sub(re.escape(phrase), "the Company", text, flags=re.IGNORECASE)
    if len(ticker) >= 3:
        text = re.sub(rf"\b{re.escape(ticker)}\b", "the Company", text)
    text = re.sub(r"the Company (?:Inc|Corp|Co|Corporation|Company|plc|Ltd)\b\.?", "the Company", text)
    return re.sub(r"\b[Tt]he the Company", "the Company", text)


TOOL = {
    "name": "submit_rating",
    "description": "Submit the rating for the company described.",
    "input_schema": {
        "type": "object",
        "properties": {"rating": {"type": "integer", "enum": [1, 2, 3, 4, 5]}},
        "required": ["rating"],
    },
}


def rate(client, text):
    """One rating through a forced tool call. Returns the rating and the tokens used over all attempts."""
    n_in = n_out = 0
    for _ in range(3):
        r = client.messages.create(
            model=LLM_MODEL, max_tokens=500, system=SYSTEM, tools=[TOOL],
            messages=[{"role": "user", "content": "Business description\n\n" + text}],
        )
        n_in += r.usage.input_tokens
        n_out += r.usage.output_tokens
        for block in r.content:
            if block.type == "tool_use" and block.input.get("rating") in (1, 2, 3, 4, 5):
                return int(block.input["rating"]), n_in, n_out
    return None, n_in, n_out


def main():
    client = anthropic.Anthropic(api_key=load_env()["ANTHROPIC_API_KEY"], max_retries=5)
    firms = pd.read_csv(DATA / "firms.csv").set_index("yahoo_ticker")
    files = sorted((RAW / "business").glob("*.txt"))
    jobs = []
    for f in files:
        t = f.stem
        text = mask_name(f.read_text(), firms.loc[t, "name"], t)
        jobs += [(t, run, text) for run in range(1, LLM_RUNS + 1)]

    def work(job):
        t, run, text = job
        value, n_in, n_out = rate(client, text)
        return {"yahoo_ticker": t, "run": run, "rating": value, "input_tokens": n_in, "output_tokens": n_out}

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(work, jobs))
    runs = pd.DataFrame(rows).sort_values(["yahoo_ticker", "run"])
    runs[["yahoo_ticker", "run", "rating"]].to_csv(DATA / "llm_runs.csv", index=False)

    wide = runs.pivot(index="yahoo_ticker", columns="run", values="rating")
    rating = pd.DataFrame({
        "llm_median": wide.median(axis=1),
        "llm_min": wide.min(axis=1),
        "llm_max": wide.max(axis=1),
        "runs_agree": (wide.nunique(axis=1) == 1),
    }).reset_index()
    rating.to_csv(DATA / "llm_rating.csv", index=False)
    cost = runs["input_tokens"].sum() * PRICE_IN / 1e6 + runs["output_tokens"].sum() * PRICE_OUT / 1e6
    usage = pd.DataFrame([{
        "model": LLM_MODEL, "calls": len(runs), "input_tokens": int(runs["input_tokens"].sum()),
        "output_tokens": int(runs["output_tokens"].sum()), "dollars": round(cost, 2),
    }])
    usage.to_csv(DATA / "llm_usage.csv", index=False)
    print(usage.to_string(index=False))
    print("failed runs:", int(runs["rating"].isna().sum()))
    print(rating["llm_median"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
