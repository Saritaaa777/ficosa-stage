"""
Modèles de l'app accounts : l'utilisateur personnalisé et ses rôles.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Utilisateur personnalisé de la plateforme.

    On hérite de AbstractUser (qui fournit déjà : username, email, password,
    first_name, last_name, is_active, is_staff, date_joined, etc.) et on
    ajoute uniquement ce qui est spécifique à notre application : le rôle
    et le service d'appartenance.

    Pourquoi hériter plutôt que créer un modèle "Profil" séparé ?
    -> C'est la méthode recommandée par Django quand on sait dès le départ
       qu'on aura besoin de champs personnalisés sur l'utilisateur. Cela
       évite d'avoir deux tables (User + Profil) à synchroniser en permanence.
    """

    class Role(models.TextChoices):
        """Enumération des rôles. Utiliser TextChoices évite les fautes de
        frappe : on écrit User.Role.ADMIN partout dans le code plutôt que
        de retaper la chaîne 'admin' à la main."""
        ADMIN = 'admin', 'Administrateur'
        TECHNICIEN = 'technicien', 'Technicien IT'
        UTILISATEUR = 'utilisateur', 'Utilisateur'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.UTILISATEUR,
        verbose_name="Rôle",
        help_text="Détermine les permissions de l'utilisateur sur la plateforme."
    )
    service = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Service / Département",
        help_text="Ex : Comptabilité, Production, Qualité..."
    )
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")

    # -- Propriétés utilitaires -------------------------------------------------
    # Plutôt que d'écrire `if user.role == 'admin'` partout dans le code
    # (vues, templates...), on centralise cette logique ici. Si un jour on
    # ajoute un rôle "Super Administrateur", on ne modifie qu'un seul endroit.
    @property
    def est_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def est_technicien(self):
        return self.role == self.Role.TECHNICIEN

    @property
    def est_utilisateur(self):
        return self.role == self.Role.UTILISATEUR

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        nom_complet = self.get_full_name()
        return f"{nom_complet or self.username} ({self.get_role_display()})"
