from django import forms
from .models import User


class UtilisateurForm(forms.ModelForm):
    """
    Formulaire utilisé par l'administrateur pour créer/modifier un compte,
    depuis l'interface Help Desk (pas depuis /admin/).
    Le mot de passe est un champ à part (pas un champ direct du modèle) :
    - obligatoire à la création (vérifié dans la vue)
    - facultatif en modification (laisser vide = mot de passe inchangé)
    """
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'}),
        required=False,
        label="Mot de passe",
        help_text="En modification, laissez vide pour ne pas changer le mot de passe."
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'service', 'telephone', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'service': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'username': 'Identifiant', 'first_name': 'Prénom', 'last_name': 'Nom',
            'email': 'Email', 'role': 'Rôle', 'service': 'Service / Département',
            'telephone': 'Téléphone', 'is_active': 'Compte actif',
        }
