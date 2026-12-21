from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor

from core.models import Film, Genre


class Command(BaseCommand):
    help = "Load demo data only when both catalog tables are empty."

    @transaction.atomic
    def handle(self, *args, **options):
        migrations = MigrationExecutor(connection)
        if migrations.migration_plan(migrations.loader.graph.leaf_nodes()):
            raise CommandError("Finish migrations before loading the catalog.")
        if Film.objects.exists() or Genre.objects.exists():
            self.stdout.write("Existing catalog preserved.")
            return
        call_command("loaddata", "catalog.json", stdout=self.stdout)
