import json
from datetime import date
from pathlib import Path
from time import perf_counter

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Country, Credit, Film, FilmGenre, FilmMetadata, Genre, Person

SOURCE = Path(__file__).resolve().parents[2] / "data/catalog_v1.json"
ROLES = ("director", "actor", "voice")


def ensure_entities(model, names):
    existing = model.objects.in_bulk(names, field_name="qid")
    model.objects.bulk_create([model(qid=q, name=n) for q, n in names.items() if q not in existing])
    return model.objects.in_bulk(names, field_name="qid")


class Command(BaseCommand):
    help = "Check the catalog. Use --apply to add missing records atomically."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--base-only", action="store_true", help="Original 150 for benchmarks")

    @transaction.atomic
    def handle(self, *args, apply=False, **options):
        start = perf_counter()
        rows = json.loads(SOURCE.read_text(encoding="utf8"))
        expected = 150
        if not options["base_only"]:
            rows.extend(json.loads(SOURCE.with_name("catalog_v2.json").read_text(encoding="utf8")))
            expected = 500
        if len(rows) != expected or len({r["qid"] for r in rows}) != expected:
            raise CommandError("Incomplete or duplicate QIDs")
        films = Film.objects.order_by("pk")
        if apply:
            films = films.select_for_update()
        current = {i: (t, str(d)) for i, t, d in films.values_list("pk", "title", "release_date")}
        titles = {(t.casefold(), d[:4]) for t, d in current.values()}
        linked = dict(FilmMetadata.objects.values_list("qid", "film_id"))
        occupied = set(linked.values())
        genres = dict(Genre.objects.values_list("name", "pk"))
        tagged = set(FilmGenre.objects.values_list("film_id", flat=True))
        pending = []
        for row in rows:
            q, pk = row["qid"], row["pk"]
            if q in linked:
                if pk and linked[q] != pk:
                    raise CommandError(f"Different film for {q}")
                continue
            title, released = row["title"], row["release_date"]
            key = title.casefold(), released[:4]
            if pk:
                if current.get(pk) != (title, released) or pk in occupied:
                    raise CommandError(f"Check existing film {pk} ({q})")
                occupied.add(pk)
            else:
                if key in titles or not row["description"] or row["duration"] <= 0:
                    raise CommandError(f"Duplicate or invalid film {q}")
                date.fromisoformat(released)
                titles.add(key)
            if set(row["genres"]) - genres.keys() or (pk not in tagged and not row["genres"]):
                raise CommandError(f"Check genres for {q}")
            pending.append(row)
        if apply and pending:
            self.insert(pending, genres, tagged)
        self.stdout.write(f"{'Applied' if apply else 'Preview'}: metadata={len(pending)}, "
                          f"new={sum(not r['pk'] for r in pending)}, {perf_counter()-start:.3f}s")

    def insert(self, rows, genres, tagged):
        people = ensure_entities(Person, {q: n for r in rows for role in ROLES
                                          for q, n in r[role].items()})
        countries = ensure_entities(Country, {q: n for r in rows for q, n in r["countries"].items()})
        credits, links, tags = [], [], []
        for row in rows:
            pk = row["pk"]
            if not pk:
                pk = Film.objects.create(**{k: row[k] for k in (
                    "title", "release_date", "duration", "description")}).pk
            if pk not in tagged:
                tags.extend(FilmGenre(film_id=pk, genre_id=genres[g]) for g in row["genres"])
            metadata = FilmMetadata.objects.create(film_id=pk, **{k: row[k] for k in (
                "qid", "kind", "original_title", "wiki_title", "wiki_revision", "source_genres")})
            links.extend(FilmMetadata.countries.through(filmmetadata=metadata, country=countries[q])
                         for q in row["countries"])
            for role in ROLES:
                credits.extend(Credit(metadata=metadata, role=role, person=people[q], position=i)
                               for i, q in enumerate(row[role]))
        FilmGenre.objects.bulk_create(tags)
        Credit.objects.bulk_create(credits)
        FilmMetadata.countries.through.objects.bulk_create(links)
