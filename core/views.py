from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.core.serializers import serialize
from .models import Programme, Initiative


# ============================================================
# PAGES PUBLIQUES
# ============================================================

def accueil(request):
    return render(request, "public/accueil.html")


def liste_projets(request):

    programmes = Programme.objects.all()
    initiatives = Initiative.objects.all()

    return render(request, "public/registre.html", {
        "programmes": programmes,
        "initiatives": initiatives,
    })


def detail_programme(request, pk):
    programme = get_object_or_404(Programme, pk=pk)
    return render(request, "public/detail_programme.html", {
        "programme": programme
    })


def detail_initiative(request, pk):
    initiative = get_object_or_404(Initiative, pk=pk)
    return render(request, "public/detail_initiative.html", {
        "initiative": initiative
    })


# ============================================================
# CARTE PUBLIQUE
# ============================================================

def carte(request):
    return render(request, "public/carte.html")


def initiatives_geojson(request):
    """
    Retourne les initiatives avec géométrie
    au format GeoJSON pour Leaflet
    """

    queryset = Initiative.objects.exclude(geom=None)

    data = serialize(
        "geojson",
        queryset,
        geometry_field="geom",
        fields=("code", "nom", "statut", "surface_ha"),
    )

    return JsonResponse(data, safe=False)