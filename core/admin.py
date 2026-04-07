from django.contrib import admin, messages
from django.contrib.gis.admin import GISModelAdmin
from django.urls import path, reverse
from django.shortcuts import render
from django.utils.safestring import mark_safe

from .models import (
    Programme,
    Initiative,
    Periode,
    Contrat,
    DistributionBenefice,
    StatutInitiative,
    ContenuSite,
    Document,
    Sauvegarde,
    detecter_overlaps,
    importer_geometrie_depuis_fichier,
)

from django.contrib.gis.geos import MultiPolygon


# ============================================================
# VIEW OVERLAP GLOBAL
# ============================================================

def overlap_view(request):

    results = []

    programmes = Programme.objects.all()
    initiatives = Initiative.objects.all()

    for p in programmes:
        overlaps = detecter_overlaps(p)
        for o in overlaps:

            target_obj = (
                Programme.objects.filter(code=o["code"]).first()
                if o["type"] == "programme"
                else Initiative.objects.filter(code=o["code"]).first()
            )

            link = ""
            if target_obj:
                link = f"/admin/core/{o['type']}/{target_obj.id}/change/"

            results.append({
                "source": f"Programme {p.code}",
                "target": f"{o['type'].capitalize()} {o['code']}",
                "percent": o["percent"],
                "link": link
            })

    for i in initiatives:
        overlaps = detecter_overlaps(i)
        for o in overlaps:

            target_obj = (
                Programme.objects.filter(code=o["code"]).first()
                if o["type"] == "programme"
                else Initiative.objects.filter(code=o["code"]).first()
            )

            link = ""
            if target_obj:
                link = f"/admin/core/{o['type']}/{target_obj.id}/change/"

            results.append({
                "source": f"Initiative {i.code}",
                "target": f"{o['type'].capitalize()} {o['code']}",
                "percent": o["percent"],
                "link": link
            })

    if not results:
        messages.success(request, "✅ Aucun overlap détecté.")

    return render(request, "admin/overlap_results.html", {"results": results})


# ============================================================
# VIEW OVERLAP CIBLE (NOUVEAU)
# ============================================================

def overlap_single_view(request, model_name, object_id):

    obj = Programme.objects.get(id=object_id) if model_name == "programme" else Initiative.objects.get(id=object_id)

    overlaps = detecter_overlaps(obj)
    results = []

    for o in overlaps:

        target_obj = (
            Programme.objects.filter(code=o["code"]).first()
            if o["type"] == "programme"
            else Initiative.objects.filter(code=o["code"]).first()
        )

        link = ""
        if target_obj:
            link = f"/admin/core/{o['type']}/{target_obj.id}/change/"

        results.append({
            "source": f"{model_name.capitalize()} {getattr(obj, 'code', obj.id)}",
            "target": f"{o['type'].capitalize()} {o['code']}",
            "percent": o["percent"],
            "link": link
        })

    if not results:
        messages.success(request, "✅ Aucun overlap détecté.")

    return render(request, "admin/overlap_results.html", {"results": results})


# ============================================================
# MIXIN
# ============================================================

class OverlapAdminMixin:

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("check-overlaps/", self.admin_site.admin_view(overlap_view), name="check_overlaps"),
            path(
                "check-overlaps/<str:model_name>/<int:object_id>/",
                self.admin_site.admin_view(overlap_single_view),
                name="check_overlaps_single"
            ),
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["overlap_button"] = True
        return super().changelist_view(request, extra_context=extra_context)

    def response_add(self, request, obj, post_url_continue=None):

        url = reverse("admin:check_overlaps_single", args=[obj._meta.model_name, obj.id])
        label = getattr(obj, "code", None) or getattr(obj, "nom", "Objet")

        messages.success(
            request,
            mark_safe(
                f"✅ {obj._meta.verbose_name.capitalize()} {label} enregistré avec succès. "
                f"<a class='button' href='{url}'>🔍 Vérifier les overlaps</a>"
            )
        )

        from django.http import HttpResponseRedirect
        return HttpResponseRedirect(
            reverse(f"admin:{obj._meta.app_label}_{obj._meta.model_name}_changelist")
        )

    def response_change(self, request, obj):

        url = reverse("admin:check_overlaps_single", args=[obj._meta.model_name, obj.id])
        label = getattr(obj, "code", None) or getattr(obj, "nom", "Objet")

        messages.success(
            request,
            mark_safe(
                f"✅ {obj._meta.verbose_name.capitalize()} {label} modifié avec succès. "
                f"<a class='button' href='{url}'>🔍 Vérifier les overlaps</a>"
            )
        )

        from django.http import HttpResponseRedirect
        return HttpResponseRedirect(
            reverse(f"admin:{obj._meta.app_label}_{obj._meta.model_name}_changelist")
        )


