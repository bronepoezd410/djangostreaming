"""Offline release checks, independent of Django and the Wikimedia cache."""
import json
import re
from datetime import date
from pathlib import Path
from unittest import TestCase

CORE = Path(__file__).resolve().parents[1] / "StreamingCepu/core"


class SnapshotTests(TestCase):
    def test_release(self):
        rows = json.loads((CORE / "data/catalog_v1.json").read_text(encoding="utf8"))
        fixture = json.loads((CORE / "fixtures/catalog.json").read_text(encoding="utf8"))
        films = {x["pk"]: x["fields"] for x in fixture if x["model"] == "core.film"}
        genres = {x["fields"]["name"] for x in fixture if x["model"] == "core.genre"}
        self.assertEqual(len(rows), 150)
        self.assertEqual(len({r["qid"] for r in rows}), 150)
        self.assertEqual(len({(r["title"].casefold(), r["release_date"][:4]) for r in rows}), 150)
        self.assertEqual(sum(r["pk"] is None for r in rows), 100)
        for row in rows:
            self.assertRegex(row["qid"], r"^Q[1-9]\d*$")
            self.assertGreater(row["wiki_revision"], 0)
            self.assertTrue(row["countries"] and row["original_title"])
            self.assertTrue(set(row["genres"]) <= genres)
            date.fromisoformat(row["release_date"])
            if row["pk"]:
                original = films.pop(row["pk"])
                for key in ("title", "release_date"):
                    self.assertEqual(original[key], row[key])
            else:
                self.assertTrue(row["genres"] and row["director"])
                self.assertTrue(row["actor"] or row["voice"])
                self.assertGreater(row["duration"], 0)
                self.assertRegex(row["description"], re.compile("[а-яё]{3}"))
        self.assertFalse(films)
