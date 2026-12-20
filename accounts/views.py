"""
Vues d'authentification. On réutilise LoginView/LogoutView fournies par
Django (déjà sécurisées : CSRF, hashage des mots de passe, throttling...)
et on les personnalise juste ce qu'il faut.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .forms import UtilisateurForm
from .models import User


def accueil(request):
    """
    Pas de page d'accueil "vitrine" : l'utilisateur non connecté est envoyé
    directement vers l'écran de connexion, et l'utilisateur déjà connecté
    est redirigé vers l'écran le plus utile pour son rôle.
    """
    if request.user.is_authenticated:
        if request.user.est_admin:
            return redirect('dashboard:tableau_de_bord')
        if request.user.est_technicien:
            return redirect('tickets:liste_technicien')
        return redirect('tickets:mes_tickets')
    return redirect('accounts:connexion')


class ConnexionView(LoginView):
    template_name = 'accounts/connexion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        """Après connexion, chaque rôle atterrit sur l'écran le plus utile."""
        user = self.request.user
        if user.est_admin:
            return reverse_lazy('dashboard:tableau_de_bord')
        if user.est_technicien:
            return reverse_lazy('tickets:liste_technicien')
        return reverse_lazy('tickets:mes_tickets')


class DeconnexionView(LogoutView):
    next_page = reverse_lazy('accounts:connexion')


# --------------------------------------------------------------------------
# GESTION DES UTILISATEURS (réservée à l'administrateur)
# --------------------------------------------------------------------------
@login_required
def liste_utilisateurs(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    utilisateurs = User.objects.all().order_by('username')
    return render(request, 'accounts/utilisateurs_liste.html', {'utilisateurs': utilisateurs})


@login_required
def creer_utilisateur(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')

    if request.method == 'POST':
        form = UtilisateurForm(request.POST)
        if form.is_valid():
            mot_de_passe = form.cleaned_data.get('password')
            if not mot_de_passe:
                form.add_error('password', "Un mot de passe est obligatoire à la création.")
            else:
                utilisateur = form.save(commit=False)
                utilisateur.set_password(mot_de_passe)
                utilisateur.save()
                messages.success(request, f"Utilisateur « {utilisateur.username} » créé avec succès.")
                return redirect('accounts:liste_utilisateurs')
    else:
        form = UtilisateurForm()

    return render(request, 'accounts/utilisateur_form.html', {'form': form, 'titre': 'Créer un utilisateur'})


@login_required
def modifier_utilisateur(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')

    utilisateur = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        form = UtilisateurForm(request.POST, instance=utilisateur)
        if form.is_valid():
            utilisateur = form.save(commit=False)
            mot_de_passe = form.cleaned_data.get('password')
            if mot_de_passe:
                utilisateur.set_password(mot_de_passe)
            utilisateur.save()
            messages.success(request, f"Utilisateur « {utilisateur.username} » mis à jour.")
            return redirect('accounts:liste_utilisateurs')
    else:
        form = UtilisateurForm(instance=utilisateur)

    return render(request, 'accounts/utilisateur_form.html', {
        'form': form, 'titre': f"Modifier {utilisateur.username}", 'utilisateur': utilisateur
    })


@login_required
def supprimer_utilisateur(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')

    utilisateur = get_object_or_404(User, pk=pk)

    if utilisateur == request.user:
        messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
        return redirect('accounts:liste_utilisateurs')

    if request.method == 'POST':
        nom = utilisateur.username
        utilisateur.delete()
        messages.success(request, f"Utilisateur « {nom} » supprimé.")
        return redirect('accounts:liste_utilisateurs')

    return render(request, 'accounts/utilisateur_confirm_delete.html', {'utilisateur': utilisateur})
