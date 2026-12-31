from django.contrib import admin
from django.urls import include, path

from atlas import views

urlpatterns = [
    path("", views.home, name="home"),
    path("sources/", views.sources, name="sources"),
    path("admin/", admin.site.urls),
    path("api/", include("atlas.urls")),
]
