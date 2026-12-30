from django.db import models


class Country(models.TextChoices):
    US = "US", "United States"
    UK = "UK", "United Kingdom"
    AU = "AU", "Australia"


class DataCenter(models.Model):
    """One data center project. A big campus can have several."""

    class Status(models.TextChoices):
        OPERATING = "operating", "Operating or built"
        CONSTRUCTION = "construction", "Under construction"
        PLANNED = "planned", "Planned"
        STOPPED = "stopped", "Paused or cancelled"

    source_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=300)
    country = models.CharField(max_length=2, choices=Country.choices)
    latitude = models.FloatField()
    longitude = models.FloatField()
    # True when the pin marks a town or county, not the actual site.
    approximate = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices)
    status_detail = models.CharField(max_length=40)
    status_as_of = models.DateField()
    operator = models.CharField(max_length=300, blank=True)
    # Reported figures only. Blank means unknown, not zero.
    power_mw = models.FloatField(null=True, blank=True)
    power_note = models.CharField(max_length=100, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)

    class Meta:
        ordering = ["country", "name"]

    def __str__(self):
        return self.name


class GridRegion(models.Model):
    """A power grid, drawn from whole states or nations, so edges are approximate."""

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    country = models.CharField(max_length=2, choices=Country.choices)
    operators = models.CharField(max_length=300)
    description = models.TextField()
    geometry = models.JSONField()

    class Meta:
        ordering = ["country", "name"]

    def __str__(self):
        return self.name


class PowerLine(models.Model):
    country = models.CharField(max_length=2, choices=Country.choices)
    voltage_kv = models.PositiveIntegerField()
    coordinates = models.JSONField()  # [[longitude, latitude], ...]

    def __str__(self):
        return f"{self.voltage_kv} kV line in {self.country}"


class Regulation(models.Model):
    class Topic(models.TextChoices):
        COST = "cost", "Who pays for power"
        GRID = "grid", "Connecting to the grid"
        PLANNING = "planning", "Planning and pauses"
        ENVIRONMENT = "environment", "Energy, water and climate"
        SECURITY = "security", "Security and resilience"

    class Status(models.TextChoices):
        IN_FORCE = "in_force", "In force"
        PASSED = "passed", "Passed, not yet law"
        PROPOSED = "proposed", "Proposed"
        VOLUNTARY = "voluntary", "Voluntary"
        POLICY = "policy", "Policy, no new legal duties"
        BLOCKED = "blocked", "Vetoed"

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    country = models.CharField(max_length=2, choices=Country.choices)
    # Which part of the country it covers, such as "Texas" or "England".
    applies_to = models.CharField(max_length=100)
    topic = models.CharField(max_length=12, choices=Topic.choices)
    status = models.CharField(max_length=10, choices=Status.choices)
    date = models.CharField(max_length=60)
    summary = models.TextField()
    source_name = models.CharField(max_length=100)
    source_url = models.URLField(max_length=500)
    last_checked = models.DateField()

    class Meta:
        ordering = ["topic", "country", "title"]

    def __str__(self):
        return self.title


class NewsArticle(models.Model):
    url = models.URLField(max_length=1000, unique=True)
    title = models.CharField(max_length=500)
    outlet = models.CharField(max_length=200)
    # Where the outlet is based, which is not always where the protest was.
    outlet_country = models.CharField(max_length=2, choices=Country.choices)
    seen_at = models.DateTimeField()

    class Meta:
        ordering = ["-seen_at"]

    def __str__(self):
        return self.title