# ============================================================
# INLINES
# ============================================================

class PeriodeInline(admin.TabularInline):
    model = Periode
    extra = 1


class ContratInline(admin.TabularInline):
    model = Contrat
    extra = 1


class DistributionInline(admin.TabularInline):
    model = DistributionBenefice
    extra = 1


class StatutInline(admin.TabularInline):
    model = StatutInitiative
    extra = 0


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 1


class SauvegardeInline(admin.TabularInline):
    model = Sauvegarde
    extra = 1


# ============================================================
# PROGRAMME
# ============================================================

@admin.register(Programme)
class ProgrammeAdmin(OverlapAdminMixin, GISModelAdmin):

    list_display = (
        "code",
        "nom",
        "standard_carbone",
        "date_debut_credit",
        "date_fin_credit",
        "surface_ha",
    )

    readonly_fields = ("code", "surface_ha")

    inlines = [
        PeriodeInline,
        ContratInline,
        DistributionInline,
        DocumentInline,
    ]



    class Media:
        css = {
            "all": ("admin/css/admin_custom.css",)
        }


# ============================================================
# INITIATIVE
# ============================================================

@admin.register(Initiative)
class InitiativeAdmin(OverlapAdminMixin, GISModelAdmin):

    list_display = (
        "code",
        "nom",
        "type_structure",
        "type_activite",
        "statut",
        "programme",
        "surface_ha",
    )

    readonly_fields = ("surface_ha",)

    inlines = [
        PeriodeInline,
        ContratInline,
        DistributionInline,
        StatutInline,
        DocumentInline,
        SauvegardeInline,
    ]


    def get_readonly_fields(self, request, obj=None):

        base = ("surface_ha",)

        if obj and obj.type_structure == "INTEGREE":
            return base + (
                "standard_carbone",
                "methodologie_1",
                "methodologie_2",
                "methodologie_3",
                "date_debut_credit",
                "date_fin_credit",
                "entite_detentrice_titre",
                "volume_objectif_total",
            )

        return base

    def get_inline_instances(self, request, obj=None):

        inline_instances = []

        for inline_class in self.inlines:

            if obj and obj.type_structure == "INTEGREE":
                if inline_class in [PeriodeInline, ContratInline]:
                    continue

            inline_instances.append(inline_class(self.model, self.admin_site))

        return inline_instances
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        class CustomForm(form):
            def clean(self_inner):
                cleaned_data = super().clean()

                type_structure = cleaned_data.get("type_structure")
                programme = cleaned_data.get("programme")

                # 🔥 HORS → on supprime programme
                if type_structure == "HORS":
                    cleaned_data["programme"] = None

                # 🔥 INTEGREE → programme obligatoire
                if type_structure == "INTEGREE" and not programme:
                    from django.core.exceptions import ValidationError
                    raise ValidationError(
                        "Une initiative intégrée doit appartenir à un programme."
                    )

                return cleaned_data

        return CustomForm
    class Media:
        js = ("admin/js/initiative_lock.js",)
        css = {
            "all": ("admin/css/admin_custom.css",)
        }


# ============================================================
# AUTRES
# ============================================================

@admin.register(ContenuSite)
class ContenuSiteAdmin(admin.ModelAdmin):
    pass


@admin.register(Periode)
class PeriodeAdmin(admin.ModelAdmin):
    pass


@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):
    pass


@admin.register(DistributionBenefice)
class DistributionBeneficeAdmin(admin.ModelAdmin):
    pass


@admin.register(StatutInitiative)
class StatutInitiativeAdmin(admin.ModelAdmin):
    pass


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    pass


@admin.register(Sauvegarde)
class SauvegardeAdmin(admin.ModelAdmin):
    pass