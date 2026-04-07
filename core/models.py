from django.contrib.gis.db import models
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import connection

import os
import zipfile
from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.contrib.gis.gdal import DataSource


# ============================================================
# IMPORT GEOMETRIE
# ============================================================

def importer_geometrie_depuis_fichier(fichier_path):

    extension = os.path.splitext(fichier_path)[1].lower()
    geoms = []

    try:

        if extension == ".geojson":
            import json
            with open(fichier_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if data.get("type") == "FeatureCollection":
                for feature in data.get("features", []):
                    if feature.get("geometry"):
                        geoms.append(GEOSGeometry(json.dumps(feature["geometry"])))

            elif data.get("type") in ["Polygon", "MultiPolygon"]:
                geoms.append(GEOSGeometry(json.dumps(data)))

        elif extension == ".kml":
            ds = DataSource(fichier_path)
            for layer in ds:
                for feature in layer:
                    if feature.geom:
                        geoms.append(GEOSGeometry(feature.geom.wkt))

        elif extension == ".zip":
            extract_path = fichier_path.replace(".zip", "")
            with zipfile.ZipFile(fichier_path, "r") as zip_ref:
                zip_ref.extractall(extract_path)

            for file in os.listdir(extract_path):
                if file.lower().endswith(".shp"):
                    shp_path = os.path.join(extract_path, file)
                    ds = DataSource(shp_path)
                    for layer in ds:
                        for feature in layer:
                            if feature.geom:
                                geoms.append(GEOSGeometry(feature.geom.wkt))
                    break

    except Exception:
        return None

    if not geoms:
        return None

    geom_finale = geoms[0]
    for g in geoms[1:]:
        geom_finale = geom_finale.union(g)

    if geom_finale.geom_type == "Polygon":
        geom_finale = MultiPolygon([geom_finale])
    elif geom_finale.geom_type != "MultiPolygon":
        return None

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT ST_AsText(ST_Force2D(ST_GeomFromText(%s, 4326)))",
            [geom_finale.wkt],
        )
        row = cursor.fetchone()

    if row and row[0]:
        geom_finale = GEOSGeometry(row[0], srid=4326)

    if not geom_finale.valid:
        geom_finale = geom_finale.buffer(0)

    return geom_finale


# ============================================================
# STATUT
# ============================================================

STATUT_CHOICES = [
    ("EN_INSTRUCTION", "En instruction"),
    ("NOL_OBTENU", "NOL obtenu"),
    ("HOMOLOGUE", "Homologué"),
    ("EN_MISE_EN_OEUVRE", "En cours de mise en œuvre"),
    ("SUSPENDU", "Suspendu"),
    ("TERMINE", "Terminé"),
]


# ============================================================
# PROGRAMME
# ============================================================

class Programme(models.Model):
    
    code = models.CharField(max_length=10, unique=True, blank=True)
    nom = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    standard_carbone = models.CharField(max_length=255)
    methodologie_1 = models.CharField(max_length=255)
    methodologie_2 = models.CharField(max_length=255, blank=True, null=True)
    methodologie_3 = models.CharField(max_length=255, blank=True, null=True)

    entite_detentrice_titre = models.CharField(max_length=255)
    date_debut_credit = models.DateField()
    date_fin_credit = models.DateField()
    volume_objectif_total = models.FloatField()

    fichier_geometrie = models.FileField(
        upload_to="geometries/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["kml", "geojson", "zip"])]
    )

    geom = models.MultiPolygonField(srid=4326, null=True, blank=True)
    surface_ha = models.FloatField(null=True, blank=True, editable=False)

    date_creation = models.DateTimeField(auto_now_add=True)

    def clean(self):
        # ✅ ON GARDE UNIQUEMENT VALIDATION STRUCTURE
        if not self.geom:
            return

    def save(self, *args, **kwargs):

        # 🔥 1. Génération du code AVANT save
        if not self.code:
            existing_codes = Programme.objects.values_list("code", flat=True)
            numbers = []

            for code in existing_codes:
                if code and code.startswith("P"):
                    try:
                        numbers.append(int(code[1:]))
                    except:
                        pass

            n = 1
            while n in numbers:
                n += 1

            self.code = f"P{n}"

        # 🔥 2. Sauvegarde initiale
        super().save(*args, **kwargs)

        # 🔥 3. Import géométrie APRÈS save
        if self.fichier_geometrie:

            geom_importee = importer_geometrie_depuis_fichier(
                self.fichier_geometrie.path
            )

            if geom_importee:
                self.geom = geom_importee

                # 🔥 4. Calcul surface
                geom_proj = self.geom.transform(3857, clone=True)
                surface = geom_proj.area / 10000
                self.surface_ha = surface

                super().save(update_fields=["geom", "surface_ha"])

        # 🔥 sécurité surface si déjà présente
        elif self.geom:
            geom_proj = self.geom.transform(3857, clone=True)
            surface = geom_proj.area / 10000

            if self.surface_ha != surface:
                self.surface_ha = surface
                super().save(update_fields=["surface_ha"])
    def __str__(self):
        return f"{self.code} - {self.nom}"
    
