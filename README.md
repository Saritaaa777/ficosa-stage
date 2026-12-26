# Help Desk — Plateforme de gestion des incidents IT
### Ficosa International — Projet de stage (EMSI, 3ème année)

Application web de gestion des tickets d'incidents informatiques, développée
avec **Django 5**. Le projet couvre l'ensemble du cycle de vie d'un ticket
(création, prise en charge, résolution, historique), un tableau de bord
statistique, et un assistant IA de premier niveau de support.

> ⚠️ Ce projet n'utilise pas l'interface d'administration Django (`/admin/`
> n'existe pas). Toute la gestion (utilisateurs, catégories, base de
> connaissances IA) se fait depuis les pages Help Desk elles-mêmes,
> réservées au rôle Administrateur — un choix assumé pour garder une
> interface unique et cohérente pour tous les profils d'utilisateurs.

---

## Aperçu
[![Architecture diagram of saritaaa777/ficosa-stage](https://gitdiagram.com/saritaaa777/ficosa-stage/diagram.png)](https://gitdiagram.com/saritaaa777/ficosa-stage?utm_source=readme&utm_medium=picture)

### Tableau de bord
![Tableau de bord](screenshots/dashboard.png)

### Statistiques
![Statistiques](screenshots/statistiques.png)

### Création d'un ticket
![Création d'un ticket](screenshots/creer-ticket.png)

### Assistant IA
![Assistant IA](screenshots/assistant-ia.png)

---

## 🔧 Corrections apportées (relecture complète du projet)

Le code a été relu intégralement (modèles, vues, formulaires, urls,
templates, CSS) et corrigé sur les points suivants :

1. **Assistant IA / chatbot muet** — le moteur de correspondance par
   mots-clés (`ai_assistant/services.py`) comparait le texte tapé aux
   mots-clés de la base **sans normaliser les accents/majuscules** :
   "ecran" (sans accent, très courant au clavier) ne correspondait pas à
   "écran" en base, ce qui faisait échouer une grande partie des
   questions. Corrigé (fonction `_normaliser`, insensible aux accents et
   à la casse). Le score de correspondance choisit maintenant la
   **meilleure** réponse (nombre de mots-clés qui correspondent) plutôt
   que la première trouvée. La base de connaissances est aussi passée de
   4 à **14 sujets couverts** (Outlook, Teams, SAP, lenteur PC, écran
   bleu, badge d'accès, installation logicielle, dossier partagé,
   audio, imprimante/scanner...). Le message de repli liste maintenant
   des exemples de sujets connus plutôt qu'un message sec, pour bien
   montrer que l'assistant est connecté à une vraie base de données.

2. **Dashboard non structuré** — le template `dashboard/dashboard.html`
   n'affichait pas le graphique de **tendance/évolution des tickets**
   alors que la donnée était déjà calculée côté backend
   (`calculer_statistiques()`), et le tableau "Derniers tickets" était
   écrasé dans une colonne étroite. Le tableau de bord a été reconstruit
   pour reprendre la structure prévue à l'origine (voir `mockups/`) :
   cartes KPI → tendance (large) + priorité → catégorie + technicien →
   tableau des derniers tickets pleine largeur avec catégorie/priorité/
   assigné à.

3. **Admin / Technicien ne pouvaient pas facilement créer/suivre un
   ticket** — la création d'un ticket n'a en réalité jamais été bloquée
   pour ces rôles (`creer_ticket` n'a aucune restriction de rôle), mais
   le lien **"Mes tickets"** n'apparaissait que pour le rôle Employé
   dans la barre latérale : un admin ou un technicien qui créait un
   ticket n'avait ensuite aucun endroit pratique pour le retrouver.
   Ajout du lien **"Mes tickets créés"** pour tous les rôles, et
   correction du lien du logo (qui pointait toujours vers "Mes tickets"
   au lieu du tableau de bord/de la liste globale pour admin/technicien).

4. **Auto-notification** — un technicien ou un administrateur qui créait
   ou commentait son propre ticket recevait une notification de sa
   propre action. Corrigé (`tickets/notifications.py`) : l'auteur d'une
   action est désormais systématiquement exclu de ses propres
   destinataires.

---

## Sommaire

1. [Aperçu](#aperçu)
2. [Stack technique](#stack-technique)
3. [Fonctionnalités](#fonctionnalités)
4. [Installation](#installation)
5. [Comptes de démonstration](#comptes-de-démonstration)
6. [Générer un an de données de démonstration](#générer-un-an-de-données-de-démonstration)
7. [Structure du projet](#structure-du-projet)
8. [Correspondance avec le diagramme de classes](#correspondance-avec-le-diagramme-de-classes)

---

## Stack technique

| Composant | Technologie |
|---|---|
| Framework web | Django 5.1 |
| Base de données | SQLite (par défaut, adaptée à la démonstration) |
| Frontend | Bootstrap 5, Bootstrap Icons, Chart.js |
| Traitement d'images | Pillow |
| Assistant IA | Base de connaissances interne (mode hors-ligne) + intégration optionnelle Google Gemini |
| Langage | Python 3.10 – 3.13 recommandé |

## Fonctionnalités

- **Page d'accueil publique** (charte graphique Ficosa) + connexion avec redirection automatique selon le rôle
- **Employé** : créer un ticket (avec pièces jointes et autocomplétion), consulter ses tickets, échanger par commentaires
- **Technicien IT** : voir tous les tickets, filtrer/rechercher, prendre en charge, faire évoluer le statut, consulter l'historique
- **Administrateur** : gérer utilisateurs, catégories et base de connaissances IA — pages dédiées, sans jamais utiliser `/admin/`
- **Tableau de bord & Statistiques** : répartition par statut, par priorité, par catégorie, top 5 catégories, top 5 techniciens, évolution des 14 derniers jours, tickets créés par mois (12 mois glissants)
- **Assistant IA** (widget de chat + page dédiée + suggestion automatique à la création d'un ticket)
  - Fonctionne **sans clé API** grâce à une base de connaissances interne
  - Activation optionnelle de Google Gemini pour des réponses plus avancées (voir plus bas)

## Installation

Prérequis : Python 3.10 à 3.13 installé et accessible via `python` (ou `python3`).

```bash
# 1. Se placer dans le dossier du projet
cd ficosa_incidents_project

# 2. Créer et activer un environnement virtuel
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell/CMD)
source venv/bin/activate       # macOS / Linux

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Appliquer les migrations (crée la base de données SQLite)
python manage.py migrate

# 5. Charger les données de base (catégories, base de connaissances IA, 3 comptes de démo)
python manage.py loaddata donnees_initiales

# 6. (Recommandé pour une démonstration) Générer un an de tickets réalistes
python manage.py generer_donnees_demo

# 7. Lancer le serveur de développement
python manage.py runserver
```

Ouvrez **http://127.0.0.1:8000/** — vous arrivez sur la page d'accueil publique.
Cliquez sur **Se connecter**.

## Comptes de démonstration

Créés automatiquement par `loaddata donnees_initiales` (aucun `createsuperuser`
n'est nécessaire) :

| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Administrateur | `admin` | `Ficosa@2026` |
| Technicien IT | `technicien` | `Ficosa@2026` |
| Employé | `employe` | `Ficosa@2026` |

Si vous exécutez également `generer_donnees_demo` (étape 6), quatre
techniciens et six employés supplémentaires sont créés pour enrichir les
statistiques (voir section suivante). Leur mot de passe est aussi `Ficosa@2026`.

## Générer un an de données de démonstration

Par défaut, `donnees_initiales` fournit un jeu de tickets restreint. Pour
présenter une plateforme réellement en activité — avec un historique complet
et des statistiques parlantes — une commande dédiée génère automatiquement
**un an de tickets répartis de façon réaliste** :

```bash
python manage.py generer_donnees_demo
```

Ce que fait la commande :

- Ajoute 4 techniciens IT et 6 employés supplémentaires (en plus des 3 comptes
  de base), pour que le classement "Top 5 techniciens" soit représentatif
- Génère environ 800 à 900 tickets répartis sur les 365 derniers jours,
  avec un volume plus élevé en semaine qu'en week-end
- Équilibre les statuts en fonction de l'ancienneté du ticket : les tickets
  récents sont majoritairement ouverts (nouveau, en cours...), les tickets
  anciens sont majoritairement résolus ou fermés — comme dans un vrai
  support IT
- Pondère les catégories et priorités de façon réaliste (Réseau et Matériel
  génèrent plus d'incidents que Compte, par exemple)
- Crée l'historique des changements de statut associé à chaque ticket

Options disponibles :

```bash
# Générer sur une autre période (ex : 6 mois)
python manage.py generer_donnees_demo --jours 180

# Ajouter des tickets sans supprimer ceux déjà en base
python manage.py generer_donnees_demo --sans-suppression
```

> Par défaut, la commande **supprime les tickets existants** avant d'en
> générer de nouveaux, afin de pouvoir être relancée plusieurs fois sans
> créer de doublons. Utilisez `--sans-suppression` si vous souhaitez
> conserver les tickets déjà présents.

Une fois la commande exécutée, connectez-vous en tant qu'**Administrateur**
et ouvrez la page **Statistiques** : les 7 graphiques (répartition par
statut, par priorité, par catégorie, top 5 catégories, top 5 techniciens,
évolution 14 jours, tickets par mois) sont entièrement remplis.

## Structure du projet

```
ficosa_incidents_project/
├── accounts/            # Authentification, rôles (Admin / Technicien / Employé)
├── ai_assistant/        # Assistant IA : base de connaissances + suggestions
├── config/              # Configuration Django (settings, urls, wsgi/asgi)
├── dashboard/           # Tableau de bord et page Statistiques
├── tickets/             # Cœur métier : Ticket, Catégorie, Commentaire, Historique...
│   ├── fixtures/        # Données de base (donnees_initiales.json)
│   └── management/
│       └── commands/
│           └── generer_donnees_demo.py   # Génération d'un an de données réalistes
├── templates/           # Gabarits HTML par application
├── static/              # CSS, JS, images (charte Ficosa)
├── mockups/              # Maquettes HTML statiques de référence
├── manage.py
└── requirements.txt
```

## Correspondance avec le diagramme de classes

| Classe du diagramme | Implémentation Django |
|---|---|
| Utilisateur / Employé / Technicien / Administrateur | `accounts.User` (un seul modèle + champ `role`, plus simple à maintenir que 4 classes séparées) |
| Ticket, Categorie, Commentaire, PieceJointe | `tickets/models.py` (identique) |
| Historique | `tickets.HistoriqueTicket` (champs `action`, `ancien_statut`, `nouveau_statut`) |
| BaseConnaissances | `ai_assistant.ReponseAutomatique` |
| ReponseIA | `ai_assistant.SuggestionIA` (`score_confiance`, `resolu_automatiquement`) |
| AssistantIA / AnalyseIncident | `ai_assistant/services.py` — classes de comportement (pas de données propres à stocker), traduites en un module de service plutôt qu'en tables de base de données. Choix d'architecture assumé, à expliquer en soutenance si besoin. |
| Notification | `tickets.Notification` |
| Dashboard | `dashboard/views.py` (`calculer_statistiques` alimente les vues `tableau_de_bord` et `statistiques`) |

---

### Activer l'assistant IA avancé (optionnel)

L'assistant fonctionne nativement sans clé API. Pour activer Google Gemini :

1. Créer une clé gratuite sur https://aistudio.google.com
2. Définir la variable d'environnement avant `runserver` :
   - Windows (PowerShell) : `$env:GEMINI_API_KEY="votre_cle"`
   - macOS / Linux : `export GEMINI_API_KEY="votre_cle"`
