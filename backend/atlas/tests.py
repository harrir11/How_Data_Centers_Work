import json
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from . import sources
from .models import DataCenter, NewsArticle, PowerLine, Regulation


class SourceTests(SimpleTestCase):
    """Replies shaped like the real ones, so no test needs the internet."""

    def test_us_lines_split_multi_part_lines(self):
        lines = sources.parse_us_lines({"features": [
            {"geometry": {"type": "LineString", "coordinates": [[-76.4001, 43.5221], [-76.4002, 43.5222], [-76.5, 43.6]]},
             "properties": {"VOLTAGE": 345}},
            {"geometry": {"type": "MultiLineString", "coordinates": [[[-80, 40], [-81, 41]], [[-82, 42], [-83, 43]]]},
             "properties": {"VOLTAGE": 500.0}},
            {"geometry": None, "properties": {"VOLTAGE": 345}},
        ]})
        self.assertEqual([line["voltage_kv"] for line in lines], [345, 500, 500])
        self.assertEqual(lines[0]["coordinates"], [[-76.4, 43.522], [-76.5, 43.6]])

    def test_osm_lines_use_the_highest_voltage(self):
        lines = sources.parse_osm_lines({"elements": [
            {"tags": {"voltage": "132000;400000"},
             "geometry": [{"lat": 51.5, "lon": -0.1}, {"lat": 51.6, "lon": -0.2}]},
        ]}, "UK")
        self.assertEqual(lines, [
            {"country": "UK", "voltage_kv": 400, "coordinates": [[-0.1, 51.5], [-0.2, 51.6]]},
        ])

    @patch("atlas.sources.fetch_json")
    def test_osm_tries_the_second_server_after_a_partial_reply(self, fetch_json):
        good = {"elements": [{"tags": {"voltage": "275000"},
                              "geometry": [{"lat": 1, "lon": 1}, {"lat": 2, "lon": 2}]}]}
        fetch_json.side_effect = [{"elements": [], "remark": "runtime error: timed out"}, good]
        self.assertEqual(len(sources.fetch_osm_lines("UK")), 1)

    def test_news_keeps_only_on_topic_web_links(self):
        def item(title, url="https://example.com/a"):
            return {"title": title, "url": url, "domain": "example.com", "seendate": "20261229T143000Z"}

        articles = sources.parse_news({"articles": [
            item("Residents  protest data centre plan"),
            item("Football scores"),
            item("Data center protest", "javascript:alert(1)"),
        ]}, "UK")
        self.assertEqual([a["title"] for a in articles], ["Residents protest data centre plan"])

    def test_power_is_left_blank_when_there_are_several_figures(self):
        one = {"unit": "MW", "base": 27, "metric": "critical_it_mw", "stage": "operational"}
        self.assertEqual(sources.read_power(json.dumps([one])), (27.0, "critical IT, operational"))
        self.assertEqual(sources.read_power(json.dumps([one, one])), (None, ""))


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_seed", stdout=StringIO())

    def test_seed_covers_every_country_and_loads_twice_without_duplicates(self):
        before = DataCenter.objects.count()
        call_command("load_seed", stdout=StringIO())
        self.assertEqual(DataCenter.objects.count(), before)
        for country in ["US", "UK", "AU"]:
            self.assertTrue(DataCenter.objects.filter(country=country, status="planned").exists())
            self.assertTrue(Regulation.objects.filter(country=country).exists())

    def test_map_endpoints_return_geojson(self):
        PowerLine.objects.create(country="UK", voltage_kv=400, coordinates=[[0, 51], [1, 52]])
        for name in ["data-centers", "grids", "power-lines"]:
            body = self.client.get(f"/api/{name}/").json()
            self.assertEqual(body["type"], "FeatureCollection")
            self.assertTrue(body["features"], name)

    def test_news_is_newest_first(self):
        now = timezone.now()
        for title, age in [("Old", 2), ("New", 0)]:
            NewsArticle.objects.create(url=f"https://example.com/{title}", title=title, outlet="example.com",
                                       outlet_country="US", seen_at=now - timedelta(days=age))
        titles = [a["title"] for a in self.client.get("/api/news/").json()["articles"]]
        self.assertEqual(titles, ["New", "Old"])

    @patch("atlas.sources.fetch", side_effect=sources.SourceError("offline"))
    def test_failed_sync_keeps_existing_data(self, _fetch):
        before = DataCenter.objects.count()
        with self.assertRaises(CommandError):
            call_command("sync_data_centers")
        self.assertEqual(DataCenter.objects.count(), before)


class PageTests(TestCase):
    def test_home_has_a_place_for_react(self):
        page = self.client.get("/")
        self.assertContains(page, 'id="root"')
        self.assertContains(page, "src/main.tsx")

    def test_sources_page_shares_styles_but_loads_no_react(self):
        call_command("load_seed", stdout=StringIO())
        page = self.client.get("/sources/")
        self.assertContains(page, "src/sass/styles.scss")
        self.assertNotContains(page, "src/main.tsx")
        self.assertContains(page, DataCenter.objects.filter(country="US").count())
