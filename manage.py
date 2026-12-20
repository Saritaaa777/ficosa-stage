#!/usr/bin/env python
"""Utilitaire en ligne de commande de Django pour les tâches administratives."""
import os
import sys


def main():
    """Lance les tâches administratives (runserver, migrate, createsuperuser, etc.)."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django n'est pas installé ou n'est pas accessible depuis votre "
            "environnement virtuel. Avez-vous activé votre venv ?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
