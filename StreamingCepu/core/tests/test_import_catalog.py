from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import TestCase

from core.models import Country, Credit, Film, FilmGenre, FilmMetadata, Person


class ImportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_catalog")

    def test_preview_and_repeat(self):
        Film.objects.filter(pk=4).update(description="Моя аннотация")
        old = list(Film.objects.order_by("pk").values())
        call_command("import_catalog")
        self.assertFalse(FilmMetadata.objects.exists())
        self.assertEqual(Film.objects.count(), 50)
        call_command("import_catalog", apply=True)
        self.assertEqual(list(Film.objects.order_by("pk").values()[:50]), old)
        self.assertEqual(Film.objects.count(), 500)
        self.assertEqual(FilmMetadata.objects.count(), 500)
        self.assertEqual(FilmMetadata.objects.get(film_id=46).kind, "series")
        self.assertFalse(Film.objects.filter(genres=None).exists())
        self.assertFalse(FilmMetadata.objects.filter(countries=None).exists())
        self.assertTrue(Credit.objects.exists())
        models = (Film, FilmMetadata, FilmGenre, Person, Country, Credit)
        counts = [m.objects.count() for m in models]
        call_command("import_catalog", apply=True)
        self.assertEqual([m.objects.count() for m in models], counts)

    def test_upgrade(self):
        call_command("import_catalog", apply=True, base_only=True)
        old = list(Film.objects.order_by("pk").values())
        self.assertEqual(len(old), 150)
        call_command("import_catalog", apply=True)
        self.assertEqual(list(Film.objects.order_by("pk").values()[:150]), old)
        self.assertEqual(Film.objects.count(), 500)

    def test_conflict(self):
        Film.objects.filter(pk=4).update(title="Другой фильм")
        with self.assertRaises(CommandError):
            call_command("import_catalog", apply=True)
        self.assertEqual(Film.objects.count(), 50)

    def test_rollback(self):
        with patch.object(Credit.objects, "bulk_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                call_command("import_catalog", apply=True)
        self.assertEqual(Film.objects.count(), 50)
        self.assertFalse(Person.objects.exists())
        self.assertFalse(FilmMetadata.objects.exists())
