from unittest.mock import patch

from django.test import TestCase

from core.models import Film, FilmMetadata, Genre


class SemanticTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        genre = Genre.objects.create(name="Драма")
        for i in range(1, 26):
            film = Film.objects.create(title=f"История {i}", duration=80+i,
                                       description="Аннотация", release_date="2020-01-01")
            FilmMetadata.objects.create(film=film, qid=f"Q{i}", kind="film",
                                        wiki_title=film.title, wiki_revision=1)
            if i % 2:
                film.genres.add(genre)

    def page(self, **params):
        return self.client.get("/api/films/", dict(
            dict(page=1, mode="semantic", search="воспоминания", compact=1), **params))

    @patch("core.semantic.rank", return_value=["Q999"] + [f"Q{i}" for i in range(25, 0, -1)])
    def test_strict_filters_before_cutoff(self, rank):
        result = self.page(genres="Драма", duration__lte=85).json()
        self.assertEqual([x["duration"] for x in result["results"]], [85, 83, 81])
        self.assertEqual(self.page().json()["count"], 20)
        page = self.page(page_size=2, page=2).json()
        self.assertEqual([x["duration"] for x in page["results"]], [103, 102])
        hybrid = self.page(mode="hybrid", search="История 2").json()
        self.assertEqual(hybrid["results"][0]["title"], "История 2")
        self.assertEqual(len({x["id"] for x in hybrid["results"]}), 20)

    @patch("core.semantic.rank", side_effect=FileNotFoundError)
    def test_fallback(self, rank):
        result = self.page(search="История 25").json()
        self.assertTrue(result["fallback"])
        self.assertEqual(result["count"], 1)
        self.assertEqual(self.page(mode="bad").status_code, 400)
        self.assertEqual(self.page(search="").json()["count"], 25)
        self.page(mode="title")
        rank.assert_called_once()
