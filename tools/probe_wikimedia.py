"""Public metadata only. Usage: python tools/probe_wikimedia.py"""
import json
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
AGENT = "StreamKipu/0.1 (https://github.com/bronepoezd410/djangostreaming; academic catalog evaluation)"


SESSION = requests.Session()
SESSION.headers.update({"User-Agent": AGENT})
SESSION.mount("https://", HTTPAdapter(max_retries=Retry(total=4, backoff_factor=1, status_forcelist=(429, 502, 503, 504))))


def get(host, **params):
    response = SESSION.get("https://" + host + "/w/api.php", timeout=30,
                           params=dict(params, format="json", formatversion=2))
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(data["error"])
    return data


def main():
    rows = json.loads((ROOT / "StreamingCepu/core/fixtures/catalog.json").read_text(encoding="utf-8"))
    films = {r["pk"]: r["fields"] for r in rows if r["model"] == "core.film"}
    lines = (ROOT / "tools/ru_titles.txt").read_text(encoding="utf8").splitlines()
    titles = {int(k): title for k, title in (line.split("\t", 1) for line in lines)}
    if len(titles) != 50 or not titles.keys() <= films.keys():
        raise ValueError("This benchmark requires the original 50 fixture IDs")
    query = get("ru.wikipedia.org", action="query", titles="|".join(titles.values()),
                redirects=1, prop="pageprops", ppprop="wikibase_item|disambiguation")["query"]
    redirects = {r["from"]: r["to"] for r in query.get("redirects", [])}
    pages = {p["title"]: p.get("pageprops", {}) for p in query["pages"]}
    ids = {i: pages.get(redirects.get(t, t), {}).get("wikibase_item") for i, t in titles.items()}
    keys = [v for v in ids.values() if v]
    if len(set(keys)) != 50:
        raise ValueError("Missing or repeated Wikidata IDs; review the Russian page titles")
    entities = get("www.wikidata.org", action="wbgetentities", ids="|".join(keys),
                   props="labels|claims", languages="ru")["entities"]
    counts = dict.fromkeys(["ru", "genre", "country", "director", "cast", "duration", "year"], 0)
    for i, q in ids.items():
        entity = entities.get(q, {})
        props = entity.get("claims", {})
        years = [v.get("time", "")[1:5] for v in values(props, "P577") + values(props, "P580")]
        year = films[i]["release_date"][:4]
        label = entity.get("labels", {}).get("ru", {}).get("value", "")
        ok = [bool(label)] + [bool(values(props, k)) for k in ("P136", "P495", "P57", "P161", "P2047")] + [year in years]
        ok[4] = ok[4] or bool(values(props, "P725"))
        for k, present in zip(counts, ok):
            counts[k] += present
        if not all(ok):
            print(i, q, label, [k for k, flag in zip(counts, ok) if not flag])
    print(len(set(keys)), counts)
    names = list(pages)
    lengths = []
    for pos in range(0, len(names), 10):
        time.sleep(0.5)
        part = get("ru.wikipedia.org", action="query", prop="extracts", exintro=1,
                   explaintext=1, exlimit=10, titles="|".join(names[pos:pos + 10]))
        lengths.extend(len(p.get("extract", "").strip()) for p in part["query"]["pages"])
    if len(lengths) != 50:
        raise ValueError("Incomplete extracts response")
    print("Intro >= 300 characters:", sum(n >= 300 for n in lengths), "of", len(lengths))


def values(props, key):
    return [s["mainsnak"]["datavalue"]["value"] for s in props.get(key, [])
            if s["rank"] != "deprecated" and "datavalue" in s["mainsnak"]]


if __name__ == "__main__":
    main()
