"""
Configuration WSGI : point d'entrée utilisé par les serveurs de production
(Gunicorn, Apache mod_wsgi...) pour faire tourner l'application.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
