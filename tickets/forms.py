from django import forms
from .models import Ticket, Commentaire, Categorie


class TicketForm(forms.ModelForm):
    """Formulaire de création d'un ticket, utilisé par l'employé."""

    DESTINATAIRE_CHOICES = [
        ('ia', "Assistant IA — réponse immédiate si le problème est déjà documenté"),
        ('technicien', "Technicien IT — traitement humain directement"),
    ]
    destinataire_souhaite = forms.ChoiceField(
        choices=DESTINATAIRE_CHOICES,
        widget=forms.RadioSelect,
        initial='ia',
        label="Qui doit traiter ce ticket ?",
    )

    class Meta:
        model = Ticket
        fields = ['titre', 'description', 'categorie', 'priorite']
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'form-control', 'list': 'hdTitreSuggestions', 'autocomplete': 'off',
                'placeholder': 'Ex : Impossible de me connecter au VPN'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 5,
                'placeholder': 'Décrivez le problème le plus précisément possible...'
            }),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'priorite': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'titre': 'Titre du problème',
            'description': 'Description détaillée',
            'categorie': 'Catégorie',
            'priorite': 'Priorité',
        }


class CommentaireForm(forms.ModelForm):
    """Formulaire d'ajout d'un commentaire sur un ticket existant."""
    class Meta:
        model = Commentaire
        fields = ['contenu']
        widgets = {
            'contenu': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 2,
                'placeholder': 'Ajouter un commentaire...'
            }),
        }
        labels = {'contenu': ''}


class CategorieForm(forms.ModelForm):
    """Formulaire de gestion des catégories, réservé à l'administrateur."""
    class Meta:
        model = Categorie
        fields = ['nom', 'description', 'icone']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'icone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'bi-tag'}),
        }
        labels = {'nom': 'Nom', 'description': 'Description', 'icone': 'Icône (Bootstrap Icons)'}
