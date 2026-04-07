from .models import ContenuSite

def contenu_site(request):
    return {
        "contenu_global": ContenuSite.objects.first()
    }