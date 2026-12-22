from math import log2, ceil
from statistics import median
from time import perf_counter
from unittest.mock import patch

from django.core.management.base import BaseCommand, CommandError
from django.test import Client

from core import semantic
from core.knowledge import DATA
from core.models import FilmMetadata


class Command(BaseCommand):
    help = "Paired local API measurements on annotated Russian queries"

    def handle(self, *args, **kwargs):
        cases = [line.split("\t") for line in (DATA / "search_eval.tsv").read_text(
            encoding="utf8").splitlines()]
        live = set(FilmMetadata.objects.values_list("qid", flat=True))
        client = Client(HTTP_HOST="localhost")
        original = semantic.rank
        for model, mode in [("title", "title"), ("mini", "semantic"),
                            ("e5", "semantic"), ("e5", "hybrid"), ("mini", "hybrid")]:
            def run(text):
                response = client.get("/api/films/", dict(page=1, compact=1, page_size=20,
                                  search=text, mode=mode, ordering="-popularity")).json()
                if response.get("fallback"):
                    raise CommandError("Unexpected fallback")
                return response["results"]

            if model != "title":
                if set(original("тест", model)) != live:
                    raise CommandError("Reindex " + model)
            times, results = [], []
            with patch.object(semantic, "rank", lambda q: original(q, model)):
                run("прогрев")
                for group, query, expected in cases:
                    start = perf_counter()
                    hits = run(query)
                    times.append((perf_counter() - start) * 1000)
                    position = next((i for i, row in enumerate(hits[:5], 1)
                                     if row["title"] == expected), 0)
                    results.append((group, position))
            scores = [1/log2(i+1) if i else 0 for _, i in results]
            self.stdout.write(f"{model}/{mode} Recall@5={sum(bool(x) for x in scores)/len(scores):.3f} "
                              f"nDCG@5={sum(scores)/len(scores):.3f} median={median(times):.1f} "
                              f"p95={sorted(times)[ceil(.95*len(times))-1]:.1f}")
            for group in dict.fromkeys(g for g, _ in results):
                self.stdout.write(group + " " + " ".join(str(i) for g, i in results if g == group))
