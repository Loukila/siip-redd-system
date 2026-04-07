from django.urls import path
from . import views

urlpatterns = [
    # ============================
    # PAGES PUBLIQUES
    # ============================

    path("", views.accueil, name="accueil"),
    path("projets/", views.liste_projets, name="liste_projets"),
    path("programme/<int:pk>/", views.detail_programme, name="detail_programme"),
    path("initiative/<int:pk>/", views.detail_initiative, name="detail_initiative"),

    # ============================
    # CARTE PUBLIQUE
    # ============================

    path("carte/", views.carte, name="carte"),
    path("geojson/initiatives/", views.initiatives_geojson, name="initiatives_geojson"),
]