import json
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.db import IntegrityError, transaction

from core.models import Film, Genre, Rating


class CatalogAuditTests(TestCase):
    def film(self, **fields):
        data = dict(title="Film", description="Short", duration=90, release_date="2010-01-01")
        return Film.objects.create(**{**data, **fields})

    def test_quality_warnings_do_not_block_or_expose_titles(self):
        film = self.film()
        self.film().genres.add(Genre.objects.create(name="Drama"))
        stream = StringIO()
        call_command("audit_catalog", strict=True, stdout=stream)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["without_genres_sample"], [film.pk])
        self.assertEqual(report["same_title_and_date_groups"], 1)
        self.assertEqual(report["descriptions_under_100_chars"], 2)
        self.assertNotIn("Film", stream.getvalue())

    def test_strict_mode_reports_before_failing_and_preserves_rows(self):
        film = self.film(duration=0, description="   ")
        user = User.objects.create_user("test")
        Rating.objects.create(user=user, film=film, rating=5)
        for score in [0, 11]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Rating.objects.create(user=User.objects.create_user(str(score)), film=film, rating=score)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Rating.objects.create(user=user, film=film, rating=7)
        stream = StringIO()
        with self.assertRaises(CommandError):
            call_command("audit_catalog", strict=True, stdout=stream)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["nonpositive_duration"], 1)
        self.assertEqual(report["empty_descriptions"], 1)
        self.assertEqual(report["multiple_rating_pairs"], 0)
        self.assertEqual(report["ratings_outside_1_10"], 0)
        self.assertEqual(Rating.objects.count(), 1)

    def test_empty_catalog(self):
        with self.assertRaises(CommandError):
            call_command("audit_catalog", strict=True, stdout=StringIO())
