from io import BytesIO
from unittest.mock import patch

import numpy as np
import requests
from django.test import SimpleTestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from core import rag_worker as worker
from core.rag import context, RetrievalUnavailable


class WorkerTests(SimpleTestCase):
    def setUp(self):
        worker.INDEX.clear()
        self.addCleanup(worker.INDEX.clear)

    @patch("core.rag_worker.encode")
    def test_change_delete_and_separation(self, encode):
        encode.side_effect = lambda model, texts, **kwargs: np.array(
            [[1., 0.] if text == "космос" else [0., 1.] for text in texts])
        films = {"a": "роман", "b": "космос"}
        first = worker.retrieve("films", films, "космос", 1)
        self.assertEqual(first, dict(indexed=2, updated=2, hits=["b"]))
        self.assertEqual(worker.retrieve("films", films, "", 1)["updated"], 0)
        self.assertEqual(worker.retrieve("help", {"a": "другое"}, "космос", 1)["hits"], ["a"])
        self.assertEqual(worker.retrieve("films", {"a": "космос"}, "космос", 1),
                         dict(indexed=1, updated=1, hits=["a"]))
        self.assertEqual(worker.retrieve("films", {}, "космос", 1)["hits"], [])

    @patch("core.rag_worker.encode", side_effect=RuntimeError)
    def test_failed_build_preserves_previous(self, encode):
        worker.INDEX["films"] = {"old": ("digest", None)}
        with self.assertRaises(RuntimeError):
            worker.retrieve("films", {"new": "текст"}, "", 1)
        self.assertIn("old", worker.INDEX["films"])

    def test_invalid_payload(self):
        for size, code in [(2, "400"), (5000000, "413")]:
            statuses = []
            worker.application({"PATH_INFO": "/v1/retrieve", "REQUEST_METHOD": "POST",
                                "CONTENT_LENGTH": str(size), "wsgi.input": BytesIO(b"{}")},
                               lambda s, headers: statuses.append(s))
            self.assertTrue(statuses[0].startswith(code))


class RagTests(APITestCase):
    url = "/api/rag/context/"
    payload = {"query": "пауза", "corpus": "help"}

    def setUp(self):
        self.user = User.objects.create_user("test-rag")

    def send(self, **args):
        return self.client.post(self.url, {**self.payload, **args}, format="json")

    @patch("core.rag.requests.Session.post")
    def test_permissions_and_validation(self, post):
        self.assertEqual(self.send().status_code, 401)
        self.client.force_authenticate(self.user)
        for args in (dict(limit=11), dict(corpus="users"), dict(query=" "), dict(query="x"*256)):
            self.assertEqual(self.send(**args).status_code, 400)
        post.assert_not_called()

    @patch("core.rag.requests.Session.post")
    def test_live_sources_only(self, post):
        self.client.force_authenticate(self.user)
        post.return_value.status_code = 200
        post.return_value.json.return_value = dict(hits=["resume"], updated=0, indexed=27)
        result = self.send()
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["sources"][0]["urls"], ["/profile"])
        self.assertNotIn(self.user.username, str(post.call_args))
        for keys in (["deleted"], ["resume", "resume"]):
            post.return_value.json.return_value["hits"] = keys
            self.assertEqual(self.send().status_code, 503)
        post.side_effect = requests.Timeout
        self.assertEqual(self.send().status_code, 503)
        self.assertEqual(self.client.get("/api/films/").status_code, 200)

    @patch("core.rag.requests.Session.post")
    @patch("core.rag.corpus_rows")
    def test_budget(self, rows, post):
        rows.return_value = [{"id": str(i), "url": "/", "text": "a"*2000} for i in range(10)]
        post.return_value.status_code = 200
        post.return_value.json.return_value = dict(hits=[str(i) for i in range(10)], updated=0, indexed=10)
        sources = context("help", "вопрос", 10)["sources"]
        self.assertEqual(sum(len(s["text"]) for s in sources), 6000)
        with self.assertRaises(RetrievalUnavailable):
            context("help", "вопрос", 1)
