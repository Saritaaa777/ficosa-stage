from django import forms
from .models import ReponseAutomatique


class ReponseAutomatiqueForm(forms.ModelForm):
    class Meta:
        model = ReponseAutomatique
        fields = ['question', 'mots_cles', 'solution', 'categorie', 'actif']
        widgets = {
            'question': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': 'Ex : Mot de passe oublié'
            }),
            'mots_cles': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': 'mot de passe, password, connexion'
            }),
            'solution': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'question': 'Question / Problème type', 'mots_cles': 'Mots-clés déclencheurs',
            'solution': 'Solution suggérée', 'categorie': 'Catégorie associée', 'actif': 'Active',
        }
