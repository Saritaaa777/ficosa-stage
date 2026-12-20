"""
URLs principales du projet.

Choix assumé pour ce projet : PAS d'interface d'administration Django
(/admin/ n'existe pas). Toute la gestion (utilisateurs, catégories, base
de connaissances IA) passe par nos propres pages, dans le style Help Desk,
réservées au rôle Administrateur (voir accounts/tickets/ai_assistant).
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from accounts import views as accounts_views

urlpatterns = [
    path('', accounts_views.accueil, name='accueil'),
    path('tickets/', include('tickets.urls')),
    path('comptes/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('assistant/', include('ai_assistant.urls')),
]

# En développement, Django sert lui-même les fichiers médias (pièces jointes)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
