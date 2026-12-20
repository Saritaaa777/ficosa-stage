"""
Configuration Django du projet "Plateforme de gestion des incidents IT" - Ficosa.

Étape 1 : configuration de base. Elle sera complétée au fil des étapes
(authentification personnalisée à l'étape 3, etc.).
"""

from pathlib import Path

# BASE_DIR pointe vers la racine du projet (là où se trouve manage.py)
BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# SÉCURITÉ
# --------------------------------------------------------------------------
# ATTENTION : cette clé est fournie uniquement pour le développement.
# Avant la mise en production, elle DEVRA être remplacée et stockée dans une
# variable d'environnement (jamais commitée sur Git).
SECRET_KEY = 'django-insecure-CHANGER-CETTE-CLE-AVANT-LA-PRODUCTION'

# DEBUG = True affiche les erreurs détaillées : pratique en développement,
# mais DANGEREUX en production (fuite d'informations). On le désactivera
# à l'étape déploiement.
DEBUG = True

ALLOWED_HOSTS = []  # à compléter en production, ex : ['ficosa-incidents.local']


# --------------------------------------------------------------------------
# APPLICATIONS INSTALLÉES
# --------------------------------------------------------------------------
# On découpe le projet en "apps" Django : chacune a une responsabilité claire.
# - accounts   -> utilisateurs, rôles, authentification
# - tickets    -> incidents, catégories, commentaires, pièces jointes
# - dashboard  -> statistiques et tableau de bord
INSTALLED_APPS = [
    # Pas de 'django.contrib.admin' : ce projet n'utilise PAS l'interface
    # d'administration Django. Toute la gestion passe par nos propres pages
    # (voir accounts/tickets/ai_assistant), réservées au rôle Administrateur.
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Nos applications métier
    'accounts',
    'tickets',
    'dashboard',
    'ai_assistant',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',       # protection CSRF (obligatoire)
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        # On indique à Django de chercher aussi dans notre dossier "templates/"
        # global, en plus du dossier templates/ de chaque app.
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'tickets.context_processors.notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# --------------------------------------------------------------------------
# BASE DE DONNÉES : SQLite (imposé par le cahier des charges)
# --------------------------------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# --------------------------------------------------------------------------
# VALIDATION DES MOTS DE PASSE
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# --------------------------------------------------------------------------
# INTERNATIONALISATION
# --------------------------------------------------------------------------
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Casablanca'
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------
# FICHIERS STATIQUES (CSS, JS, Bootstrap Icons...) ET MEDIA (pièces jointes)
# --------------------------------------------------------------------------
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']   # nos fichiers CSS/JS "faits main"
STATIC_ROOT = BASE_DIR / 'staticfiles'      # utilisé uniquement en production (collectstatic)

# Les pièces jointes des tickets (images, PDF...) seront stockées ici
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# --------------------------------------------------------------------------
# UTILISATEUR PERSONNALISÉ
# --------------------------------------------------------------------------
# On indique à Django d'utiliser NOTRE modèle User (défini dans accounts/models.py)
# à la place du User par défaut. C'est essentiel car on a besoin d'un champ "role"
# (Administrateur / Technicien / Utilisateur) qui n'existe pas dans le User standard.
# IMPORTANT : ce réglage doit être fait AVANT la toute première migration de la
# base — sinon il faut repartir d'une base vide (voir tests de fin d'étape 2).
AUTH_USER_MODEL = 'accounts.User'

# Où rediriger l'utilisateur après connexion / déconnexion.
# (ConnexionView personnalise déjà la redirection selon le rôle - voir
# accounts/views.py - ceci ne sert que de valeur par défaut/fallback)
LOGIN_URL = 'accounts:connexion'
LOGIN_REDIRECT_URL = 'tickets:mes_tickets'
LOGOUT_REDIRECT_URL = 'accounts:connexion'


# --------------------------------------------------------------------------
# ASSISTANT IA (Google Gemini)
# --------------------------------------------------------------------------
# La clé n'est JAMAIS écrite en dur ici : on la lit depuis une variable
# d'environnement. Sans clé configurée, l'assistant fonctionne quand même
# grâce à la base de connaissances interne (voir ai_assistant/services.py).
#
# Pour l'activer :
#   Windows (PowerShell) : $env:GEMINI_API_KEY="votre_cle"
#   macOS/Linux           : export GEMINI_API_KEY="votre_cle"
# Clé gratuite sur https://aistudio.google.com
import os
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
