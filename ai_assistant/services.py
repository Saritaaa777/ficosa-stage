"""
Service central de l'assistant IA.

Stratégie HYBRIDE :
  1. Si GEMINI_API_KEY est configurée -> on interroge l'API Gemini (Google)
     pour une réponse intelligente et contextuelle.
  2. Sinon, ou si l'appel échoue (pas de réseau, quota dépassé...) -> on
     retombe sur la base de connaissances interne (mots-clés), gérée par
     l'administrateur depuis /admin/.
  3. Si rien ne correspond -> None : le ticket suit son parcours normal et
     sera traité par un technicien humain.

On utilise volontairement uniquement la bibliothèque standard (urllib)
pour l'appel HTTP, afin de ne pas ajouter de dépendance supplémentaire.
"""
import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.db.models import Count

from .models import ReponseAutomatique

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent"
)

# Quelques faits fixes sur l'entreprise, utilisés pour répondre aux questions
# de contexte ("dans quel pays est Ficosa ?", "que fait l'entreprise ?"...)
# quand la base de connaissances FAQ ne les couvre pas et que Gemini n'est
# pas configuré. Reprend les informations du rapport de stage.
CONTEXTE_ENTREPRISE = (
    "Ficosa International est un groupe industriel espagnol fondé en 1949 à "
    "Barcelone, spécialisé dans la conception et la fabrication de systèmes "
    "de vision et de connectivité pour l'industrie automobile (rétroviseurs, "
    "caméras, systèmes de commande). Ficosa International Morocco est sa "
    "filiale marocaine, implantée dans la zone technopolitaine de Rabat. "
    "Cette plateforme Help Desk a été développée pour le département IT du "
    "site marocain."
)


def _normaliser(texte):
    """
    Met en minuscules ET retire les accents ("Écran" -> "ecran").
    Indispensable car les mots-clés en base ("écran") ne matchaient pas
    forcément l'orthographe tapée par l'utilisateur ("ecran", sans accent,
    très courant au clavier) : c'était la cause principale des questions
    sans réponse alors que la base de connaissances était pourtant remplie.
    """
    if not texte:
        return ''
    texte = texte.lower().strip()
    texte = unicodedata.normalize('NFKD', texte)
    return ''.join(c for c in texte if not unicodedata.combining(c))


