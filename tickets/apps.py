from django.apps import AppConfig


class TicketsConfig(AppConfig):
    """App dédiée à la gestion des incidents IT : tickets, catégories,
    commentaires, pièces jointes."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tickets'
