import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ReponseAutomatiqueForm
from .models import MessageChat, ReponseAutomatique
from .services import generer_reponse_automatique, sujets_disponibles


def _reponse_repli():
    """Message affiché quand aucune réponse automatique n'a été trouvée.
    Plutôt qu'un message sec, on liste ce que l'assistant sait traiter :
    ça montre clairement qu'il est bien connecté à une base de connaissances
    (et pas juste "cassé"), et ça guide l'utilisateur vers une reformulation."""
    sujets = sujets_disponibles()
    base = "Je n'ai pas de réponse automatique pour cette question précise."
    if sujets:
        liste = ", ".join(sujets)
        base += f" Je sais par exemple répondre sur : {liste}."
    base += " Vous pouvez reformuler, ou créer un ticket : un technicien s'en chargera rapidement."
    return base


@login_required
@require_POST
def chat_api(request):
    """Endpoint AJAX appelé par le widget de chat (voir templates/base.html)."""
    try:
        data = json.loads(request.body)
        message = (data.get('message') or '').strip()
    except json.JSONDecodeError:
        return JsonResponse({'erreur': "Requête invalide."}, status=400)

    if not message:
        return JsonResponse({'erreur': "Message vide."}, status=400)

    reponse = generer_reponse_automatique(
        message, utilisateur=request.user, mode_conversation=True
    ) or _reponse_repli()
    MessageChat.objects.create(utilisateur=request.user, message=message, reponse=reponse)
    return JsonResponse({'reponse': reponse})


# --------------------------------------------------------------------------
# GESTION DE LA FAQ (réservée à l'administrateur)
# --------------------------------------------------------------------------
@login_required
def liste_faq(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    entrees = ReponseAutomatique.objects.all()
    return render(request, 'ai_assistant/faq_liste.html', {'entrees': entrees})


@login_required
def page_assistant(request):
    """Page dédiée de l'assistant IA (en plus du chat flottant) : l'employé
    tape son problème, l'assistant propose une solution avant même la
    création d'un ticket."""
    requete = request.GET.get('q', '').strip()
    reponse = generer_reponse_automatique(
        requete, utilisateur=request.user, mode_conversation=True
    ) if requete else None
    return render(request, 'ai_assistant/page_assistant.html', {
        'requete': requete, 'reponse': reponse,
        'sujets': sujets_disponibles(8),
    })


@login_required
def creer_faq(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    if request.method == 'POST':
        form = ReponseAutomatiqueForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Réponse automatique créée.")
            return redirect('ai_assistant:liste_faq')
    else:
        form = ReponseAutomatiqueForm()
    return render(request, 'ai_assistant/faq_form.html', {'form': form, 'titre': 'Ajouter une réponse automatique'})


@login_required
def modifier_faq(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    entree = get_object_or_404(ReponseAutomatique, pk=pk)
    if request.method == 'POST':
        form = ReponseAutomatiqueForm(request.POST, instance=entree)
        if form.is_valid():
            form.save()
            messages.success(request, "Réponse automatique mise à jour.")
            return redirect('ai_assistant:liste_faq')
    else:
        form = ReponseAutomatiqueForm(instance=entree)
    return render(request, 'ai_assistant/faq_form.html', {'form': form, 'titre': 'Modifier la réponse automatique'})


@login_required
def supprimer_faq(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    entree = get_object_or_404(ReponseAutomatique, pk=pk)
    if request.method == 'POST':
        entree.delete()
        messages.success(request, "Réponse automatique supprimée.")
        return redirect('ai_assistant:liste_faq')
    return render(request, 'ai_assistant/faq_confirm_delete.html', {'entree': entree})