def _duree_lisible(delta):
    """Formate un timedelta en texte lisible : '3 j 4 h' ou '5 h 30 min'."""
    if delta is None:
        return None
    heures_totales = delta.total_seconds() / 3600
    if heures_totales >= 24:
        jours = int(heures_totales // 24)
        reste_h = int(heures_totales % 24)
        return f"{jours} j {reste_h} h" if reste_h else f"{jours} j"
    if heures_totales >= 1:
        h = int(heures_totales)
        minutes = int((heures_totales - h) * 60)
        return f"{h} h {minutes} min" if minutes else f"{h} h"
    return f"{int(heures_totales * 60)} min"


def _reponse_donnees_temps_reel(texte_complet, utilisateur=None):
    """
    Répond aux questions portant sur les VRAIES données de la plateforme
    (nombre de tickets, taux de résolution, temps moyen...), en interrogeant
    directement la base de données — jamais de chiffre inventé.

    Ne s'applique qu'en mode conversation (chat / page assistant), jamais
    lors de la suggestion automatique à la création d'un ticket.
    """
    # Import local pour éviter toute dépendance circulaire entre apps.
    from tickets.models import Ticket

    texte = _normaliser(texte_complet)
    if not texte:
        return None

    tickets_qs = Ticket.objects.all()
    mes_tickets = bool(utilisateur) and re.search(r'\bmes?\b|\bj\'?ai\b|\bmoi\b', texte)
    if mes_tickets and utilisateur is not None:
        tickets_qs = tickets_qs.filter(cree_par=utilisateur)
        sujet = "que vous avez créés"
    else:
        sujet = "au total"

    # --- Taux de résolution --------------------------------------------
    if re.search(r'taux de resolution|pourcentage.*resolu|% .*resolu', texte):
        total = tickets_qs.count()
        if total == 0:
            return "Il n'y a aucun ticket enregistré pour l'instant, impossible de calculer un taux de résolution."
        resolus = tickets_qs.filter(statut__in=['resolu', 'ferme']).count()
        taux = round(resolus / total * 100, 1)
        return f"Le taux de résolution est de {taux}% ({resolus} tickets résolus/fermés sur {total} {sujet})."

    # --- Temps moyen de résolution ---------------------------------------
    if re.search(r'temps moyen|delai moyen|duree moyenne|combien de temps.*resoudre', texte):
        resolus = tickets_qs.exclude(date_resolution__isnull=True).values_list(
            'date_creation', 'date_resolution'
        )
        if not resolus:
            return "Aucun ticket résolu pour l'instant, je ne peux pas calculer de temps moyen de résolution."
        # Calcul fait en Python (pas en SQL) : évite toute incompatibilité
        # de calcul de durée entre bases de données (SQLite/PostgreSQL...).
        deltas = [fin - debut for debut, fin in resolus]
        moyenne = sum(deltas, timedelta()) / len(deltas)
        return f"Le temps moyen de résolution est d'environ {_duree_lisible(moyenne)} (sur {len(deltas)} tickets résolus)."

    # --- Cas spécifiques d'abord (avant le cas générique "combien de
    #     tickets" ci-dessous, sinon "combien de tickets critiques" serait
    #     intercepté par la question générique et jamais par celle-ci) -----
    if re.search(r'ticket.*critique|urgence|urgent', texte):
        n = tickets_qs.filter(priorite='critique').count()
        return f"{n} ticket(s) {sujet} sont classés en priorité critique."

    if re.search(r'ticket.*(ouvert|en cours|en attente)|ticket.*non resolu', texte):
        n = tickets_qs.exclude(statut__in=['resolu', 'ferme']).count()
        return f"{n} ticket(s) {sujet} sont encore ouverts (en cours ou en attente de traitement)."

    if re.search(r'ticket.*resolu|resolu.*ticket', texte) and 'taux' not in texte:
        n = tickets_qs.filter(statut__in=['resolu', 'ferme']).count()
        return f"{n} ticket(s) {sujet} sont résolus ou fermés."

    if re.search(r'repartition.*categorie|tickets? par categorie|quelle.*categorie.*plus', texte):
        repartition = (
            tickets_qs.values('categorie__nom')
            .annotate(n=Count('id')).order_by('-n')
        )
        if not repartition:
            return "Aucun ticket enregistré pour l'instant."
        texte_rep = ", ".join(f"{r['categorie__nom']} ({r['n']})" for r in repartition)
        return f"Répartition des tickets par catégorie {sujet} : {texte_rep}."

    # --- Nombre total / par statut (cas générique, en dernier) -----------
    if re.search(r'combien de ticket|nombre de ticket|tickets? (il y a|jusqu|au total|existant|enregistr)|total des tickets', texte):
        total = tickets_qs.count()
        nouveaux = tickets_qs.filter(statut='nouveau').count()
        en_cours = tickets_qs.filter(statut='en_cours').count()
        resolus = tickets_qs.filter(statut__in=['resolu', 'ferme']).count()
        return (
            f"Il y a actuellement {total} ticket(s) {sujet} : "
            f"{nouveaux} nouveau(x), {en_cours} en cours, {resolus} résolu(s)/fermé(s)."
        )

    # --- Contexte entreprise (uniquement si aucune question de données) --
    if re.search(r'quel pays|quelle ville|ou (se trouve|est situe)|c\'?est quoi ficosa|que fait ficosa|siege social|c\'?est quoi l\'?entreprise', texte):
        return CONTEXTE_ENTREPRISE

    return None


def _reponse_par_mots_cles(texte_complet):
    """
    Recherche la meilleure entrée de la base de connaissances interne.

    Deux améliorations par rapport à une simple recherche "mot in texte" :
    1. Normalisation accents/casse des deux côtés (question ET mots-clés).
    2. On ne s'arrête plus à la première entrée trouvée : on compte le
       nombre de mots-clés qui correspondent et on retourne l'entrée la
       plus pertinente (le meilleur score), plutôt que la première de la
       base de données dans un ordre arbitraire.
    """
    texte = _normaliser(texte_complet)
    if not texte:
        return None

    meilleure_entree = None
    meilleur_score = 0

    for entree in ReponseAutomatique.objects.filter(actif=True):
        mots = [_normaliser(m) for m in entree.mots_cles.split(',') if m.strip()]
        score = sum(1 for mot in mots if mot and mot in texte)
        if score > meilleur_score:
            meilleur_score = score
            meilleure_entree = entree

    return meilleure_entree.solution if meilleure_entree else None


def _reponse_par_gemini(texte_complet, mode_conversation=False):
    api_key = getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key:
        return None

    if mode_conversation:
        # Chat flottant / page Assistant IA : un vrai assistant conversationnel
        # pour les employés, qui peut répondre à N'IMPORTE QUELLE question
        # (pas seulement IT), et connaît le contexte de l'entreprise.
        instructions = (
            "Tu es l'assistant virtuel interne de Ficosa International Morocco, "
            "disponible pour tous les employés sur la plateforme Help Desk.\n"
            f"Contexte entreprise : {CONTEXTE_ENTREPRISE}\n"
            "Tu peux répondre à toute question de l'employé : support "
            "informatique, questions sur l'entreprise, ou toute autre demande, "
            "comme un vrai assistant conversationnel généraliste. Réponds en "
            "français, de façon claire et concise (5 phrases maximum). Si la "
            "question porte sur un problème informatique nécessitant une "
            "intervention physique (matériel cassé, accès bloqué...), "
            "conseille de créer un ticket sur la plateforme."
        )
    else:
        # Suggestion automatique à la CRÉATION d'un ticket : reste
        # strictement focalisé sur le diagnostic du problème IT décrit.
        instructions = (
            "Tu es l'assistant support informatique interne de Ficosa "
            "International. Réponds en français, en 4 phrases maximum, avec "
            "des conseils pratiques et actionnables. Si le problème nécessite "
            "clairement l'intervention d'un technicien (matériel cassé, accès "
            "réseau bloqué...), dis-le clairement plutôt que d'inventer une "
            "solution."
        )

    prompt = f"{instructions}\n\nMessage de l'employé :\n{texte_complet}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode('utf-8')
    url = f"{GEMINI_ENDPOINT}?key={api_key}"
    requete = urllib.request.Request(
        url, data=payload, headers={'Content-Type': 'application/json'}, method='POST'
    )
    try:
        with urllib.request.urlopen(requete, timeout=8) as reponse_http:
            data = json.loads(reponse_http.read().decode('utf-8'))
        return data['candidates'][0]['content']['parts'][0]['text'].strip()
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, TimeoutError, ValueError):
        # On échoue toujours en silence : le fallback FAQ prend le relais.
        return None


