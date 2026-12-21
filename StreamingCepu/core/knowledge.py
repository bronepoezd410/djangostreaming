"""Versioned Russian editorial data. Never modify Film or import user activity."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"


def read_rows(name):
    result = {}
    for line in (DATA / name).read_text(encoding="utf8").splitlines():
        key, mood, tags, text = line.split("\t")
        if key in result:
            raise ValueError(f"Duplicate editorial key {key}")
        result[key] = (mood.split(", "), tags.split(", "), text)
    return result


def load():
    original = read_rows("editorial.tsv")
    expansion = read_rows("expansion.tsv")
    fixture = json.loads((ROOT / "fixtures/catalog.json").read_text(encoding="utf8"))
    descriptions = {x["pk"]: x["fields"]["description"] for x in fixture if x["model"] == "core.film"}
    entries = {}
    for row in json.loads((DATA / "catalog_v1.json").read_text(encoding="utf8")):
        pk, qid = row["pk"], row["qid"]
        mood, tags, extra = original.pop(str(pk)) if pk else expansion.pop(qid[1:])
        base = descriptions[pk] if pk else row["description"]
        synopsis = extra if pk in (41, 52) else f"{base} {extra}"
        entries[qid] = dict(title=row["title"], base=base, year=row["release_date"][:4],
                            synopsis=synopsis, atmosphere=mood, tags=tags)
    if original or expansion:
        raise ValueError("Unmatched editorial data")
    return entries


ENTRIES = load()


def enrichment(film):
    item = ENTRIES.get(getattr(film, "catalog_qid", None))
    if not item or item["title"] != film.title:
        return {}
    return {"atmosphere": item["atmosphere"], "tags": item["tags"],
            "synopsis": item["synopsis"] if film.description == item["base"] else film.description}


def documents():
    from .models import FilmMetadata

    rows = (FilmMetadata.objects.select_related("film").defer("film__video", "film__video_path_encrypted")
            .prefetch_related("film__genres", "countries", "credit_set__person").order_by("qid"))
    roles = {"director": "Режиссёры", "actor": "Актёры", "voice": "Озвучивание"}
    for meta in rows:
        film = meta.film
        film.catalog_qid = meta.qid
        info = enrichment(film)
        genres = sorted(x.name for x in film.genres.all())
        countries = sorted(x.name for x in meta.countries.all())
        people = {role: [] for role in roles}
        for credit in sorted(meta.credit_set.all(), key=lambda c: c.position):
            people[credit.role].append(credit.person.name)
        kind = "Сериал" if meta.kind == "series" else "Фильм"
        text = [f"{kind} «{film.title}» ({film.release_date.year}), {film.duration} мин.",
                meta.original_title, info.get("synopsis", film.description)]
        for label, values in [("Жанры", genres), ("Страны", countries),
                              ("Темы", info.get("tags", [])), ("Атмосфера", info.get("atmosphere", [])),
                              *((roles[k], v) for k, v in people.items())]:
            if values:
                text.append(label + " — " + ", ".join(values))
        yield dict(id=meta.qid, url=f"/films/{film.pk}", title=film.title, kind=meta.kind,
                   year=film.release_date.year, duration=film.duration, genres=genres,
                   countries=countries, people=people, text="\n".join(text), **info)
