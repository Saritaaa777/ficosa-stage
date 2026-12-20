"""
Modèles de l'app tickets : le cœur métier de la plateforme.

Contient : Categorie, Ticket, Commentaire, PieceJointe, HistoriqueTicket,
Notification.
"""
from django.conf import settings
from django.db import models
from django.urls import reverse


class Categorie(models.Model):
    """
    Catégorie d'incident (ex : Réseau, Matériel, Logiciel, Compte...).
    Gérée par l'administrateur (cahier des charges : "Gérer les catégories").
    """
    nom = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    description = models.TextField(blank=True, verbose_name="Description")
    # Classe d'icône Bootstrap Icons (ex : "bi-wifi-off") utilisée dans l'interface.
    icone = models.CharField(
        max_length=50, default='bi-tag', verbose_name="Icône",
        help_text="Nom d'une classe Bootstrap Icons, ex : bi-wifi-off"
    )

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Ticket(models.Model):
    """
    Un incident signalé par un utilisateur. C'est le modèle central de
    toute l'application : presque tout (commentaires, pièces jointes,
    historique, notifications) est rattaché à un Ticket.
    """

    class Priorite(models.TextChoices):
        FAIBLE = 'faible', 'Faible'
        MOYENNE = 'moyenne', 'Moyenne'
        HAUTE = 'haute', 'Haute'
        CRITIQUE = 'critique', 'Critique'

    class Statut(models.TextChoices):
        NOUVEAU = 'nouveau', 'Nouveau'
        ANALYSE_IA = 'analyse_ia', 'Analyse IA'
        EN_COURS = 'en_cours', 'En cours'
        EN_ATTENTE = 'en_attente', 'En attente'
        RESOLU = 'resolu', 'Résolu'
        FERME = 'ferme', 'Fermé'

    titre = models.CharField(max_length=200, verbose_name="Titre")
    description = models.TextField(verbose_name="Description du problème")

    categorie = models.ForeignKey(
        Categorie, on_delete=models.PROTECT, related_name='tickets',
        verbose_name="Catégorie"
        # PROTECT : on empêche de supprimer une catégorie tant que des
        # tickets y sont encore rattachés (évite de perdre l'information).
    )
    priorite = models.CharField(
        max_length=10, choices=Priorite.choices, default=Priorite.MOYENNE,
        verbose_name="Priorité"
    )
    statut = models.CharField(
        max_length=15, choices=Statut.choices, default=Statut.NOUVEAU,
        verbose_name="Statut"
    )

    # related_name explicite pour distinguer clairement "qui a créé le ticket"
    # de "qui le traite" : deux relations différentes vers le même modèle User.
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='tickets_crees', verbose_name="Créé par"
    )
    assigne_a = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='tickets_assignes', verbose_name="Assigné à",
        limit_choices_to={'role': 'technicien'},
        # SET_NULL : si le compte du technicien est supprimé, le ticket
        # redevient "non assigné" plutôt que d'être supprimé lui aussi.
    )

    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_maj = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")
    date_resolution = models.DateTimeField(null=True, blank=True, verbose_name="Date de résolution")

    class Meta:
        verbose_name = "Ticket"
        verbose_name_plural = "Tickets"
        ordering = ['-date_creation']  # les plus récents en premier

    def __str__(self):
        return f"#INC-{self.id:04d} — {self.titre}"

    def get_absolute_url(self):
        # Sera utilisé à partir de l'étape 5 pour rediriger vers le détail du ticket.
        return reverse('tickets:detail_ticket', kwargs={'pk': self.pk})

    @property
    def numero(self):
        """Formate un identifiant lisible du type #INC-0128, utilisé dans l'interface."""
        return f"INC-{self.id:04d}"


class Commentaire(models.Model):
    """Échange entre l'utilisateur et le technicien sur un ticket donné."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='commentaires')
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    contenu = models.TextField(verbose_name="Commentaire")
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Commentaire"
        verbose_name_plural = "Commentaires"
        ordering = ['date_creation']  # ordre chronologique, comme une conversation

    def __str__(self):
        return f"Commentaire de {self.auteur} sur {self.ticket}"


def chemin_piece_jointe(instance, filename):
    """
    Détermine où stocker physiquement le fichier uploadé.
    Organisé par ticket pour garder les fichiers rangés :
    media/pieces_jointes/ticket_<id>/<nom_fichier>
    """
    return f'pieces_jointes/ticket_{instance.ticket_id}/{filename}'


class PieceJointe(models.Model):
    """Fichier (image, PDF...) joint à un ticket."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='pieces_jointes')
    fichier = models.FileField(upload_to=chemin_piece_jointe, verbose_name="Fichier")
    nom_original = models.CharField(max_length=255, blank=True)
    ajoute_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pièce jointe"
        verbose_name_plural = "Pièces jointes"

    def save(self, *args, **kwargs):
        # On mémorise le nom original du fichier avant que Django ne le
        # renomme éventuellement (en cas de doublon sur le disque).
        if not self.nom_original and self.fichier:
            self.nom_original = self.fichier.name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nom_original or str(self.fichier)


class HistoriqueTicket(models.Model):
    """
    Trace chaque changement de statut d'un ticket.
    Répond au besoin "Le technicien peut consulter l'historique".
    Ce modèle n'est jamais modifié manuellement par l'utilisateur : il sera
    rempli automatiquement par le code (vue) à chaque changement de statut,
    à partir de l'étape 6.
    """
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='historique')
    action = models.CharField(
        max_length=100, default='Changement de statut',
        verbose_name="Action",
        help_text="Ex : Création, Prise en charge, Changement de statut"
    )
    ancien_statut = models.CharField(max_length=15, choices=Ticket.Statut.choices, null=True, blank=True)
    nouveau_statut = models.CharField(max_length=15, choices=Ticket.Statut.choices)
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_modification = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historique de ticket"
        verbose_name_plural = "Historiques de tickets"
        ordering = ['-date_modification']

    def __str__(self):
        return f"{self.ticket} : {self.ancien_statut} → {self.nouveau_statut}"


class Notification(models.Model):
    """
    Notification interne (optionnelle dans le cahier des charges, mais utile :
    prévient un utilisateur/technicien qu'un événement concerne un de ses tickets).
    """
    destinataire = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True
    )
    message = models.CharField(max_length=255)
    lu = models.BooleanField(default=False, verbose_name="Lue")
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-date_creation']

    def __str__(self):
        return f"Notification pour {self.destinataire} : {self.message}"
