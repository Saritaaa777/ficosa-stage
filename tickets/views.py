"""
Vues de l'app tickets.

- mes_tickets            : liste des tickets d'un employé (rôle Utilisateur)
- creer_ticket            : formulaire de création d'un ticket
- detail_ticket           : consultation + commentaires + actions technicien
- liste_technicien        : vue globale avec filtres/recherche (Technicien/Admin)
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentaireForm, TicketForm, CategorieForm
from .models import Categorie, Commentaire, HistoriqueTicket, Notification, PieceJointe, Ticket
from .notifications import (
    notifier_changement_statut,
    notifier_nouveau_commentaire,
    notifier_nouveau_ticket,
    notifier_prise_en_charge,
)


@login_required
def suggestions_titre(request):
    """
    API légère utilisée par l'autocomplétion du champ « Titre » lors de la
    création d'un ticket (voir templates/tickets/creer_ticket.html).
    Renvoie jusqu'à 5 titres de tickets déjà existants qui contiennent le
    texte tapé — pratique pour repérer un problème récurrent déjà documenté.
    """
    q = request.GET.get('q', '').strip()
    suggestions = []
    if len(q) >= 3:
        suggestions = list(
            Ticket.objects.filter(titre__icontains=q)
            .values_list('titre', flat=True).distinct()[:5]
        )
    return JsonResponse({'suggestions': suggestions})


@login_required
def mes_tickets(request):
    """Un employé ne voit que les tickets qu'il a lui-même créés."""
    tickets = (
        Ticket.objects.filter(cree_par=request.user)
        .select_related('categorie', 'assigne_a')
    )
    return render(request, 'tickets/mes_tickets.html', {'tickets': tickets})


