from time import perf_counter

from django.core.management.base import BaseCommand, CommandError

from core.knowledge import documents
from core.semantic import build


class Command(BaseCommand):
    help = "Rebuild local film vectors from the public corpus"

    def add_arguments(self, parser):
        parser.add_argument("--model", default="e5", choices=["e5", "mini"])

    def handle(self, *args, model, **options):
        start = perf_counter()
        rows = list(documents())
        if not rows:
            raise CommandError("Import the catalog first")
        shape = build(model, rows)
        self.stdout.write(f"{model}: {shape} in {perf_counter()-start:.2f}s")
