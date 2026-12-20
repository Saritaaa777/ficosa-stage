from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """App dédiée au tableau de bord et aux statistiques (Chart.js)."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dashboard'
