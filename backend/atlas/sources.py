"""Reads each outside data source. No database code here, so it is easy to test."""

import csv
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Overpass turns away requests that don't say who they are.
USER_AGENT = "How_Data_Centers_Work/0.1 (https://github.com/harrir11/How_Data_Centers_Work)"


class SourceError(Exception):
    """A source could not be reached or sent something unexpected."""


def fetch(url, form=None, timeout=120):
    data = urllib.parse.urlencode(form).encode() if form else None
    request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, ConnectionError, UnicodeDecodeError) as error:
        host = urllib.parse.urlsplit(url).hostname
        raise SourceError(f"{host}: {error}") from error


def fetch_json(url, form=None):
    text = fetch(url, form)
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        # Overpass and GDELT send plain text when they are busy.
        raise SourceError(f"Expected JSON but got: {text.strip()[:120]}") from error


def web_url(value):
    """Keep only http(s) links, since these end up in the page as <a href>."""
    return value if value.startswith(("https://", "http://")) else ""


# --- Data centers: Data Center Atlas -----------------------------------------

DATA_CENTERS_URL = "https://kiankyars.github.io/datacenter-atlas/downloads/latest/projects.csv"

COUNTRY_CODES = {"United States": "US", "United Kingdom": "UK", "Australia": "AU"}

STATUS_GROUPS = {
    "operating": {"operational", "partially_operational", "completed"},
    "construction": {
        "under_construction", "site_preparation", "clearing", "civil_works",
        "foundations", "shell", "mep_electrical", "commissioning", "expansion",
    },
    "planned": {"announced", "proposed", "permitted"},
    "stopped": {"paused", "cancelled"},
}
STATUS_LOOKUP = {raw: group for group, raws in STATUS_GROUPS.items() for raw in raws}

APPROXIMATE_SCOPES = {
    "locality_context", "admin1_context", "admin2_context", "approximate_site_locator",
}


def parse_data_centers(csv_text):
    csv.field_size_limit(10_000_000)  # some columns hold long JSON
    rows = []
    for row in csv.DictReader(io.StringIO(csv_text)):
        country = COUNTRY_CODES.get(row["country"])
        status = STATUS_LOOKUP.get(row["last_observed_physical_status"])
        if not country or not status:
            continue
        power_mw, power_note = read_power(row["power_observations_json"])
        rows.append({
            "source_id": row["project_id"],
            "name": row["name"][:300],
            "country": country,
            "latitude": round(float(row["latitude"]), 5),
            "longitude": round(float(row["longitude"]), 5),
            "approximate": row["geometry_use_scope"] in APPROXIMATE_SCOPES,
            "status": status,
            "status_detail": row["last_observed_physical_status"].replace("_", " "),
            "status_as_of": row["status_as_of"][:10],
            "operator": (row["operator"] or row["owner"])[:300],
            "power_mw": power_mw,
            "power_note": power_note,
            "source_url": web_url(row["status_source_url"]),
        })
    return rows


def read_power(raw):
    """Use a figure only when there is exactly one, since they measure different things."""
    observations = [o for o in json.loads(raw or "[]") if o.get("unit") == "MW" and o.get("base")]
    if len(observations) != 1:
        return None, ""
    power = observations[0]
    metric = power["metric"].removesuffix("_mw").replace("_", " ").replace(" it", " IT")
    return float(power["base"]), f"{metric}, {power['stage'].replace('_', ' ')}"[:100]


# --- Power lines: HIFLD (US), OpenStreetMap (UK and Australia) ----------------

US_LINES_URL = (
    "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
    "US_Electric_Power_Transmission_Lines/FeatureServer/0/query"
)
US_PAGE_SIZE = 1000

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
OVERPASS_QUERY = """
[out:json][timeout:180];
area["ISO3166-1"="{iso}"][admin_level=2]->.country;
way[power=line][voltage~"{voltages}"](area.country);
out tags geom;
"""
# Each country's long-distance lines, in volts.
OVERPASS_AREAS = {
    "UK": ("GB", "400000|275000"),
    "AU": ("AU", "500000|330000|275000|220000"),
}


