"""Small SEC client. Keeps under 10 requests a second and caches responses."""
import hashlib
import json
import time

import requests

from src.config import RAW, ROOT

_last = [0.0]
GAP = 0.15


def load_env():
    env = {}
    for path in (ROOT / ".env",):
        if path.exists():
            for line in path.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    return env


def get(url, as_json=True):
    cache = RAW / "sec" / (hashlib.sha1(url.encode()).hexdigest() + (".json" if as_json else ".html"))
    if cache.exists():
        text = cache.read_text()
        return json.loads(text) if as_json else text
    wait = GAP - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    headers = {"User-Agent": load_env()["SEC_USER_AGENT"], "Accept-Encoding": "gzip, deflate"}
    for attempt in range(4):
        _last[0] = time.time()
        r = requests.get(url, headers=headers, timeout=60)
        if r.status_code == 200:
            break
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(r.text)
    return r.json() if as_json else r.text
