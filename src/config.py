"""Settings shared by every script. These match docs/pre-analysis.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
FIGURES = ROOT / "figures"

SEED = 20221101
UNIVERSE_DATE = "2022-11-01"
SAMPLE_SIZE = 200

MARKET_TICKER = "^GSPC"
PRICE_START = "2022-03-01"
PRICE_END = "2026-11-07"

# Estimation window in trading days relative to day 0, and event windows.
EST_START, EST_END = -130, -11
WINDOWS = {"primary": (0, 3), "wide": (-1, 5), "short": (0, 1)}
MASK_WINDOW = (-1, 5)
MIN_EST_OBS = 100

N_PLACEBO = 500

EVENTS = [
    {"id": "chatgpt", "label": "ChatGPT release", "day0": "2022-11-30"},
    {"id": "gpt4", "label": "GPT-4 release", "day0": "2023-03-14"},
    {"id": "nvidia", "label": "Nvidia results", "day0": "2023-05-25"},
    {"id": "deepseek", "label": "DeepSeek-R1 sell-off", "day0": "2025-01-27"},
    {"id": "cowork", "label": "Claude Cowork plugins", "day0": "2026-02-03"},
    {"id": "astra", "label": "GPT-6 Astra release", "day0": "2026-09-03"},
]

LLM_MODEL = "claude-sonnet-5-5"
LLM_RUNS = 3
PLACEBO_MARGIN = 10

FIGURE_COLOURS = {
    "blue": "#2B6CB0", "gold": "#B8801A", "teal": "#13A08C",
    "rust": "#C05621", "violet": "#6B5FB5", "olive": "#6F8A1F",
    "mid": "#E9E7E2", "ink": "#0F1B2D", "ink2": "#4A5568", "ink3": "#7B8494",
}

FIGURE_COLOURS_DARK = {
    "blue": "#4F8FD6", "gold": "#C9932F", "teal": "#26B39B",
    "rust": "#DD7040", "violet": "#8F84DC", "olive": "#8AA63A",
    "mid": "#2A3448", "ink": "#E8ECF2", "ink2": "#A3AEC0", "ink3": "#75819A",
}
