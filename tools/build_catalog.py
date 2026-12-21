"""Compile the reviewed QID selection from the local Wikimedia cache."""
import json
from datetime import date

from fetch_catalog import ROOT, CACHE, TOOLS

CORE = ROOT / "StreamingCepu/core"
GENRES = {
    "Q130232": "Драма", "Q188473": "Боевик", "Q319221": "Приключения",
    "Q157443": "Комедия", "Q471839": "Фантастика", "Q2484376": "Триллер",
    "Q157394": "Фэнтези", "Q959790": "Криминал", "Q1200678": "Детектив",
    "Q859369": "Комедия", "Q2143665": "Семейный", "Q1361932": "Семейный",
    "Q19367312": "Триллер", "Q1054574": "Мелодрама", "Q17013749": "Исторический",
    "Q200092": "Ужасы", "Q369747": "Военный", "Q842256": "Музыкальный",
    "Q109733304": "Триллер", "Q895583": "Спорт", "Q113485322": "Криминал",
    "Q116514801": "Исторический", "Q118612349": "Комедия",
}


def main():
    pages, labels = [json.loads((CACHE / f"{name}.json").read_text(encoding="utf8"))
                     for name in ("pages", "labels")]
    fixture = json.loads((CORE / "fixtures/catalog.json").read_text(encoding="utf8"))
    films = {x["pk"]: x["fields"] for x in fixture if x["model"] == "core.film"}
    texts = dict(line.split(" ", 1) for line in
                 (TOOLS / "synopses.txt").read_text(encoding="utf-8-sig").splitlines())
    rows = []
    for qid, page in sorted(pages.items()):
        pk = page.get("pk")
        if not pk and qid not in texts:
            continue
        claims = page["claims"]
        types = {x["id"] for x in claims["P31"]}
        animated = types & {"Q202866", "Q20650540", "Q17517379"}
        series = "Q5398426" in types
        if not (animated or series or "Q11424" in types):
            raise ValueError(qid)
        row = dict(qid=qid, pk=pk, wiki_title=page["page"], wiki_revision=page["revision"],
                   kind="series" if series else "film",
                   original_title=next((x["text"] for x in claims["P1476"]), ""))
        for key, prop in dict(source_genres="P136", countries="P495", director="P57",
                              actor="P161", voice="P725").items():
            ids = dict.fromkeys(x["id"] for x in claims[prop][:5])
            row[key] = {i: labels[i] for i in ids if labels.get(i)}
        genres = {GENRES[x["id"]] for x in claims["P136"] if x["id"] in GENRES}
        if animated:
            genres.add("Мультфильм")
        row["genres"] = sorted(genres)
        if pk:
            row.update(title=films[pk]["title"], release_date=films[pk]["release_date"])
        else:
            runtime = claims["P2047"][0]
            if not runtime["unit"].endswith("/Q7727") or series:
                raise ValueError(qid)
            premiere = min(date.fromisoformat(x["time"][1:11]) for x in claims["P577"]
                           if x["precision"] == 11 and x["time"][1:5] == page["year"])
            row.update(title=page["title"], release_date=str(premiere),
                       duration=int(runtime["amount"]), description=texts[qid])
        rows.append(row)
        if not genres or not row["countries"] or not row["director"]:
            print(qid, row["title"], row["genres"], bool(row["countries"]), bool(row["director"]))
    if len(rows) != 150 or len(texts) != 100 or {r["pk"] for r in rows} != set(films) | {None}:
        raise ValueError("Incomplete source selection")
    path = CORE / "data/catalog_v1.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
