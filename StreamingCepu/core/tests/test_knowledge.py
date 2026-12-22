import json
from io import StringIO
from xml.etree import ElementTree

from django.core.management import call_command
from django.test import TestCase

from core.knowledge import documents
from core.models import Film


class KnowledgeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_catalog")
        call_command("import_catalog", apply=True)

    def test_public_corpora(self):
        with self.assertNumQueries(5):
            films = list(documents())
        self.assertEqual(len({x["id"] for x in films}), 500)
        for row in films:
            self.assertEqual(len(set(row["tags"])), 3)
            self.assertEqual(len(set(row["atmosphere"])), 2)
            self.assertGreater(len(row["synopsis"]), 100)
            self.assertNotIn("video", row)
            self.assertNotIn("reviews", row)
        for corpus, size in (("films", 500), ("help", 22), ("guides", 82)):
            output = StringIO()
            call_command("export_knowledge", corpus, stdout=output)
            rows = [json.loads(line) for line in output.getvalue().splitlines()]
            self.assertEqual(len({r["id"] for r in rows}), size)

    def test_guides_cover_live_catalog(self):
        from core.knowledge import guides_for
        with self.assertNumQueries(1):
            guides = guides_for()
        items = [i for g in guides for i in g["items"]]
        self.assertEqual(len(items), 505)
        self.assertEqual(len({i["qid"] for i in items}), 500)
        detail = self.client.get("/api/films/4/").json()
        links = [i["url"] for g in detail["guides"] for i in g["items"]]
        self.assertNotIn("/films/4", links)
        self.assertIn("/films/34", links)
        Film.objects.filter(pk=34).delete()
        self.assertFalse(any(i["url"] == "/films/34" for g in guides_for() for i in g["items"]))

    def test_posters_and_override(self):
        with self.assertNumQueries(2):
            films = self.client.get("/api/films/?compact=1").json()
        covers = [x["image"] for x in films if "/api/covers/" in x["image"]]
        self.assertEqual(len(set(covers)), 450)
        for url in covers:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(ElementTree.fromstring(response.content).tag.endswith("svg"))
        self.assertEqual(self.client.get("/api/covers/unknown.svg").status_code, 404)
        Film.objects.filter(pk=4).update(description="Локальный текст")
        detail = self.client.get("/api/films/4/").json()
        self.assertEqual(detail["synopsis"], "Локальный текст")
        self.assertIn("космос", detail["tags"])