# ============================================================
# INITIATIVE
# ============================================================

class Initiative(models.Model):

    TYPE_STRUCTURE_CHOICES = [
        ("INTEGREE", "Initiative intégrée"),
        ("IMBRIQUEE", "Initiative imbriquée"),
        ("HORS", "Initiative hors programme"),
    ]

    TYPE_ACTIVITE_CHOICES = [
        ("REDD+", "REDD+"),
        ("ARR", "ARR"),
    ]

    code = models.CharField(max_length=10, unique=True)
    nom = models.CharField(max_length=255)

    programme = models.ForeignKey(
        Programme,
        related_name="initiatives",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    type_structure = models.CharField(max_length=20, choices=TYPE_STRUCTURE_CHOICES)
    type_activite = models.CharField(max_length=10, choices=TYPE_ACTIVITE_CHOICES)

    statut = models.CharField(max_length=30, choices=STATUT_CHOICES, default="EN_INSTRUCTION")
    promoteur = models.CharField(max_length=255)

    standard_carbone = models.CharField(max_length=255)
    methodologie_1 = models.CharField(max_length=255)
    methodologie_2 = models.CharField(max_length=255, blank=True, null=True)
    methodologie_3 = models.CharField(max_length=255, blank=True, null=True)

    entite_detentrice_titre = models.CharField(max_length=255)
    date_debut_credit = models.DateField()
    date_fin_credit = models.DateField()
    volume_objectif_total = models.FloatField()

    fichier_geometrie = models.FileField(
        upload_to="geometries/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["kml", "geojson", "zip"])]
    )

    geom = models.MultiPolygonField(srid=4326, null=True, blank=True)
    surface_ha = models.FloatField(null=True, blank=True, editable=False)

    date_creation = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if not self.geom:
            return

    def save(self, *args, **kwargs):

        super().save(*args, **kwargs)

        if self.fichier_geometrie:

            geom_importee = importer_geometrie_depuis_fichier(
                self.fichier_geometrie.path
            )

            if geom_importee:
                self.geom = geom_importee

                geom_proj = self.geom.transform(3857, clone=True)
                surface = geom_proj.area / 10000
                self.surface_ha = surface

                super().save(update_fields=["geom", "surface_ha"])


# ============================================================
# DETECTION OVERLAP (NOUVEAU)
# ============================================================

def detecter_overlaps(instance):

    results = []

    if not instance.geom:
        return results

    from .models import Programme, Initiative

    if isinstance(instance, Programme):

        autres = Programme.objects.exclude(pk=instance.pk).filter(
            geom__intersects=instance.geom
        )

        for p in autres:
            intersection = instance.geom.intersection(p.geom)
            total = instance.geom.transform(3857, clone=True).area
            inter = intersection.transform(3857, clone=True).area

            results.append({
                "type": "programme",
                "code": p.code,
                "nom": p.nom,
                "percent": round((inter / total) * 100, 2)
            })

    if isinstance(instance, Initiative):

        autres = Initiative.objects.exclude(pk=instance.pk).filter(
            geom__intersects=instance.geom
        )

        for i in autres:
            intersection = instance.geom.intersection(i.geom)
            total = instance.geom.transform(3857, clone=True).area
            inter = intersection.transform(3857, clone=True).area

            results.append({
                "type": "initiative",
                "code": i.code,
                "nom": i.nom,
                "percent": round((inter / total) * 100, 2)
            })

    return results
    # ============================================================
# PERIODE
# ============================================================

class Periode(models.Model):

    programme = models.ForeignKey(
        Programme,
        related_name="periodes",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    initiative = models.ForeignKey(
        Initiative,
        related_name="periodes",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    annee_debut = models.IntegerField()
    annee_fin = models.IntegerField()
    volume_estime = models.FloatField()

    def __str__(self):
        return f"{self.annee_debut}-{self.annee_fin}"


# ============================================================
# CONTRAT
# ============================================================

class Contrat(models.Model):

    programme = models.ForeignKey(
        Programme,
        related_name="contrats",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    initiative = models.ForeignKey(
        Initiative,
        related_name="contrats",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    acheteur = models.CharField(max_length=255)
    volume = models.FloatField()
    usage_final = models.CharField(max_length=255)
    ajustement_correspondant = models.BooleanField(default=False)
    date_signature = models.DateField()

    def __str__(self):
        return f"{self.acheteur} - {self.volume}"


# ============================================================
# DISTRIBUTION BENEFICES
# ============================================================

class DistributionBenefice(models.Model):

    programme = models.ForeignKey(
        Programme,
        related_name="distributions",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    initiative = models.ForeignKey(
        Initiative,
        related_name="distributions",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    periode = models.ForeignKey(
        Periode,
        related_name="distributions",
        on_delete=models.CASCADE
    )

    fonds_recus = models.BooleanField(default=False)
    montant_recu = models.FloatField(blank=True, null=True)

    fonds_distribues = models.BooleanField(default=False)
    pourcentage_distribue = models.FloatField(blank=True, null=True)

    categories_beneficiaires = models.TextField()

    def __str__(self):
        return f"Distribution {self.periode}"


# ============================================================
# STATUT INITIATIVE
# ============================================================

class StatutInitiative(models.Model):

    initiative = models.ForeignKey(
        Initiative,
        related_name="historique_statuts",
        on_delete=models.CASCADE
    )

    statut = models.CharField(max_length=30, choices=STATUT_CHOICES)
    date_statut = models.DateField(default=timezone.now)

    document_pdf = models.FileField(
        upload_to="statuts/",
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.statut} - {self.date_statut}"


# ============================================================
# DOCUMENT
# ============================================================

class Document(models.Model):

    TYPE_CHOICES = [
        ("PDD", "PDD"),
        ("VALIDATION", "Rapport de validation"),
        ("VERIFICATION", "Rapport de vérification"),
        ("AUTRE", "Autre"),
    ]

    programme = models.ForeignKey(
        Programme,
        related_name="documents",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    initiative = models.ForeignKey(
        Initiative,
        related_name="documents",
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    type_document = models.CharField(max_length=50, choices=TYPE_CHOICES)

    fichier = models.FileField(upload_to="documents/")
    description = models.TextField(blank=True)
    confidentiel = models.BooleanField(default=False)
    date_upload = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        cible = self.programme or self.initiative
        return f"{self.get_type_document_display()} - {cible}"


# ============================================================
# SAUVEGARDE
# ============================================================

class Sauvegarde(models.Model):

    initiative = models.ForeignKey(
        Initiative,
        related_name="sauvegardes",
        on_delete=models.CASCADE
    )

    type_sauvegarde = models.CharField(
        max_length=100,
        choices=[
            ("SOCIAL", "Sauvegarde sociale"),
            ("ENVIRONNEMENTALE", "Sauvegarde environnementale"),
            ("PLAINTES", "Mécanisme de plainte"),
            ("GENRE", "Genre & inclusion"),
        ]
    )

    description = models.TextField()
    risque_identifie = models.BooleanField(default=False)
    mesure_mitigation = models.TextField(blank=True)

    document = models.FileField(
        upload_to="sauvegardes/",
        blank=True,
        null=True
    )

    date_mise_a_jour = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.type_sauvegarde} - {self.initiative.code}"


# ============================================================
# CONTENU SITE
# ============================================================

class ContenuSite(models.Model):

    texte_presentation = models.TextField(blank=True)
    adresse = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    telephone = models.CharField(max_length=100, blank=True)
    texte_footer = models.TextField(blank=True)

    def __str__(self):
        return "Contenu du site"