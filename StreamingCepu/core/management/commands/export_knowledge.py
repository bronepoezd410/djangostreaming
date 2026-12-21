import json

from django.core.management.base import BaseCommand

from core.knowledge import DATA, documents


class Command(BaseCommand):
    help = "Export one public Russian corpus as JSON Lines on stdout"

    def add_arguments(self, parser):
        parser.add_argument("corpus", choices=["films", "help"])

    def handle(self, *args, corpus, **options):
        rows = documents() if corpus == "films" else json.loads((DATA / "help.json").read_text(encoding="utf8"))
        for row in rows:
            self.stdout.write(json.dumps(row, ensure_ascii=False))
