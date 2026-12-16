"""Configuration principale des URLs du projet."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import TemplateView
from django.views.static import serve as static_serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('tournament.urls')),
    path('', TemplateView.as_view(template_name='index.html'), name='dashboard'),
]

# Fichiers du tableau de bord (css/, js/) servis depuis la racine du projet.
if settings.DEBUG:
    for dossier in ('css', 'js'):
        urlpatterns.append(
            re_path(
                rf'^{dossier}/(?P<path>.*)$',
                static_serve,
                {'document_root': settings.BASE_DIR.parent / dossier},
            )
        )
