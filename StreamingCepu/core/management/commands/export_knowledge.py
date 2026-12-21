import json

from django.core.management.base import BaseCommand

from core.knowledge import DATA, documents, guides_for


class Command(BaseCommand):
    help = "Export one public Russian corpus as JSON Lines on stdout"

    def add_arguments(self, parser):
        parser.add_argument("corpus", choices=["films", "help", "guides"])

    def handle(self, *args, corpus, **options):
        if corpus == "guides":
            rows = guides_for()
        elif corpus == "films":
            rows = documents()
        else:
            rows = json.loads((DATA / "help.json").read_text(encoding="utf8"))
        for row in rows:
            self.stdout.write(json.dumps(row, ensure_ascii=False))
