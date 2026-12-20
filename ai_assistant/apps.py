from django.apps import AppConfig


class AiAssistantConfig(AppConfig):
    """Assistant IA : réponses automatiques aux employés, en complément
    (et non en remplacement) des techniciens humains."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ai_assistant'
    verbose_name = "Assistant IA"
