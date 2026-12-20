"""
Vues du tableau de bord et des statistiques.

calculer_statistiques() centralise TOUT le calcul (utilisé à la fois par
la page HTML classique et par l'API JSON qui permet la mise à jour en
direct des graphiques, sans recharger la page).
"""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate, TruncMonth
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from tickets.models import Ticket

NOMS_MOIS = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc']


def calculer_statistiques():
    """Calcule toutes les statistiques à partir des tickets en base SQLite."""
    tickets = Ticket.objects.all()
    aujourd_hui = timezone.localdate()

    total = tickets.count()
    resolus = tickets.filter(statut=Ticket.Statut.RESOLU).count()
    fermes = tickets.filter(statut=Ticket.Statut.FERME).count()
    ouverts = total - resolus - fermes
    critiques = tickets.filter(priorite=Ticket.Priorite.CRITIQUE).exclude(
        statut__in=[Ticket.Statut.RESOLU, Ticket.Statut.FERME]
    ).count()

    tickets_aujourdhui = tickets.filter(date_creation__date=aujourd_hui).count()
    resolus_aujourdhui = tickets.filter(date_resolution__date=aujourd_hui).count()

    resolus_qs = tickets.filter(date_resolution__isnull=False)
    nb_resolus_avec_date = resolus_qs.count()
    if nb_resolus_avec_date:
        duree_totale = sum(
            (t.date_resolution - t.date_creation for t in resolus_qs),
            timedelta()
        )
        temps_moyen_heures = round((duree_totale.total_seconds() / 3600) / nb_resolus_avec_date, 1)
    else:
        temps_moyen_heures = 0

    pourcentage_resolus = round((resolus + fermes) / total * 100, 1) if total else 0

    libelles_statut = dict(Ticket.Statut.choices)
    par_statut_qs = tickets.values('statut').annotate(total=Count('id')).order_by('statut')
    statut_labels = [libelles_statut.get(s['statut'], s['statut']) for s in par_statut_qs]
    statut_data = [s['total'] for s in par_statut_qs]

    libelles_priorite = dict(Ticket.Priorite.choices)
    ordre_priorite = ['faible', 'moyenne', 'haute', 'critique']
    par_priorite_qs = {p['priorite']: p['total'] for p in tickets.values('priorite').annotate(total=Count('id'))}
    priorite_labels = [libelles_priorite[p] for p in ordre_priorite]
    priorite_data = [par_priorite_qs.get(p, 0) for p in ordre_priorite]

    par_categorie = list(tickets.values('categorie__nom').annotate(total=Count('id')).order_by('-total'))
    categorie_labels = [c['categorie__nom'] or 'Sans catégorie' for c in par_categorie]
    categorie_data = [c['total'] for c in par_categorie]

    top_categorie_labels = categorie_labels[:5]
    top_categorie_data = categorie_data[:5]

    par_technicien = list(
        tickets.exclude(assigne_a__isnull=True)
        .values('assigne_a__first_name', 'assigne_a__last_name', 'assigne_a__username')
        .annotate(total=Count('id')).order_by('-total')[:5]
    )
    technicien_labels = [
        (f"{t['assigne_a__first_name']} {t['assigne_a__last_name']}".strip() or t['assigne_a__username'])
        for t in par_technicien
    ]
    technicien_data = [t['total'] for t in par_technicien]

    debut_jour = aujourd_hui - timedelta(days=13)
    par_jour_qs = (
        tickets.filter(date_creation__date__gte=debut_jour)
        .annotate(jour=TruncDate('date_creation'))
        .values('jour').annotate(total=Count('id'))
    )
    par_jour = {p['jour']: p['total'] for p in par_jour_qs}
    evolution_labels, evolution_data = [], []
    for i in range(14):
        jour = debut_jour + timedelta(days=i)
        evolution_labels.append(jour.strftime('%d/%m'))
        evolution_data.append(par_jour.get(jour, 0))

    par_mois_qs = (
        tickets.annotate(mois=TruncMonth('date_creation'))
        .values('mois').annotate(total=Count('id'))
    )
    par_mois = {p['mois'].strftime('%Y-%m'): p['total'] for p in par_mois_qs if p['mois']}
    sequence_mois = []
    annee, mois_num = aujourd_hui.year, aujourd_hui.month
    for i in range(11, -1, -1):
        m = mois_num - i
        a = annee
        while m <= 0:
            m += 12
            a -= 1
        sequence_mois.append((a, m))
    mois_labels = [f"{NOMS_MOIS[m - 1]} {a}" for (a, m) in sequence_mois]
    mois_data = [par_mois.get(f"{a}-{m:02d}", 0) for (a, m) in sequence_mois]

    return {
        'total': total, 'ouverts': ouverts, 'resolus': resolus, 'fermes': fermes,
        'critiques': critiques, 'tickets_aujourdhui': tickets_aujourdhui,
        'resolus_aujourdhui': resolus_aujourdhui, 'temps_moyen_heures': temps_moyen_heures,
        'pourcentage_resolus': pourcentage_resolus,

        'statut_labels': statut_labels, 'statut_data': statut_data,
        'priorite_labels': priorite_labels, 'priorite_data': priorite_data,
        'categorie_labels': categorie_labels, 'categorie_data': categorie_data,
        'top_categorie_labels': top_categorie_labels, 'top_categorie_data': top_categorie_data,
        'technicien_labels': technicien_labels, 'technicien_data': technicien_data,
        'evolution_labels': evolution_labels, 'evolution_data': evolution_data,
        'mois_labels': mois_labels, 'mois_data': mois_data,
    }


@login_required
def tableau_de_bord(request):
    if request.user.est_utilisateur:
        return redirect('tickets:mes_tickets')

    stats = calculer_statistiques()

    derniers_tickets = (
        Ticket.objects.select_related('categorie', 'cree_par', 'assigne_a')
        .order_by('-date_creation')[:6]
    )
    stats['derniers_tickets'] = derniers_tickets
    tickets = Ticket.objects.all()
    stats['nouveaux'] = tickets.filter(statut=Ticket.Statut.NOUVEAU).count()
    stats['en_cours'] = tickets.filter(statut=Ticket.Statut.EN_COURS).count()
    stats['en_attente'] = tickets.filter(statut=Ticket.Statut.EN_ATTENTE).count()

    return render(request, 'dashboard/dashboard.html', stats)


@login_required
def statistiques(request):
    if request.user.est_utilisateur:
        return redirect('tickets:mes_tickets')
    stats = calculer_statistiques()
    return render(request, 'dashboard/statistiques.html', stats)


@login_required
def api_statistiques(request):
    if request.user.est_utilisateur:
        return JsonResponse({'erreur': 'Accès non autorisé'}, status=403)
    return JsonResponse(calculer_statistiques())
