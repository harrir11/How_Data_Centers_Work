from django.db.models import Count, Min
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import Country, DataCenter, GridRegion, NewsArticle, PowerLine, Regulation


@require_GET
def home(request):
    """The page React fills in."""
    return render(request, "atlas/home.html")


@require_GET
def sources(request):
    """A plain Django page with no React, sharing the same styles."""
    counts = dict(DataCenter.objects.order_by().values_list("country").annotate(Count("id")))
    return render(request, "atlas/sources.html", {
        "counts": [(country.label, counts.get(country.value, 0)) for country in Country],
        "rules_checked": Regulation.objects.aggregate(oldest=Min("last_checked"))["oldest"],
    })


def feature(geometry_type, coordinates, properties):
    return {
        "type": "Feature",
        "geometry": {"type": geometry_type, "coordinates": coordinates},
        "properties": properties,
    }


def feature_collection(features):
    """GeoJSON, the format the map reads."""
    return JsonResponse({"type": "FeatureCollection", "features": features})


@require_GET
def data_centers(request):
    return feature_collection([
        feature("Point", [dc.longitude, dc.latitude], {
            "id": dc.pk,
            "name": dc.name,
            "country": dc.country,
            "approximate": dc.approximate,
            "status": dc.status,
            "statusDetail": dc.status_detail,
            "statusAsOf": dc.status_as_of.isoformat(),
            "operator": dc.operator,
            "powerMw": dc.power_mw,
            "powerNote": dc.power_note,
            "sourceUrl": dc.source_url,
        })
        for dc in DataCenter.objects.all()
    ])


@require_GET
def grids(request):
    return feature_collection([
        feature(grid.geometry["type"], grid.geometry["coordinates"], {
            "slug": grid.slug,
            "name": grid.name,
            "country": grid.country,
            "operators": grid.operators,
            "description": grid.description,
        })
        for grid in GridRegion.objects.all()
    ])


@require_GET
def power_lines(request):
    lines = PowerLine.objects.values_list("country", "voltage_kv", "coordinates")
    return feature_collection([
        feature("LineString", coordinates, {"country": country, "voltageKv": kv})
        for country, kv, coordinates in lines
    ])


@require_GET
def regulations(request):
    return JsonResponse({"regulations": [
        {
            "slug": reg.slug,
            "title": reg.title,
            "country": reg.country,
            "appliesTo": reg.applies_to,
            "topic": reg.topic,
            "status": reg.status,
            "statusLabel": reg.get_status_display(),
            "date": reg.date,
            "summary": reg.summary,
            "sourceName": reg.source_name,
            "sourceUrl": reg.source_url,
            "lastChecked": reg.last_checked.isoformat(),
        }
        for reg in Regulation.objects.all()
    ]})


@require_GET
def news(request):
    return JsonResponse({"articles": [
        {
            "url": article.url,
            "title": article.title,
            "outlet": article.outlet,
            "outletCountry": article.outlet_country,
            "seenAt": article.seen_at.isoformat(),
        }
        for article in NewsArticle.objects.all()[:60]
    ]})
