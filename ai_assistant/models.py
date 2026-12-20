from django.conf import settings
from django.db import models

from tickets.models import Categorie, Ticket


class ReponseAutomatique(models.Model):
    """
    Base de connaissances interne (correspond à « BaseConnaissances » dans
    le diagramme de classes) : si aucune clé API Gemini n'est configurée,
    ou si l'appel échoue, l'assistant se rabat sur ces règles par mots-clés.
    """
    question = models.CharField(
        max_length=200, verbose_name="Question / Problème type",
        help_text="Ex : Mot de passe oublié", default=""
    )
    mots_cles = models.CharField(
        max_length=255,
        verbose_name="Mots-clés déclencheurs",
        help_text="Séparés par des virgules, ex : mot de passe, password, connexion"
    )
    solution = models.TextField(verbose_name="Solution suggérée")
    categorie = models.ForeignKey(
        Categorie, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='base_connaissances', verbose_name="Catégorie associée"
    )
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Base de connaissances (IA)"
        verbose_name_plural = "Base de connaissances (IA)"

    def __str__(self):
        return self.question or self.mots_cles


class SuggestionIA(models.Model):
    """
    Suggestion générée automatiquement par l'assistant à la création d'un
    ticket (correspond à « ReponseIA » dans le diagramme de classes).
    """
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name='suggestion_ia')
    solution = models.TextField(verbose_name="Solution proposée")
    score_confiance = models.FloatField(
        default=0.7, verbose_name="Score de confiance",
        help_text="Entre 0 et 1 : fiabilité estimée de la suggestion"
    )
    resolu_automatiquement = models.BooleanField(
        default=False, verbose_name="Résolu automatiquement",
        help_text="Coché si l'employé confirme que la suggestion a résolu son problème"
    )
    date_generation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Suggestion IA"
        verbose_name_plural = "Suggestions IA"

    def __str__(self):
        return f"Suggestion pour {self.ticket}"


class MessageChat(models.Model):
    """Historique des échanges avec le widget de chat de l'assistant IA."""
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='messages_ia'
    )
    message = models.TextField(verbose_name="Message de l'employé")
    reponse = models.TextField(verbose_name="Réponse de l'assistant")
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Message de chat IA"
        verbose_name_plural = "Historique des échanges IA"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.utilisateur} — {self.message[:40]}"
