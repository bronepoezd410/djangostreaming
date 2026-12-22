"""Run with manage.py shell inside the isolated tools/scale.yml project only."""
from math import ceil
from statistics import median
from time import perf_counter
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, transaction
from django.test import Client
from django.test.utils import CaptureQueriesContext

from core.models import Film, FilmGenre, Genre, Rating


def measure(size, rank):
    client = Client(HTTP_HOST="localhost")
    base = dict(compact=1, page=1, page_size=20, ordering="-popularity", duration__lte=300)
    ids = list(Film.objects.order_by("pk").values_list("pk", flat=True))
    expected = sorted(ids, key=lambda pk: rank[pk])
    cases = {
        "home": {},
        "search": {"search": "Интерстеллар"},
        "filter": {"genres": "Драма", "duration__lte": 150},
        "last": {"page": ceil(size / 20)},
    }
    for case, extra in cases.items():
        times = {False: [], True: []}
        for i in range(42):
            grouped = i % 4 in (1, 2)
            with patch.object(connection.features, "allows_group_by_selected_pks", grouped), \
                    CaptureQueriesContext(connection) as sql:
                start = perf_counter()
                response = client.get("/api/films/", {**base, **extra})
                elapsed = (perf_counter() - start) * 1000
            assert response.status_code == 200 and len(sql) == 3, (case, response.status_code, len(sql))
            data = response.json()
            assert data["results"]
            if case in ("home", "last"):
                assert data["count"] == size
                offset = (extra.get("page", 1) - 1) * 20
                assert [x["id"] for x in data["results"]] == expected[offset:offset+20]
            if case == "search":
                assert all("Интерстеллар" in x["title"] for x in data["results"])
            if case == "filter":
                assert all(x["duration"] <= 150 and any(g["name"] == "Драма" for g in x["genres"])
                           for x in data["results"])
            if i % 2 == 0:
                first = data
            else:
                assert data == first
            if i >= 2:
                times[grouped].append(elapsed)
        print(size, case, *(f"{median(t):.1f}/{sorted(t)[18]:.1f}" for t in times.values()),
              len(sql), flush=True)


@transaction.atomic
def benchmark():
    if connection.settings_dict["NAME"] != "streamkipu_benchmark" or Film.objects.count() != 50:
        raise RuntimeError("Requires an isolated benchmark database with 50 films")
    drama = Genre.objects.get(name="Драма")
    other = Genre.objects.exclude(pk=drama.pk).first()
    users = [User.objects.create_user(f"bench{i}") for i in range(5)]
    previous = set()
    for size in (50, 150, 1000, 5000):
        if size == 150:
            call_command("import_catalog", apply=True, base_only=True)
            call_command("import_catalog", apply=True, base_only=True)
        if size > 150:
            Film.objects.bulk_create([
                Film(title=("Интерстеллар" if i % 50 == 0 else "Фильм") + f" {i}",
                     release_date="2020-01-01", duration=80+i % 120, description="Тест " * 20)
                for i in range(len(previous), size)
            ], batch_size=500)
        ids = list(Film.objects.order_by("pk").values_list("pk", flat=True))
        added = [(i, pk) for i, pk in enumerate(ids) if pk not in previous]
        if size > 150:
            FilmGenre.objects.bulk_create([FilmGenre(film_id=pk, genre=drama if i % 3 == 0 else other)
                                           for i, pk in added])
        Rating.objects.bulk_create([Rating(film_id=pk, user=users[j], rating=1+(i+j) % 10)
                                    for i, pk in added for j in range(i % 6)], batch_size=500)
        previous = set(ids)
        ranks = {}
        for i, pk in enumerate(ids):
            scores = [1+(i+j) % 10 for j in range(i % 6)]
            ranks[pk] = (-len(scores), -sum(scores) / max(1, len(scores)), pk)
        measure(size, ranks)
    transaction.set_rollback(True)


benchmark()
