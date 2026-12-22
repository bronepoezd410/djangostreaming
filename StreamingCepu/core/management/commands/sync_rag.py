from django.core.management.base import BaseCommand, CommandError

from core.rag import CORPORA, RetrievalUnavailable, context


class Command(BaseCommand):
    help = "Refresh public RAG corpora without submitting a user query"

    def handle(self, *args, **options):
        for corpus in CORPORA:
            try:
                result = context(corpus)
            except RetrievalUnavailable as exc:
                raise CommandError("Check rag service and local E5 files") from exc
            self.stdout.write(f"{corpus}: {result['indexed']} indexed, {result['updated']} updated")
