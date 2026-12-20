"""
Fonctions utilitaires pour créer les notifications internes.

Centraliser la création ici (plutôt que de faire des Notification.objects.create()
un peu partout dans views.py) permet de garder une seule source de vérité sur
QUI est notifié et QUAND — plus facile à expliquer en soutenance.

Règles :
- Un employé crée un ticket -> tous les techniciens (+ admin) sont notifiés
  (c'est le lien employé -> technicien : le technicien sait qu'un nouveau
  ticket attend d'être traité).
- Un technicien prend en charge / change le statut d'un ticket -> l'employé
  qui a créé le ticket est notifié (le lien retour technicien -> employé).
- Un commentaire est ajouté -> l'autre partie (employé ou technicien assigné)
  est notifiée, jamais l'auteur du commentaire lui-même.
"""
from django.contrib.auth import get_user_model

from .models import Notification

User = get_user_model()


def notifier(destinataire, ticket, message):
    """Crée une notification pour un seul destinataire (sécurité : jamais
    l'auteur de l'action, vérifié par les fonctions appelantes)."""
    if destinataire is None:
        return
    Notification.objects.create(destinataire=destinataire, ticket=ticket, message=message)


def notifier_nouveau_ticket(ticket):
    """Prévient tous les techniciens et administrateurs qu'un nouveau ticket
    vient d'être créé — sauf la personne qui l'a créé elle-même (utile
    quand un technicien ou un administrateur crée son propre ticket : il
    n'a pas besoin d'être notifié de sa propre action)."""
    destinataires = User.objects.filter(
        role__in=[User.Role.TECHNICIEN, User.Role.ADMIN]
    ).exclude(id=ticket.cree_par_id)
    message = f"Nouveau ticket {ticket.numero} créé par {ticket.cree_par.get_full_name() or ticket.cree_par.username} ({ticket.categorie})."
    for technicien in destinataires:
        notifier(technicien, ticket, message)


def notifier_prise_en_charge(ticket, technicien):
    """Prévient l'employé que son ticket a été pris en charge."""
    if ticket.cree_par_id == technicien.id:
        return
    message = f"Votre ticket {ticket.numero} a été pris en charge par {technicien.get_full_name() or technicien.username}."
    notifier(ticket.cree_par, ticket, message)


def notifier_changement_statut(ticket, auteur, nouveau_statut_display):
    """Prévient l'employé que le statut de son ticket a changé (sauf si
    c'est lui-même qui vient de faire le changement)."""
    if ticket.cree_par_id == auteur.id:
        return
    message = f"Le statut de votre ticket {ticket.numero} est passé à « {nouveau_statut_display} »."
    notifier(ticket.cree_par, ticket, message)


def notifier_nouveau_commentaire(ticket, auteur):
    """Prévient l'autre partie qu'un commentaire a été ajouté sur le ticket :
    - si c'est l'employé qui commente -> on prévient le technicien assigné
      (ou tous les techniciens si personne n'a encore pris le ticket)
    - si c'est le technicien (ou l'admin) qui commente -> on prévient l'employé
    """
    nom_auteur = auteur.get_full_name() or auteur.username
    message = f"Nouveau commentaire de {nom_auteur} sur le ticket {ticket.numero}."

    if auteur.id == ticket.cree_par_id:
        # L'employé a commenté -> on prévient le(s) technicien(s)
        if ticket.assigne_a_id:
            if ticket.assigne_a_id != auteur.id:
                notifier(ticket.assigne_a, ticket, message)
        else:
            destinataires = User.objects.filter(
                role__in=[User.Role.TECHNICIEN, User.Role.ADMIN]
            ).exclude(id=auteur.id)
            for technicien in destinataires:
                notifier(technicien, ticket, message)
    else:
        # Un technicien/admin a commenté -> on prévient l'employé
        notifier(ticket.cree_par, ticket, message)
