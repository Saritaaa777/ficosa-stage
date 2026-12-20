"""
Commande de gestion : génère un an de tickets de démonstration réalistes
pour que la page Statistiques (répartition par statut, par priorité,
par catégorie, évolution 14 jours, tickets par mois, top 5 catégories,
top 5 techniciens) soit entièrement remplie.

Utilisation :
    python manage.py generer_donnees_demo
    python manage.py generer_donnees_demo --jours 365
    python manage.py generer_donnees_demo --sans-suppression
"""
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from tickets.models import Categorie, HistoriqueTicket, Ticket

User = get_user_model()

TECHNICIENS_A_CREER = [
    {'username': 'nbennani', 'first_name': 'Nadia', 'last_name': 'Bennani',
     'email': 'nadia.bennani@ficosa.com', 'service': 'Support IT'},
    {'username': 'ktazi', 'first_name': 'Karim', 'last_name': 'Tazi',
     'email': 'karim.tazi@ficosa.com', 'service': 'Support IT'},
    {'username': 'hfassi', 'first_name': 'Hamza', 'last_name': 'Fassi',
     'email': 'hamza.fassi@ficosa.com', 'service': 'Support IT'},
    {'username': 'souazzani', 'first_name': 'Salma', 'last_name': 'Ouazzani',
     'email': 'salma.ouazzani@ficosa.com', 'service': 'Support IT'},
]

UTILISATEURS_A_CREER = [
    {'username': 'mbenjelloun', 'first_name': 'Meryem', 'last_name': 'Benjelloun',
     'email': 'meryem.benjelloun@ficosa.com', 'service': 'Comptabilité'},
    {'username': 'yelamrani', 'first_name': 'Yassine', 'last_name': 'El Amrani',
     'email': 'yassine.elamrani@ficosa.com', 'service': 'Production'},
    {'username': 'lchraibi', 'first_name': 'Leila', 'last_name': 'Chraibi',
     'email': 'leila.chraibi@ficosa.com', 'service': 'Qualité'},
    {'username': 'aziyad', 'first_name': 'Adam', 'last_name': 'Ziyad',
     'email': 'adam.ziyad@ficosa.com', 'service': 'Logistique'},
    {'username': 'ifathi', 'first_name': 'Imane', 'last_name': 'Fathi',
     'email': 'imane.fathi@ficosa.com', 'service': 'RH'},
    {'username': 'ohaddad', 'first_name': 'Omar', 'last_name': 'Haddad',
     'email': 'omar.haddad@ficosa.com', 'service': 'Production'},
]

TITRES_PAR_CATEGORIE = {
    'Réseau': [
        "Impossible de se connecter au VPN",
        "Wi-Fi instable dans le bâtiment {n}",
        "Perte de connexion réseau intermittente",
        "Accès Internet très lent",
        "Le VPN se déconnecte automatiquement",
        "Aucun accès au serveur de fichiers partagé",
    ],
    'Matériel': [
        "Imprimante {n} hors ligne",
        "Écran qui ne s'allume plus",
        "Ordinateur portable qui chauffe anormalement",
        "Souris ou clavier ne répond plus",
        "Bruit anormal venant du poste {n}",
        "Batterie du portable ne se charge plus",
    ],
    'Logiciel': [
        "Erreur au démarrage de {logiciel}",
        "Mise à jour de {logiciel} impossible",
        "Licence {logiciel} expirée",
        "{logiciel} se ferme tout seul",
        "Impossible d'installer {logiciel}",
        "Message d'erreur au lancement de {logiciel}",
    ],
    'Compte': [
        "Mot de passe oublié",
        "Compte bloqué après plusieurs tentatives",
        "Demande d'accès au dossier partagé {n}",
        "Impossible de se connecter au portail Ficosa",
        "Changement de droits d'accès nécessaire",
        "Compte non reconnu après changement de service",
    ],
}

LOGICIELS = ['Excel', 'Outlook', 'SAP', 'Teams', 'AutoCAD', 'Antivirus', 'Windows']

DESCRIPTIONS_PAR_CATEGORIE = {
    'Réseau': "Le problème est apparu récemment et empêche l'utilisateur de travailler "
              "normalement sur le réseau de l'entreprise.",
    'Matériel': "Le matériel présente un dysfonctionnement qui bloque l'activité "
                "quotidienne de l'utilisateur.",
    'Logiciel': "Le logiciel concerné ne fonctionne plus correctement depuis la "
                "dernière mise à jour ou depuis peu.",
    'Compte': "L'utilisateur ne parvient plus à accéder à son compte ou à certaines "
              "ressources qui lui sont normalement accessibles.",
}


