from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from core.models import Film, FilmGenre, Genre, Rating, Comment


class CatalogTests(APITestCase):
    url = "/api/films/"

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("reader")
        cls.first = Genre.objects.create(name="Drama")
        cls.second = Genre.objects.create(name="Mystery")
        for i in range(25):
            film = Film.objects.create(title=f"Film {i:02}", duration=90+i, release_date="2020-01-01")
            film.genres.add(cls.first)
            if i == 0:
                cls.target = film
                film.genres.add(cls.second)
                for value in (8, 9):
                    author = cls.user if value == 8 else User.objects.create_user("second")
                    Rating.objects.create(film=film, user=author, rating=value)
                    Comment.objects.create(film=film, user=cls.user, text="Good")
            elif i < 10:
                Rating.objects.create(film=film, user=cls.user, rating=9)

    def test_constant_queries(self):
        for params, count in (({}, 25), ({"duration__lte": 90}, 1)):
            with self.assertNumQueries(3):
                response = self.client.get(self.url, params)
            self.assertEqual(len(response.data), count)
            self.assertEqual(response.data[0]["average_rating"], 8.5)
            self.assertEqual(len(response.data[0]["reviews"]), 2)
        with self.assertNumQueries(3):
            detail = self.client.get(f"{self.url}{self.target.pk}/")
        self.assertIn("video_url", detail.data)

    def test_paged_cards(self):
        with self.assertNumQueries(3):
            page = self.client.get(self.url, {"compact": 1, "page": 1, "ordering": "-popularity"}).data
        self.assertEqual(page["count"], 25)
        self.assertEqual(len(page["results"]), 20)
        top = page["results"][0]
        self.assertEqual(top["id"], self.target.pk)
        self.assertNotIn("reviews", top)
        self.assertNotIn("video_url", top)
        last = self.client.get(page["next"]).data
        self.assertIsNone(last["next"])
        self.assertEqual(len({f["id"] for f in page["results"] + last["results"]}), 25)

    def test_filters(self):
        for genres in ("Drama,Mystery", f"{self.first.pk},{self.second.pk}", "Drama,Mystery,Drama"):
            result = self.client.get(self.url, {"genres": genres}).data
            self.assertEqual([x["id"] for x in result], [self.target.pk])
            self.assertEqual(len(result[0]["genres"]), 2)
        page = self.client.get(self.url, {"search": "film 24", "page": 1}).data
        self.assertEqual(page["count"], 1)
        self.assertIsNone(page["results"][0]["average_rating"])

    def test_sort_and_bounds(self):
        for order, expected in (("-average_rating", 9), ("average_rating", 8.5)):
            result = self.client.get(self.url, {"ordering": order}).data
            self.assertEqual(result[0]["average_rating"], expected)
            self.assertIsNone(result[-1]["average_rating"])
        for bad in ({"duration__lte": "x"}, {"duration": -1}, {"page_size": 101}, {"ordering": "bad"}):
            self.assertEqual(self.client.get(self.url, bad).status_code, 400)
        self.assertEqual(self.client.get(self.url, {"page": 99}).status_code, 404)

    def test_review_and_comment_queries(self):
        self.client.force_authenticate(self.user)
        for url in (f"/api/user/{self.user.pk}/reviews/", f"/films/{self.target.pk}/ratings/",
                    f"/api/films/{self.target.pk}/comments/list/"):
            with self.assertNumQueries(1):
                response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertGreaterEqual(len(response.data), 2)

    def test_unique_genre(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FilmGenre.objects.create(film=self.target, genre=self.first)


    def test_staff_edit_and_read(self):
        self.user.is_staff = True
        self.client.force_authenticate(self.user)
        response = self.client.patch(f"{self.url}{self.target.pk}/", {"title": "Changed"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Changed")
        self.assertEqual(len(response.data["reviews"]), 2)
        self.assertEqual(response.data["average_rating"], 8.5)
