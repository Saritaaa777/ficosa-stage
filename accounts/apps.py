from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """App dédiée à l'authentification et à la gestion des rôles
    (Administrateur, Technicien IT, Utilisateur)."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