class Command(BaseCommand):
    help = "Génère un an de tickets de démonstration pour remplir la page Statistiques."

    def add_arguments(self, parser):
        parser.add_argument('--jours', type=int, default=365,
                             help="Nombre de jours d'historique à générer (défaut 365).")
        parser.add_argument('--sans-suppression', action='store_true',
                             help="Ne supprime pas les tickets déjà en base avant de générer.")

    def handle(self, *args, **options):
        jours = options['jours']
        supprimer = not options['sans_suppression']

        categories = list(Categorie.objects.all())
        if not categories:
            self.stdout.write(self.style.ERROR(
                "Aucune catégorie trouvée. Chargez d'abord les fixtures : "
                "python manage.py loaddata donnees_initiales"
            ))
            return

        if supprimer:
            nb = Ticket.objects.count()
            Ticket.objects.all().delete()
            self.stdout.write(f"{nb} ticket(s) existant(s) supprimé(s).")

        techniciens = self._creer_utilisateurs(TECHNICIENS_A_CREER, role='technicien')
        utilisateurs = self._creer_utilisateurs(UTILISATEURS_A_CREER, role='utilisateur')

        # On inclut aussi les comptes déjà présents (fixtures : admin/technicien/employe).
        ids_tech = {t.id for t in techniciens}
        techniciens += list(User.objects.filter(role='technicien').exclude(id__in=ids_tech))
        ids_util = {u.id for u in utilisateurs}
        utilisateurs += list(User.objects.filter(role='utilisateur').exclude(id__in=ids_util))

        if not techniciens:
            self.stdout.write(self.style.ERROR("Aucun technicien disponible."))
            return
        if not utilisateurs:
            self.stdout.write(self.style.ERROR("Aucun utilisateur disponible pour créer des tickets."))
            return

        poids_techniciens = self._poids_decroissants(len(techniciens))

        self.stdout.write(f"Génération des tickets sur {jours} jours...")
        total_crees = self._generer_tickets(jours, categories, techniciens, poids_techniciens, utilisateurs)

        self.stdout.write(self.style.SUCCESS(f"{total_crees} tickets générés avec succès sur {jours} jours."))
        self.stdout.write("Techniciens disponibles : " + ", ".join(t.get_full_name() for t in techniciens))
        self.stdout.write("Mot de passe des nouveaux comptes créés : Ficosa@2026")

    def _poids_decroissants(self, n):
        base = [30, 25, 20, 15, 10, 8, 6, 5]
        return (base + [3] * n)[:n]

    def _creer_utilisateurs(self, liste, role):
        crees = []
        for infos in liste:
            user, created = User.objects.get_or_create(
                username=infos['username'],
                defaults={
                    'first_name': infos['first_name'],
                    'last_name': infos['last_name'],
                    'email': infos['email'],
                    'role': role,
                    'service': infos['service'],
                    'is_active': True,
                }
            )
            if created:
                user.set_password('Ficosa@2026')
                user.save()
            crees.append(user)
        return crees

    @transaction.atomic
    def _generer_tickets(self, jours, categories, techniciens, poids_techniciens, utilisateurs):
        maintenant = timezone.now()

        # Les champs date_creation / date_maj / date_modification sont en
        # auto_now_add / auto_now : on les désactive temporairement pour
        # pouvoir répartir les tickets sur toute l'année.
        champ_creation = Ticket._meta.get_field('date_creation')
        champ_maj = Ticket._meta.get_field('date_maj')
        champ_hist = HistoriqueTicket._meta.get_field('date_modification')
        champ_creation.auto_now_add = False
        champ_maj.auto_now = False
        champ_hist.auto_now_add = False

        try:
            tickets_a_creer = []
            for i in range(jours, -1, -1):
                jour = maintenant - timedelta(days=i)
                nb_jour = random.randint(0, 2) if jour.weekday() >= 5 else random.randint(1, 5)

                for _ in range(nb_jour):
                    categorie = random.choices(categories, weights=self._poids_categorie(categories))[0]
                    priorite = random.choices(
                        ['faible', 'moyenne', 'haute', 'critique'], weights=[30, 40, 20, 10]
                    )[0]
                    date_creation = jour.replace(
                        hour=random.randint(8, 18), minute=random.randint(0, 59),
                        second=random.randint(0, 59), microsecond=0
                    )
                    if date_creation > maintenant:
                        date_creation = maintenant

                    age_jours = (maintenant - date_creation).days
                    statut = self._choisir_statut(age_jours)

                    date_resolution = None
                    if statut in (Ticket.Statut.RESOLU, Ticket.Statut.FERME):
                        delai_heures = random.uniform(1, max(2, min(240, age_jours * 24 or 24)))
                        date_resolution = min(date_creation + timedelta(hours=delai_heures), maintenant)

                    if statut == Ticket.Statut.NOUVEAU:
                        assigne_a = random.choice(techniciens) if random.random() < 0.3 else None
                    else:
                        assigne_a = (
                            random.choices(techniciens, weights=poids_techniciens)[0]
                            if random.random() < 0.92 else None
                        )

                    cree_par = random.choice(utilisateurs)
                    titre, description = self._generer_contenu(categorie.nom)

                    tickets_a_creer.append(Ticket(
                        titre=titre, description=description, categorie=categorie,
                        priorite=priorite, statut=statut, cree_par=cree_par, assigne_a=assigne_a,
                        date_creation=date_creation, date_maj=date_resolution or date_creation,
                        date_resolution=date_resolution,
                    ))

            Ticket.objects.bulk_create(tickets_a_creer, batch_size=200)

            historiques = []
            for ticket in tickets_a_creer:
                historiques.append(HistoriqueTicket(
                    ticket=ticket, action="Création", ancien_statut=None,
                    nouveau_statut=Ticket.Statut.NOUVEAU, modifie_par=ticket.cree_par,
                    date_modification=ticket.date_creation,
                ))
                if ticket.statut != Ticket.Statut.NOUVEAU:
                    historiques.append(HistoriqueTicket(
                        ticket=ticket, action="Changement de statut",
                        ancien_statut=Ticket.Statut.NOUVEAU, nouveau_statut=ticket.statut,
                        modifie_par=ticket.assigne_a or ticket.cree_par,
                        date_modification=ticket.date_resolution or ticket.date_creation,
                    ))
            HistoriqueTicket.objects.bulk_create(historiques, batch_size=200)

            return len(tickets_a_creer)
        finally:
            champ_creation.auto_now_add = True
            champ_maj.auto_now = True
            champ_hist.auto_now_add = True

    def _poids_categorie(self, categories):
        poids_par_nom = {'Réseau': 35, 'Matériel': 25, 'Logiciel': 25, 'Compte': 15}
        return [poids_par_nom.get(c.nom, 20) for c in categories]

    def _choisir_statut(self, age_jours):
        if age_jours <= 1:
            return random.choices(
                [Ticket.Statut.NOUVEAU, Ticket.Statut.ANALYSE_IA, Ticket.Statut.EN_COURS],
                weights=[50, 20, 30]
            )[0]
        elif age_jours <= 5:
            return random.choices(
                [Ticket.Statut.NOUVEAU, Ticket.Statut.ANALYSE_IA, Ticket.Statut.EN_COURS,
                 Ticket.Statut.EN_ATTENTE, Ticket.Statut.RESOLU],
                weights=[10, 10, 35, 15, 30]
            )[0]
        elif age_jours <= 20:
            return random.choices(
                [Ticket.Statut.EN_COURS, Ticket.Statut.EN_ATTENTE, Ticket.Statut.RESOLU, Ticket.Statut.FERME],
                weights=[15, 10, 45, 30]
            )[0]
        else:
            return random.choices(
                [Ticket.Statut.EN_COURS, Ticket.Statut.RESOLU, Ticket.Statut.FERME],
                weights=[5, 35, 60]
            )[0]

    def _generer_contenu(self, nom_categorie):
        modeles = TITRES_PAR_CATEGORIE.get(nom_categorie, ["Incident signalé"])
        modele = random.choice(modeles)
        titre = modele.format(n=random.randint(1, 12), logiciel=random.choice(LOGICIELS))
        description = DESCRIPTIONS_PAR_CATEGORIE.get(nom_categorie, "Incident à traiter par le support IT.")
        return titre, description
