"""Formulaires Django pour l'application tournoi."""
from django import forms

from .models import POSTE_CHOICES, Equipe, Joueur, Match


class EquipeForm(forms.ModelForm):
    class Meta:
        model = Equipe
        fields = ['nom', 'ville']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 50}),
            'ville': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 100}),
        }

    def clean_nom(self):
        nom = self.cleaned_data.get('nom', '').strip()
        if not nom:
            raise forms.ValidationError("Le nom de l'équipe est obligatoire.")
        qs = Equipe.objects.filter(nom__iexact=nom)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Une équipe avec ce nom existe déjà.")
        return nom

    def clean_ville(self):
        ville = self.cleaned_data.get('ville', '').strip()
        if not ville:
            raise forms.ValidationError("La ville est obligatoire.")
        return ville


class JoueurForm(forms.ModelForm):
    equipe = forms.ModelChoiceField(
        queryset=Equipe.objects.all(),
        label="Équipe",
        error_messages={'required': "Veuillez sélectionner une équipe."},
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    poste = forms.ChoiceField(
        choices=POSTE_CHOICES,
        label="Poste",
        error_messages={'required': "Veuillez sélectionner un poste."},
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Joueur
        fields = ['nom', 'poste', 'equipe']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 100}),
        }

    def clean_nom(self):
        nom = self.cleaned_data.get('nom', '').strip()
        if not nom:
            raise forms.ValidationError("Le nom du joueur est obligatoire.")
        return nom

    def clean(self):
        cleaned = super().clean()
        equipe = cleaned.get('equipe')
        if equipe:
            from .models import validate_max_players
            try:
                validate_max_players(equipe, exclude_pk=self.instance.pk)
            except Exception as exc:
                messages = getattr(exc, 'messages', None) or [str(exc)]
                raise forms.ValidationError(messages)
        return cleaned


class MatchForm(forms.ModelForm):
    equipe_domicile = forms.ModelChoiceField(
        queryset=Equipe.objects.all(),
        label="Équipe domicile",
        error_messages={'required': "Veuillez sélectionner l'équipe domicile."},
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    equipe_exterieure = forms.ModelChoiceField(
        queryset=Equipe.objects.all(),
        label="Équipe extérieure",
        error_messages={'required': "Veuillez sélectionner l'équipe extérieure."},
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    statut = forms.ChoiceField(
        choices=Match.STATUT_CHOICES,
        label="Statut",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Match
        fields = [
            'equipe_domicile', 'equipe_exterieure',
            'buts_domicile', 'buts_exterieur', 'date_match', 'statut',
        ]
        widgets = {
            'buts_domicile': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'buts_exterieur': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'date_match': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
        }

    def clean(self):
        cleaned = super().clean()
        domicile = cleaned.get('equipe_domicile')
        exterieure = cleaned.get('equipe_exterieure')
        if domicile and exterieure:
            if domicile.pk == exterieure.pk:
                raise forms.ValidationError("Une équipe ne peut pas jouer contre elle-même.")
            from django.db.models import Q
            qs = Match.objects.filter(
                (Q(equipe_domicile=domicile) & Q(equipe_exterieure=exterieure)) |
                (Q(equipe_domicile=exterieure) & Q(equipe_exterieure=domicile))
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("Ces deux équipes se sont déjà affrontées dans ce tournoi.")
        return cleaned
