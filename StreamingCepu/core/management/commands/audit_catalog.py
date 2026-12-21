"""Report aggregate catalog quality without reading private text or media paths."""
import json

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.db.models.functions import Length, Trim

from core.models import Film, FilmGenre, Genre, Rating, WatchHistory


def duplicates(query, *fields):
    return query.values(*fields).annotate(n=Count("pk")).filter(n__gt=1).count()


def audit():
    films = Film.objects.annotate(
        title_size=Length(Trim("title")), description_size=Length(Trim("description"))
    )
    missing = films.filter(genres=None).order_by("pk")
    return {
        "films": films.count(),
        "genres": Genre.objects.count(),
        "genre_links": FilmGenre.objects.count(),
        "without_genres": missing.count(),
        "without_genres_sample": list(missing.values_list("pk", flat=True)[:20]),
        "empty_titles": films.filter(title_size=0).count(),
        "empty_descriptions": films.filter(description_size=0).count(),
        "descriptions_under_100_chars": films.filter(description_size__lt=100).count(),
        "nonpositive_duration": films.filter(duration__lte=0).count(),
        "same_title_and_date_groups": duplicates(Film.objects, "title", "release_date"),
        "rating_rows": Rating.objects.count(),
        "ratings_outside_1_10": Rating.objects.exclude(rating__range=(1, 10)).count(),
        "multiple_rating_pairs": duplicates(Rating.objects, "user_id", "film_id"),
        "history_rows": WatchHistory.objects.count(),
    }


class Command(BaseCommand):
    help = "Print aggregate catalog checks as JSON. No data changes."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true", help="Fail on invalid required data.")

    def handle(self, *args, **options):
        report = audit()
        self.stdout.write(json.dumps(report, indent=2))
        blocking = ("empty_titles", "empty_descriptions", "nonpositive_duration",
                    "ratings_outside_1_10", "multiple_rating_pairs")
        if options["strict"] and (not report["films"] or any(report[k] for k in blocking)):
            raise CommandError("Catalog needs review")
