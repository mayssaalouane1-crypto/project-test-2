"""Configuration de l'interface d'administration Django."""
from django.contrib import admin

from .models import Equipe, Joueur, Match


@admin.register(Equipe)
class EquipeAdmin(admin.ModelAdmin):
    list_display = ['nom', 'ville', 'date_creation', 'nombre_joueurs']
    search_fields = ['nom', 'ville']
    list_filter = ['ville']
    ordering = ['nom']

    @admin.display(description="Nombre de joueurs")
    def nombre_joueurs(self, obj):
        return obj.joueurs.count()


@admin.register(Joueur)
class JoueurAdmin(admin.ModelAdmin):
    list_display = ['nom', 'poste', 'equipe', 'date_creation']
    list_filter = ['poste', 'equipe']
    search_fields = ['nom', 'equipe__nom']
    ordering = ['nom']
    list_select_related = ['equipe']


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = [
        'equipe_domicile', 'buts_domicile', 'buts_exterieur',
        'equipe_exterieure', 'date_match', 'statut',
    ]
    list_filter = ['statut', 'equipe_domicile', 'equipe_exterieure']
    search_fields = ['equipe_domicile__nom', 'equipe_exterieure__nom']
    ordering = ['-date_match']
