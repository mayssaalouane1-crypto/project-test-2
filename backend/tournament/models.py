"""Modèles de l'application tournoi."""
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


MAX_PLAYERS_PER_TEAM = 11


def validate_max_players(equipe, exclude_pk=None):
    """Vérifie qu'une équipe n'a pas déjà le nombre maximum de joueurs."""
    if equipe is None:
        return
    qs = equipe.joueurs
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.count() >= MAX_PLAYERS_PER_TEAM:
        raise ValidationError(
            f"L'équipe « {equipe.nom} » a déjà atteint le maximum de "
            f"{MAX_PLAYERS_PER_TEAM} joueurs."
        )


class Equipe(models.Model):
    nom = models.CharField(
        max_length=50, unique=True, verbose_name="Nom de l'équipe",
        error_messages={'unique': "Une équipe avec ce nom existe déjà."},
    )
    ville = models.CharField(max_length=100, verbose_name="Ville")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "Équipe"
        verbose_name_plural = "Équipes"
        ordering = ['nom']

    def __str__(self):
        return self.nom

    def clean(self):
        if self.nom:
            qs = Equipe.objects.filter(nom__iexact=self.nom)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({'nom': "Une équipe avec ce nom existe déjà."})


class Joueur(models.Model):
    POSTE_CHOICES = [
        ('Gardien', 'Gardien'),
        ('Défenseur', 'Défenseur'),
        ('Milieu', 'Milieu'),
        ('Attaquant', 'Attaquant'),
    ]

    nom = models.CharField(max_length=100, verbose_name="Nom du joueur")
    poste = models.CharField(max_length=20, choices=POSTE_CHOICES, verbose_name="Poste")
    equipe = models.ForeignKey(
        Equipe, on_delete=models.CASCADE, related_name='joueurs', verbose_name="Équipe"
    )
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "Joueur"
        verbose_name_plural = "Joueurs"
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.equipe.nom})"

    def clean(self):
        validate_max_players(self.equipe, exclude_pk=self.pk)


class Match(models.Model):
    STATUT_CHOICES = [
        ('Programmé', 'Programmé'),
        ('Joué', 'Joué'),
    ]

    equipe_domicile = models.ForeignKey(
        Equipe, on_delete=models.CASCADE, related_name='matchs_domicile',
        verbose_name="Équipe domicile"
    )
    equipe_exterieure = models.ForeignKey(
        Equipe, on_delete=models.CASCADE, related_name='matchs_exterieur',
        verbose_name="Équipe extérieure"
    )
    buts_domicile = models.PositiveIntegerField(default=0, verbose_name="Buts domicile")
    buts_exterieur = models.PositiveIntegerField(default=0, verbose_name="Buts extérieur")
    date_match = models.DateTimeField(verbose_name="Date du match")
    statut = models.CharField(
        max_length=20, choices=STATUT_CHOICES, default='Programmé', verbose_name="Statut"
    )

    class Meta:
        verbose_name = "Match"
        verbose_name_plural = "Matchs"
        ordering = ['-date_match']

    def __str__(self):
        return f"{self.equipe_domicile} {self.buts_domicile} - {self.buts_exterieur} {self.equipe_exterieure}"

    def clean(self):
        if self.equipe_domicile_id and self.equipe_domicile_id == self.equipe_exterieure_id:
            raise ValidationError("Une équipe ne peut pas jouer contre elle-même.")
        if self.equipe_domicile_id and self.equipe_exterieure_id:
            qs = Match.objects.filter(
                (Q(equipe_domicile=self.equipe_domicile) & Q(equipe_exterieure=self.equipe_exterieure)) |
                (Q(equipe_domicile=self.equipe_exterieure) & Q(equipe_exterieure=self.equipe_domicile))
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    "Ces deux équipes se sont déjà affrontées dans ce tournoi."
                )
