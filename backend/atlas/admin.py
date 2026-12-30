from django.contrib import admin

from .models import DataCenter, GridRegion, NewsArticle, PowerLine, Regulation


@admin.register(DataCenter)
class DataCenterAdmin(admin.ModelAdmin):
    list_display = ["name", "country", "status", "power_mw", "status_as_of"]
    list_filter = ["country", "status", "approximate"]
    search_fields = ["name", "operator"]


@admin.register(Regulation)
class RegulationAdmin(admin.ModelAdmin):
    list_display = ["title", "country", "applies_to", "topic", "status", "last_checked"]
    list_filter = ["country", "topic", "status"]
    search_fields = ["title", "summary"]


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = ["title", "outlet", "outlet_country", "seen_at"]
    list_filter = ["outlet_country"]
    search_fields = ["title"]


admin.site.register(GridRegion)
admin.site.register(PowerLine)
