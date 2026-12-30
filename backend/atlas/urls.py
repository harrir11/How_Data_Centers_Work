from django.urls import path

from . import views

urlpatterns = [
    path("data-centers/", views.data_centers),
    path("grids/", views.grids),
    path("power-lines/", views.power_lines),
    path("regulations/", views.regulations),
    path("news/", views.news),
]
