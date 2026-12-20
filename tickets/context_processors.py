"""
Context processor : rend les notifications de l'utilisateur connecté
disponibles dans TOUS les templates (utilisé par la cloche dans base.html),
sans avoir à les passer manuellement depuis chaque vue.
"""
from .models import Notification


def notifications(request):
    if not request.user.is_authenticated:
        return {}

    qs = Notification.objects.filter(destinataire=request.user).select_related('ticket')
    return {
        'mes_notifications_non_lues': qs.filter(lu=False)[:8],
        'mes_notifications_nb_non_lues': qs.filter(lu=False).count(),
    }
