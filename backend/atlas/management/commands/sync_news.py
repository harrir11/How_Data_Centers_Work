from django.core.management.base import BaseCommand, CommandError

from atlas import sources
from atlas.models import NewsArticle


class Command(BaseCommand):
    help = "Add recent headlines about data center protests from GDELT."

    def handle(self, *args, **options):
        self.stdout.write("GDELT asks for slow requests, so this takes a minute or more.")
        failed = []
        for country in sources.GDELT_COUNTRIES:
            try:
                rows = sources.fetch_news(country)
            except (sources.SourceError, KeyError, ValueError) as error:
                self.stderr.write(f"{country}: {error}")
                failed.append(country)
                continue
            added = 0
            for row in rows:
                _, created = NewsArticle.objects.get_or_create(
                    url=row["url"], defaults={k: v for k, v in row.items() if k != "url"}
                )
                added += created
            self.stdout.write(self.style.SUCCESS(f"{country}: {added} new articles"))
        if failed:
            raise CommandError(f"No update for {', '.join(failed)}. Try again in a few minutes.")