@login_required
def creer_ticket(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            destinataire = form.cleaned_data['destinataire_souhaite']

            ticket = form.save(commit=False)
            ticket.cree_par = request.user
            # Si l'employé choisit l'assistant IA, le ticket part en statut
            # "Analyse IA" le temps d'obtenir une réponse ; s'il choisit un
            # technicien, il part directement dans la file d'attente humaine.
            ticket.statut = (
                Ticket.Statut.ANALYSE_IA if destinataire == 'ia' else Ticket.Statut.NOUVEAU
            )
            ticket.save()

            # Pièces jointes : plusieurs fichiers possibles (input "multiple")
            for fichier in request.FILES.getlist('fichiers'):
                PieceJointe.objects.create(ticket=ticket, fichier=fichier, ajoute_par=request.user)

            # Historique : on trace la création comme premier évènement
            HistoriqueTicket.objects.create(
                ticket=ticket, action='Création du ticket', ancien_statut=None,
                nouveau_statut=ticket.statut, modifie_par=request.user
            )

            # Import local pour éviter toute dépendance circulaire entre apps.
            from ai_assistant.services import generer_reponse_automatique
            from ai_assistant.models import SuggestionIA

            if destinataire == 'ia':
                # --- L'employé a choisi l'Assistant IA ------------------
                reponse_ia = generer_reponse_automatique(ticket.titre, ticket.description)
                if reponse_ia:
                    SuggestionIA.objects.create(
                        ticket=ticket, solution=reponse_ia, score_confiance=0.75
                    )
                    messages.success(
                        request,
                        f"Votre ticket {ticket.numero} a été créé. L'assistant IA vous propose "
                        "une solution ci-dessous : confirmez si elle résout votre problème."
                    )
                else:
                    # L'IA n'a rien trouvé d'utile : transfert immédiat à un technicien,
                    # pas la peine de faire attendre l'employé pour rien.
                    ancien_statut = ticket.statut
                    ticket.statut = Ticket.Statut.NOUVEAU
                    ticket.save(update_fields=['statut'])
                    HistoriqueTicket.objects.create(
                        ticket=ticket, action="Aucune réponse IA trouvée — transfert à un technicien",
                        ancien_statut=ancien_statut, nouveau_statut=ticket.statut, modifie_par=request.user
                    )
                    notifier_nouveau_ticket(ticket)
                    messages.info(
                        request,
                        f"Votre ticket {ticket.numero} a été créé. L'assistant IA n'a pas trouvé de "
                        "solution automatique pour ce problème précis : un technicien va le prendre en charge."
                    )
            else:
                # --- L'employé a choisi directement un technicien --------
                notifier_nouveau_ticket(ticket)
                messages.success(
                    request, f"Votre ticket {ticket.numero} a bien été créé et transmis à l'équipe IT."
                )

            return redirect('tickets:detail_ticket', pk=ticket.pk)
    else:
        form = TicketForm()
    return render(request, 'tickets/creer_ticket.html', {'form': form})


@login_required
def detail_ticket(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related('categorie', 'cree_par', 'assigne_a'), pk=pk
    )

    # Contrôle d'accès : un utilisateur simple ne voit que ses propres tickets
    if request.user.est_utilisateur and ticket.cree_par != request.user:
        messages.error(request, "Vous n'avez pas accès à ce ticket.")
        return redirect('tickets:mes_tickets')

    if request.method == 'POST':
        if 'contenu' in request.POST:
            form_commentaire = CommentaireForm(request.POST)
            if form_commentaire.is_valid():
                Commentaire.objects.create(
                    ticket=ticket, auteur=request.user,
                    contenu=form_commentaire.cleaned_data['contenu']
                )
                notifier_nouveau_commentaire(ticket, request.user)
                messages.success(request, "Commentaire ajouté.")

        elif 'nouveau_statut' in request.POST and (request.user.est_technicien or request.user.est_admin):
            ancien_statut = ticket.statut
            ticket.statut = request.POST['nouveau_statut']
            if ticket.statut == Ticket.Statut.RESOLU and not ticket.date_resolution:
                ticket.date_resolution = timezone.now()
            ticket.save()
            HistoriqueTicket.objects.create(
                ticket=ticket, action='Changement de statut', ancien_statut=ancien_statut,
                nouveau_statut=ticket.statut, modifie_par=request.user
            )
            notifier_changement_statut(ticket, request.user, ticket.get_statut_display())
            messages.success(request, "Statut du ticket mis à jour.")

        elif 'prendre_en_charge' in request.POST and request.user.est_technicien:
            ancien_statut = ticket.statut
            ticket.assigne_a = request.user
            if ticket.statut == Ticket.Statut.NOUVEAU:
                ticket.statut = Ticket.Statut.EN_COURS
            ticket.save()
            HistoriqueTicket.objects.create(
                ticket=ticket, action='Prise en charge', ancien_statut=ancien_statut,
                nouveau_statut=ticket.statut, modifie_par=request.user
            )
            notifier_prise_en_charge(ticket, request.user)
            messages.success(request, "Vous avez pris en charge ce ticket.")

        elif 'ia_resolu' in request.POST and ticket.cree_par == request.user and ticket.statut == Ticket.Statut.ANALYSE_IA:
            # L'employé confirme que la solution proposée par l'IA a résolu son problème :
            # aucun technicien n'a besoin d'intervenir.
            ancien_statut = ticket.statut
            ticket.statut = Ticket.Statut.RESOLU
            ticket.date_resolution = timezone.now()
            ticket.save()
            HistoriqueTicket.objects.create(
                ticket=ticket, action="Résolu par l'assistant IA", ancien_statut=ancien_statut,
                nouveau_statut=ticket.statut, modifie_par=request.user
            )
            messages.success(request, "Ticket marqué comme résolu. Merci d'avoir utilisé l'assistant IA !")

        elif 'ia_non_resolu' in request.POST and ticket.cree_par == request.user and ticket.statut == Ticket.Statut.ANALYSE_IA:
            # L'employé indique que la solution de l'IA n'a pas suffi : transfert à un technicien.
            ancien_statut = ticket.statut
            ticket.statut = Ticket.Statut.NOUVEAU
            ticket.save()
            HistoriqueTicket.objects.create(
                ticket=ticket, action="Solution IA insuffisante — transfert à un technicien",
                ancien_statut=ancien_statut, nouveau_statut=ticket.statut, modifie_par=request.user
            )
            notifier_nouveau_ticket(ticket)
            messages.info(request, "Votre ticket a été transmis à un technicien.")

        return redirect('tickets:detail_ticket', pk=ticket.pk)

    return render(request, 'tickets/detail_ticket.html', {
        'ticket': ticket,
        'form_commentaire': CommentaireForm(),
        'statuts': Ticket.Statut.choices,
    })


@login_required
def liste_notifications(request):
    """Page listant toutes les notifications de l'utilisateur connecté.
    Les ouvrir depuis cette page les marque automatiquement comme lues."""
    notifications = Notification.objects.filter(destinataire=request.user).select_related('ticket')
    notifications.filter(lu=False).update(lu=True)
    return render(request, 'tickets/notifications.html', {'notifications': notifications})


@login_required
def ouvrir_notification(request, pk):
    """Marque une notification comme lue puis redirige vers le ticket concerné."""
    notification = get_object_or_404(Notification, pk=pk, destinataire=request.user)
    if not notification.lu:
        notification.lu = True
        notification.save(update_fields=['lu'])
    if notification.ticket_id:
        return redirect('tickets:detail_ticket', pk=notification.ticket_id)
    return redirect('tickets:liste_notifications')


@login_required
def liste_technicien(request):
    """Vue globale réservée aux techniciens/administrateurs : tous les
    tickets, avec filtres et recherche."""
    if not (request.user.est_technicien or request.user.est_admin):
        return redirect('tickets:mes_tickets')

    tickets = Ticket.objects.select_related('categorie', 'cree_par', 'assigne_a').all()

    statut = request.GET.get('statut', '')
    priorite = request.GET.get('priorite', '')
    categorie_id = request.GET.get('categorie', '')
    recherche = request.GET.get('q', '')

    if statut:
        tickets = tickets.filter(statut=statut)
    if priorite:
        tickets = tickets.filter(priorite=priorite)
    if categorie_id:
        tickets = tickets.filter(categorie_id=categorie_id)
    if recherche:
        tickets = tickets.filter(
            Q(titre__icontains=recherche) | Q(description__icontains=recherche)
        )

    paginator = Paginator(tickets, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'tickets/liste_technicien.html', {
        'tickets': page_obj,
        'categories': Categorie.objects.all(),
        'statuts': Ticket.Statut.choices,
        'priorites': Ticket.Priorite.choices,
        'filtres': {'statut': statut, 'priorite': priorite, 'categorie': categorie_id, 'q': recherche},
    })


# --------------------------------------------------------------------------
# GESTION DES CATÉGORIES (réservée à l'administrateur)
# --------------------------------------------------------------------------
@login_required
def liste_categories(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    categories = Categorie.objects.all()
    return render(request, 'tickets/categories_liste.html', {'categories': categories})


@login_required
def creer_categorie(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    if request.method == 'POST':
        form = CategorieForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Catégorie créée avec succès.")
            return redirect('tickets:liste_categories')
    else:
        form = CategorieForm()
    return render(request, 'tickets/categorie_form.html', {'form': form, 'titre': 'Créer une catégorie'})


@login_required
def modifier_categorie(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    categorie = get_object_or_404(Categorie, pk=pk)
    if request.method == 'POST':
        form = CategorieForm(request.POST, instance=categorie)
        if form.is_valid():
            form.save()
            messages.success(request, "Catégorie mise à jour.")
            return redirect('tickets:liste_categories')
    else:
        form = CategorieForm(instance=categorie)
    return render(request, 'tickets/categorie_form.html', {'form': form, 'titre': f"Modifier {categorie.nom}"})


@login_required
def supprimer_categorie(request, pk):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('tickets:mes_tickets')
    categorie = get_object_or_404(Categorie, pk=pk)
    if request.method == 'POST':
        try:
            categorie.delete()
            messages.success(request, "Catégorie supprimée.")
        except ProtectedError:
            messages.error(request, "Impossible de supprimer : des tickets utilisent encore cette catégorie.")
        return redirect('tickets:liste_categories')
    return render(request, 'tickets/categorie_confirm_delete.html', {'categorie': categorie})
