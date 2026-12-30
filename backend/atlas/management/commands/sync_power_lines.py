from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from atlas import sources
from atlas.models import PowerLine


class Command(BaseCommand):
    help = "Download high-voltage power lines. Name countries to limit it, e.g. UK AU."

    def add_arguments(self, parser):
        parser.add_argument("countries", nargs="*", type=str.upper, metavar="US|UK|AU")

    def handle(self, *args, **options):
        countries = options["countries"] or ["US", "UK", "AU"]
        if unknown := set(countries) - {"US", "UK", "AU"}:
            raise CommandError(f"Unknown country: {', '.join(sorted(unknown))}")

        failed = []
        for country in countries:
            self.stdout.write(f"{country}: downloading...")
            try:
                rows = (
                    sources.fetch_us_lines() if country == "US"
                    else sources.fetch_osm_lines(country)
                )
            except (sources.SourceError, KeyError, ValueError) as error:
                self.stderr.write(f"{country}: kept the existing lines. {error}")
                failed.append(country)
                continue
            with transaction.atomic():
                PowerLine.objects.filter(country=country).delete()
                PowerLine.objects.bulk_create((PowerLine(**r) for r in rows), batch_size=500)
            self.stdout.write(self.style.SUCCESS(f"{country}: {len(rows)} lines saved"))
        if failed:
            again = " ".join(failed)
            raise CommandError(f"Try again later: python manage.py sync_power_lines {again}")
