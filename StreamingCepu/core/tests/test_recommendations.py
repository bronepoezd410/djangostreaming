from unittest.mock import patch

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from core.models import Film, FilmMetadata, Genre, Rating, WatchHistory
from core.rag import RetrievalUnavailable


class PicksTests(APITestCase):
    url = "/api/rag/recommendations/"

    def setUp(self):
        self.user = User.objects.create_user("viewer1")
        self.other = User.objects.create_user("viewer2")
        self.client.force_authenticate(self.user)
        self.films = []
        for i, genre in enumerate(["Драма", "Комедия", "Комедия", "Драма"]):
            film = Film.objects.create(title=f"Film {i}", release_date="2010-01-01", duration=90+i)
            FilmMetadata.objects.create(film=film, qid=f"Q{i}", wiki_revision=1, wiki_title=film.title, kind="film")
            film.genres.add(Genre.objects.get_or_create(name=genre)[0])
            self.films.append(film)

    def send(self, **data):
        return self.client.post(self.url, data, format="json")

    def ids(self, **data):
        response = self.send(**data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        return [item["id"] for item in response.data["results"]]

    def test_auth_validation(self):
        for args in [dict(limit=11), dict(query="x"*201), dict(mood="invalid"), dict(minutes=-1)]:
            self.assertEqual(self.send(**args).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.send().status_code, 401)

    def test_independent_profiles_and_opt_out(self):
        Rating.objects.create(user=self.user, film=self.films[2], rating=10)
        Rating.objects.create(user=self.other, film=self.films[2], rating=1)
        first = self.ids()
        self.assertEqual(first[0], self.films[1].pk)
        self.assertNotIn(self.films[2].pk, first)
        neutral = self.ids(personalized=False)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.ids(personalized=False), neutral)
        self.assertEqual(self.ids()[-1], self.films[1].pk)

    def test_history(self):
        WatchHistory.objects.create(user=self.user, film=self.films[2], duration=100, position=85)
        self.assertEqual(self.ids(unseen=True)[0], self.films[1].pk)
        self.assertNotIn(self.films[2].pk, self.ids(personalized=False, unseen=True))
        self.client.force_authenticate(self.other)
        self.assertIn(self.films[2].pk, self.ids(unseen=True))

    @patch("core.recommendations.retrieve_rows")
    def test_semantics_and_hard_filters(self, retrieve):
        retrieve.return_value = (["Q3", "Q2", "Q0", "Q1"], 0)
        self.assertEqual(self.ids(query="друзья", limit=1), [self.films[3].pk])
        self.assertEqual(self.ids(query="друзья", genres=["Комедия"], minutes=91), [self.films[1].pk])
        self.assertEqual(self.ids(genres=["Драма", "Комедия"]), [])

    @patch("core.recommendations.retrieve_rows", side_effect=RetrievalUnavailable)
    def test_fallback(self, retrieve):
        response = self.send(query="Film 2")
        self.assertTrue(response.data["fallback"])
        self.assertEqual(response.data["results"][0]["id"], self.films[2].pk)

    @patch("core.recommendations.retrieve_rows", return_value=(["Q0", "Q1"], 0))
    @patch("core.recommendations.corpus_rows")
    def test_mood(self, rows, retrieve):
        rows.return_value = [dict(id="Q0", genres=[], title="a"),
                             dict(id="Q1", genres=[], title="b", atmosphere=["весёлая"])]
        self.assertEqual(self.ids(query="друзья", mood="Весёлое")[0], self.films[1].pk)
