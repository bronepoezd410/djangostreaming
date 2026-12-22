from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APITestCase

from core.assistant import TOPICS, answer
from core.rag import RetrievalUnavailable, corpus_rows


@override_settings(CACHES={"default": {
    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    "LOCATION": "assistant-tests",
}})
class HelpTests(APITestCase):
    url = "/api/rag/assistant/"

    def setUp(self):
        self.user = User.objects.create_user("test-helper")
        self.client.force_authenticate(self.user)

    def send(self, query):
        return self.client.post(self.url, {"query": query}, format="json")

    @patch("core.assistant.retrieve_rows")
    def test_rate_limit(self, retrieve):
        self.client.force_authenticate(User.objects.create_user("limit-test"))
        for _ in range(30):
            self.assertEqual(self.send("Как скачать фильм?").status_code, 200)
        self.assertEqual(self.send("Как скачать фильм?").status_code, 429)
        retrieve.assert_not_called()

    @patch("core.assistant.retrieve_rows")
    def test_auth_and_limits(self, retrieve):
        for query in (" ", "x" * 256, None):
            self.assertEqual(self.send(query).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.send("Как найти фильм?").status_code, 401)
        retrieve.assert_not_called()

    @patch("core.assistant.retrieve_rows", return_value=(["profile", "avatar"], 0))
    def test_reviewed_answer(self, retrieve):
        response = self.send("Где изменить аватар?")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response.data["answer"]["id"], "avatar")
        self.assertEqual(response.data["answer"]["url"], "/profile")
        self.assertEqual(retrieve.call_args.args[0], "help")
        self.assertNotIn(self.user.username, str(retrieve.call_args))

    @patch("core.assistant.retrieve_rows", side_effect=RetrievalUnavailable)
    def test_all_articles_available_offline(self, retrieve):
        rows = corpus_rows("help")
        self.assertEqual(set(TOPICS), {r["id"] for r in rows})
        for row in rows:
            title, text = row["text"].split("\n", 1)
            result = answer(title)
            self.assertTrue(result["fallback"])
            self.assertEqual(result["answer"]["id"], row["id"])
            self.assertEqual(result["answer"]["text"], text)
            self.assertIn(row["url"], ("/", "/profile", "/#catalog"))

    @patch("core.assistant.retrieve_rows", return_value=(["login", "unseen"], 0))
    def test_scope_and_ambiguity(self, retrieve):
        for question in ("Как удалить аккаунт?", "Какая погода?", "Как скачать фильм?"):
            self.assertIsNone(self.send(question).data["answer"])
        self.assertEqual(self.send("Как очистить список просмотренного?").data["answer"]["id"], "history")
        self.assertEqual(self.send("Как скрыть просмотренные?").data["answer"]["id"], "unseen")

    @patch("core.rag.requests.Session.post")
    def test_bad_worker_output_cannot_supply_a_link(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"indexed": 27, "updated": 0, "hits": ["https://example.org"]}
        result = self.send("Как поменять аватар?").data
        self.assertTrue(result["fallback"])
        self.assertEqual(result["answer"]["url"], "/profile")