def generer_reponse_automatique(titre, description='', utilisateur=None, mode_conversation=False):
    """
    Point d'entrée UNIQUE utilisé par le reste de l'application.

    - mode_conversation=False (par défaut) : utilisé lors de la CRÉATION
      d'un ticket, pour suggérer une solution à partir du titre/description
      saisis. Reste focalisé sur le diagnostic du problème IT décrit.
    - mode_conversation=True : utilisé par le chat flottant et la page
      "Assistant IA". Peut en plus répondre aux questions sur les VRAIES
      données de la plateforme (nombre de tickets, taux de résolution...)
      calculées en direct depuis la base, et — si une clé Gemini est
      configurée (GEMINI_API_KEY) — devient un assistant conversationnel
      général pour les employés, capable de répondre à toute question.
    """
    texte_complet = f"{titre} {description}".strip()
    if not texte_complet:
        return None

    if mode_conversation:
        reponse_donnees = _reponse_donnees_temps_reel(texte_complet, utilisateur)
        if reponse_donnees:
            return reponse_donnees

    return (
        _reponse_par_gemini(texte_complet, mode_conversation=mode_conversation)
        or _reponse_par_mots_cles(texte_complet)
    )


def sujets_disponibles(limite=6):
    """
    Renvoie une courte liste des sujets que la base de connaissances sait
    traiter (ex: ["Mot de passe oublié", "Imprimante hors ligne", ...]).
    Utilisée pour orienter l'utilisateur quand aucune réponse précise n'a
    été trouvée, plutôt que de le laisser face à un message sec.
    """
    return list(
        ReponseAutomatique.objects.filter(actif=True)
        .exclude(question='')
        .values_list('question', flat=True)[:limite]
    )
