from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from core.models import Film, FilmGenre, Genre


class SeedCatalogTests(TestCase):
    def seed(self):
        call_command("seed_catalog", stdout=StringIO())

    def test_seed_and_preserve_existing_edits(self):
        self.seed()
        self.assertEqual(Film.objects.count(), 50)
        self.assertEqual(Genre.objects.count(), 20)
        pairs = FilmGenre.objects.values_list("film_id", "genre_id")
        self.assertEqual(pairs.count(), 174)
        self.assertEqual(pairs.distinct().count(), 174)
        film = Film.objects.first()
        Film.objects.filter(pk=film.pk).update(title="Edited")
        self.seed()
        film.refresh_from_db()
        self.assertEqual(film.title, "Edited")
        self.assertEqual(Film.objects.count(), 50)

    def test_partial_catalog_is_not_overwritten(self):
        Genre.objects.create(name="Custom")
        self.seed()
        self.assertEqual(Genre.objects.count(), 1)
        self.assertFalse(Film.objects.exists())
