"""Vues API (DRF) et vues de pages pour l'application tournoi."""
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Equipe, Joueur, Match
from .serializers import (
    ClassementSerializer, EquipeSerializer, EquipeStatistiquesSerializer,
    JoueurSerializer, MatchSerializer, StatistiquesGeneralesSerializer,
)
from .services import (
    calculer_classement, recherche_avancee, statistiques_equipe,
    statistiques_generales,
)


# ---------------------------------------------------------------------------
# Vues de pages (frontend servi par Django)
# ---------------------------------------------------------------------------

class DashboardView(TemplateView):
    template_name = 'index.html'


class TeamsPageView(TemplateView):
    template_name = 'index.html'


class PlayersPageView(TemplateView):
    template_name = 'index.html'


class MatchesPageView(TemplateView):
    template_name = 'index.html'


class RankingPageView(TemplateView):
    template_name = 'index.html'


class StatisticsPageView(TemplateView):
    template_name = 'index.html'


# ---------------------------------------------------------------------------
# API : Équipes
# ---------------------------------------------------------------------------

class EquipeViewSet(viewsets.ModelViewSet):
    """CRUD complet des équipes avec filtres et recherche."""
    queryset = Equipe.objects.annotate(nombre_joueurs=Count('joueurs')).all()
    serializer_class = EquipeSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'ville']
    ordering_fields = ['nom', 'ville', 'date_creation']
    ordering = ['nom']

    def get_queryset(self):
        queryset = super().get_queryset()
        ville = self.request.query_params.get('ville')
        if ville:
            queryset = queryset.filter(ville__icontains=ville)
        return queryset

    def destroy(self, request, *args, **kwargs):
        equipe = self.get_object()
        if equipe.joueurs.exists() or Match.objects.filter(
            Q(equipe_domicile=equipe) | Q(equipe_exterieure=equipe)
        ).exists():
            return Response(
                {'detail': "Impossible de supprimer cette équipe : elle possède des joueurs ou des matchs."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# API : Joueurs
# ---------------------------------------------------------------------------

class JoueurViewSet(viewsets.ModelViewSet):
    """CRUD complet des joueurs avec filtres et recherche."""
    queryset = Joueur.objects.select_related('equipe').all()
    serializer_class = JoueurSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nom', 'equipe__nom']
    ordering_fields = ['nom', 'poste', 'date_creation']
    ordering = ['nom']

    def get_queryset(self):
        queryset = super().get_queryset()
        poste = self.request.query_params.get('poste')
        equipe_id = self.request.query_params.get('equipe')
        if poste:
            queryset = queryset.filter(poste__iexact=poste)
        if equipe_id:
            queryset = queryset.filter(equipe_id=equipe_id)
        return queryset


# ---------------------------------------------------------------------------
# API : Matchs
# ---------------------------------------------------------------------------

class MatchViewSet(viewsets.ModelViewSet):
    """CRUD des matchs avec filtrage par statut et par équipe."""
    queryset = Match.objects.select_related('equipe_domicile', 'equipe_exterieure').all()
    serializer_class = MatchSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['equipe_domicile__nom', 'equipe_exterieure__nom']
    ordering_fields = ['date_match', 'statut']
    ordering = ['-date_match']

    def get_queryset(self):
        queryset = super().get_queryset()
        statut = self.request.query_params.get('statut')
        equipe_id = self.request.query_params.get('equipe')
        if statut:
            queryset = queryset.filter(statut__iexact=statut)
        if equipe_id:
            queryset = queryset.filter(
                Q(equipe_domicile_id=equipe_id) | Q(equipe_exterieure_id=equipe_id)
            )
        return queryset


# ---------------------------------------------------------------------------
# API : Classement et statistiques
# ---------------------------------------------------------------------------

@api_view(['GET'])
def classement_view(request):
    classement = calculer_classement()
    serializer = ClassementSerializer(classement, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def statistiques_view(request):
    data = statistiques_generales()
    serializer = StatistiquesGeneralesSerializer(data)
    return Response(serializer.data)


@api_view(['GET'])
def equipe_joueurs_view(request, pk):
    equipe = get_object_or_404(Equipe, pk=pk)
    joueurs = equipe.joueurs.select_related('equipe').all()
    serializer = JoueurSerializer(joueurs, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def equipe_statistiques_view(request, pk):
    equipe = get_object_or_404(Equipe, pk=pk)
    data = statistiques_equipe(equipe)
    serializer = EquipeStatistiquesSerializer(data)
    return Response(serializer.data)


@api_view(['GET'])
def recherche_view(request):
    query = request.query_params.get('q', '')
    ville = request.query_params.get('ville', '')
    poste = request.query_params.get('poste', '')
    return Response(recherche_avancee(query=query, ville=ville, poste=poste))
