"""Mixins réutilisables pour restreindre l'accès aux vues selon le rôle."""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé aux administrateurs."""
    def test_func(self):
        return self.request.user.est_admin


class TechnicienRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé aux techniciens ET aux administrateurs."""
    def test_func(self):
        return self.request.user.est_admin or self.request.user.est_technicien