def simplify(points):
    """Round to about 100 m and drop repeats, which keeps the map fast."""
    result = []
    for lon, lat in points:
        point = [round(lon, 3), round(lat, 3)]
        if not result or result[-1] != point:
            result.append(point)
    return result


def parse_us_lines(page):
    lines = []
    for item in page["features"]:
        geometry = item["geometry"]
        if not geometry:
            continue
        parts = geometry["coordinates"]
        if geometry["type"] == "LineString":
            parts = [parts]
        for part in parts:
            points = simplify(point[:2] for point in part)
            if len(points) > 1:
                lines.append({
                    "country": "US",
                    "voltage_kv": round(item["properties"]["VOLTAGE"]),
                    "coordinates": points,
                })
    return lines


def fetch_us_lines():
    lines, offset = [], 0
    while True:
        query = urllib.parse.urlencode({
            "where": "VOLTAGE>=345",
            "outFields": "VOLTAGE",
            "outSR": 4326,
            "maxAllowableOffset": 0.005,
            "orderByFields": "OBJECTID_1",
            "resultOffset": offset,
            "resultRecordCount": US_PAGE_SIZE,
            "f": "geojson",
        })
        page = fetch_json(f"{US_LINES_URL}?{query}")
        if "features" not in page:
            raise SourceError(f"US power lines: {page.get('error', 'unexpected reply')}")
        if not page["features"]:
            return lines
        lines += parse_us_lines(page)
        offset += len(page["features"])


def parse_osm_lines(reply, country):
    lines = []
    for way in reply["elements"]:
        # One tower can carry several voltages, written "400000;132000".
        volts = [int(v) for v in re.findall(r"\d+", way["tags"]["voltage"])]
        points = simplify((p["lon"], p["lat"]) for p in way["geometry"] if p)
        if volts and len(points) > 1:
            lines.append({
                "country": country,
                "voltage_kv": max(volts) // 1000,
                "coordinates": points,
            })
    return lines


def fetch_osm_lines(country):
    iso, voltages = OVERPASS_AREAS[country]
    query = OVERPASS_QUERY.format(iso=iso, voltages=voltages)
    errors = []
    for url in OVERPASS_URLS:
        try:
            reply = fetch_json(url, form={"data": query})
        except SourceError as error:
            errors.append(str(error))
            continue
        # A timed-out query still returns JSON, with a "remark" and partial data.
        if reply.get("remark") or not reply.get("elements"):
            errors.append(reply.get("remark", "no lines returned"))
            continue
        return parse_osm_lines(reply, country)
    raise SourceError("; ".join(errors))


# --- Protest news: GDELT ------------------------------------------------------

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_COUNTRIES = {"US": "US", "UK": "UK", "AU": "AS"}  # GDELT calls Australia "AS"
GDELT_WAITS = [10, 30, 60]  # seconds; it allows one request every 5 seconds at most
NEWS_QUERY = (
    '("data center" OR "data centre" OR "data centers" OR "data centres") '
    "(protest OR protests OR protesters OR rally OR opposition) "
    "sourcecountry:{code} sourcelang:english"
)


def parse_news(reply, country):
    articles = []
    for item in reply.get("articles", []):
        title = re.sub(r"\s+", " ", item["title"]).strip()
        url = web_url(item["url"])
        # GDELT searches the whole page, so check that the headline is on topic.
        if not url or len(url) > 1000 or not re.search(r"data\s?cent(er|re)", title, re.I):
            continue
        seen_at = datetime.strptime(item["seendate"], "%Y%m%dT%H%M%SZ")
        articles.append({
            "url": url,
            "title": title[:500],
            "outlet": item["domain"][:200],
            "outlet_country": country,
            "seen_at": seen_at.replace(tzinfo=timezone.utc),
        })
    return articles


def fetch_news(country):
    query = urllib.parse.urlencode({
        "query": NEWS_QUERY.format(code=GDELT_COUNTRIES[country]),
        "mode": "artlist",
        "maxrecords": 100,
        "timespan": "1month",
        "sort": "datedesc",
        "format": "json",
    })
    for wait in GDELT_WAITS:
        time.sleep(wait)
        try:
            return parse_news(fetch_json(f"{GDELT_URL}?{query}"), country)
        except SourceError as error:
            last_error = error
    raise last_error
