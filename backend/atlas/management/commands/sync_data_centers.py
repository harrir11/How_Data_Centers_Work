from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from atlas import sources
from atlas.models import DataCenter


class Command(BaseCommand):
    help = "Replace the data centers with the latest Data Center Atlas release."

    def handle(self, *args, **options):
        try:
            rows = sources.parse_data_centers(sources.fetch(sources.DATA_CENTERS_URL))
        except (sources.SourceError, KeyError, ValueError) as error:
            raise CommandError(f"Kept the existing data. {error!r}") from error
        if not rows:
            raise CommandError("Kept the existing data. The download had no matching rows.")
        with transaction.atomic():
            DataCenter.objects.all().delete()
            DataCenter.objects.bulk_create(DataCenter(**row) for row in rows)
        self.stdout.write(self.style.SUCCESS(f"{len(rows)} data centers saved"))
