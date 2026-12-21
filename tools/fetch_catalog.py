"""Fetch public source data into a local cache; no database access."""
import hashlib
import json
import time
from pathlib import Path

from probe_wikimedia import ROOT, get, values

CACHE = ROOT / ".catalog-cache"
TOOLS = Path(__file__).parent
WD = "www.wikidata.org"
RU = "ru.wikipedia.org"


def cached(host, **params):
    key = hashlib.sha256(json.dumps([host, params], ensure_ascii=False).encode()).hexdigest()
    dest = CACHE / (key + ".json")
    if dest.exists():
        return json.loads(dest.read_text(encoding="utf8"))
    time.sleep(0.7)
    result = get(host, **params)
    dest.write_text(json.dumps(result, ensure_ascii=False), encoding="utf8")
    return result


def batches(items, size=50):
    for i in range(0, len(items), size):
        yield "|".join(items[i:i + size])


def main():
    CACHE.mkdir(exist_ok=True)
    records = {}
    for line in (TOOLS / "ru_titles.txt").read_text(encoding="utf8").splitlines():
        pk, title = line.split("\t")
        records[title] = {"pk": int(pk)}
    for line in (TOOLS / "candidates.txt").read_text(encoding="utf8").splitlines():
        year, title = line.split(" ", 1)
        records[title] = {"year": year}
    pages = {}
    for batch in batches(list(records), 25):
        result = cached(RU, action="query", titles=batch, redirects=1, prop="pageprops|info",
                        ppprop="wikibase_item|disambiguation")["query"]
        aliases = {r["to"]: r["from"] for r in result.get("redirects", [])}
        for page in result["pages"]:
            title = page["title"]
            props = page.get("pageprops", {})
            if "wikibase_item" not in props or "disambiguation" in props:
                continue
            qid = props["wikibase_item"]
            pages[qid] = dict(records[aliases.get(title, title)], page=title, revision=page["lastrevid"])
    print("Matched pages", len(pages), flush=True)
    for batch in batches(sorted(pages), 20):
        data = cached(WD, action="wbgetentities", ids=batch, props="labels|claims", languages="ru")
        for qid, obj in data["entities"].items():
            row = pages[qid]
            row["title"] = obj.get("labels", {}).get("ru", {}).get("value")
            row["claims"] = {k: values(obj["claims"], k) for k in
                             ("P31", "P577", "P580", "P2047", "P136", "P495", "P57", "P161", "P725", "P1476")}
        print("Loaded", batch.split("|")[0], flush=True)
    (CACHE / "pages.json").write_text(json.dumps(pages, ensure_ascii=False), encoding="utf8")
    labels = {}
    ids = sorted({v["id"] for row in pages.values() for k in ("P136", "P495", "P57", "P161", "P725")
                  for v in row["claims"][k][:5]})
    for batch in batches(ids):
        result = cached(WD, action="wbgetentities", ids=batch, props="labels", languages="ru|en")
        for key, obj in result["entities"].items():
            names = obj.get("labels", {})
            labels[key] = (names.get("ru") or names.get("en") or {}).get("value")
    (CACHE / "labels.json").write_text(json.dumps(labels, ensure_ascii=False), encoding="utf8")
    print("Labels", len(labels))


if __name__ == "__main__":
    main()
