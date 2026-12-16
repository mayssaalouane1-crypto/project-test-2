"""Routes API de l'application tournoi."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r'equipes', views.EquipeViewSet, basename='equipe')
router.register(r'joueurs', views.JoueurViewSet, basename='joueur')
router.register(r'matchs', views.MatchViewSet, basename='match')

urlpatterns = [
    path('', include(router.urls)),
    path('classement/', views.classement_view, name='classement'),
    path('statistiques/', views.statistiques_view, name='statistiques'),
    path('recherche/', views.recherche_view, name='recherche'),
    path('equipes/<int:pk>/joueurs/', views.equipe_joueurs_view, name='equipe-joueurs'),
    path('equipes/<int:pk>/statistiques/', views.equipe_statistiques_view, name='equipe-statistiques'),
]
