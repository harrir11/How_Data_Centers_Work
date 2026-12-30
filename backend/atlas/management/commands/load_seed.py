import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from atlas.models import DataCenter, GridRegion, Regulation

SEED_DIR = Path(__file__).resolve().parents[2] / "seed"


class Command(BaseCommand):
    help = "Fill the database from the files in atlas/seed. Works offline."

    @transaction.atomic
    def handle(self, *args, **options):
        for model, key, filename in [
            (DataCenter, "source_id", "data_centers.json"),
            (GridRegion, "slug", "grid_regions.json"),
            (Regulation, "slug", "regulations.json"),
        ]:
            rows = json.loads((SEED_DIR / filename).read_text(encoding="utf-8"))
            for row in rows:
                values = {k: v for k, v in row.items() if k != key}
                model.objects.update_or_create(**{key: row[key]}, defaults=values)
            self.stdout.write(f"{filename}: {len(rows)} loaded")
