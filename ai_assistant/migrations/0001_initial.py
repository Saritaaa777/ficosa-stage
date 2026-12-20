import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('tickets', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ReponseAutomatique',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('question', models.CharField(default='', help_text='Ex : Mot de passe oublié', max_length=200, verbose_name='Question / Problème type')),
                ('mots_cles', models.CharField(help_text='Séparés par des virgules, ex : mot de passe, password, connexion', max_length=255, verbose_name='Mots-clés déclencheurs')),
                ('solution', models.TextField(verbose_name='Solution suggérée')),
                ('actif', models.BooleanField(default=True)),
                ('categorie', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='base_connaissances', to='tickets.categorie', verbose_name='Catégorie associée')),
            ],
            options={
                'verbose_name': 'Base de connaissances (IA)',
                'verbose_name_plural': 'Base de connaissances (IA)',
            },
        ),
        migrations.CreateModel(
            name='SuggestionIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('solution', models.TextField(verbose_name='Solution proposée')),
                ('score_confiance', models.FloatField(default=0.7, help_text='Entre 0 et 1 : fiabilité estimée de la suggestion', verbose_name='Score de confiance')),
                ('resolu_automatiquement', models.BooleanField(default=False, help_text="Coché si l'employé confirme que la suggestion a résolu son problème", verbose_name='Résolu automatiquement')),
                ('date_generation', models.DateTimeField(auto_now_add=True)),
                ('ticket', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='suggestion_ia', to='tickets.ticket')),
            ],
            options={
                'verbose_name': 'Suggestion IA',
                'verbose_name_plural': 'Suggestions IA',
            },
        ),
        migrations.CreateModel(
            name='MessageChat',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('message', models.TextField(verbose_name="Message de l'employé")),
                ('reponse', models.TextField(verbose_name="Réponse de l'assistant")),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
                ('utilisateur', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='messages_ia', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Message de chat IA',
                'verbose_name_plural': 'Historique des échanges IA',
                'ordering': ['-date_creation'],
            },
        ),
    ]
