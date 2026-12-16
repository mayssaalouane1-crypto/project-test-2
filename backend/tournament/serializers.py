"""Serializers DRF pour l'application tournoi."""
from django.db.models import Q
from rest_framework import serializers

from .models import Equipe, Joueur, Match, validate_max_players
from django.core.exceptions import ValidationError


class JoueurSerializer(serializers.ModelSerializer):
    equipe_nom = serializers.CharField(source='equipe.nom', read_only=True)

    class Meta:
        model = Joueur
        fields = ['id', 'nom', 'poste', 'equipe', 'equipe_nom', 'date_creation']
        read_only_fields = ['id', 'date_creation']

    def validate_equipe(self, value):
        exclude_pk = self.instance.pk if self.instance else None
        try:
            validate_max_players(value, exclude_pk=exclude_pk)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate(self, attrs):
        poste = attrs.get('poste', getattr(self.instance, 'poste', None))
        if poste not in ('Gardien', 'Défenseur', 'Milieu', 'Attaquant'):
            raise serializers.ValidationError(
                {'poste': "Le poste doit être l'un des suivants : "
                          "Gardien, Défenseur, Milieu, Attaquant."}
            )
        return attrs


class EquipeSerializer(serializers.ModelSerializer):
    nombre_joueurs = serializers.IntegerField(source='joueurs.count', read_only=True)

    class Meta:
        model = Equipe
        fields = ['id', 'nom', 'ville', 'date_creation', 'nombre_joueurs']
        read_only_fields = ['id', 'date_creation']

    def validate_nom(self, value):
        qs = Equipe.objects.filter(nom__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Une équipe avec ce nom existe déjà.")
        return value

    def validate_ville(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("La ville est obligatoire.")
        return value.strip()


class MatchSerializer(serializers.ModelSerializer):
    equipe_domicile_nom = serializers.CharField(source='equipe_domicile.nom', read_only=True)
    equipe_exterieure_nom = serializers.CharField(source='equipe_exterieure.nom', read_only=True)

    class Meta:
        model = Match
        fields = [
            'id', 'equipe_domicile', 'equipe_domicile_nom',
            'equipe_exterieure', 'equipe_exterieure_nom',
            'buts_domicile', 'buts_exterieur', 'date_match', 'statut',
        ]
        read_only_fields = ['id']

    def validate(self, attrs):
        domicile = attrs.get('equipe_domicile', getattr(self.instance, 'equipe_domicile', None))
        exterieure = attrs.get('equipe_exterieure', getattr(self.instance, 'equipe_exterieure', None))

        if domicile and exterieure and domicile.pk == exterieure.pk:
            raise serializers.ValidationError(
                "Une équipe ne peut pas jouer contre elle-même."
            )

        if domicile and exterieure:
            qs = Match.objects.filter(
                (Q(equipe_domicile=domicile) & Q(equipe_exterieure=exterieure)) |
                (Q(equipe_domicile=exterieure) & Q(equipe_exterieure=domicile))
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Ces deux équipes se sont déjà affrontées dans ce tournoi."
                )

        statut = attrs.get('statut', getattr(self.instance, 'statut', 'Programmé'))
        if statut not in ('Programmé', 'Joué'):
            raise serializers.ValidationError(
                {'statut': "Le statut doit être « Programmé » ou « Joué »."}
            )
        return attrs


class EquipeStatistiquesSerializer(serializers.Serializer):
    """Statistiques détaillées d'une équipe."""
    equipe_id = serializers.IntegerField()
    nom = serializers.CharField()
    ville = serializers.CharField()
    matchs_joues = serializers.IntegerField()
    victoires = serializers.IntegerField()
    nuls = serializers.IntegerField()
    defaites = serializers.IntegerField()
    buts_marques = serializers.IntegerField()
    buts_encaisses = serializers.IntegerField()
    difference_buts = serializers.IntegerField()
    points = serializers.IntegerField()
    forme = serializers.ListField(child=serializers.CharField())


class ClassementSerializer(serializers.Serializer):
    position = serializers.IntegerField()
    equipe_id = serializers.IntegerField()
    nom = serializers.CharField()
    ville = serializers.CharField()
    matchs_joues = serializers.IntegerField()
    victoires = serializers.IntegerField()
    nuls = serializers.IntegerField()
    defaites = serializers.IntegerField()
    buts_marques = serializers.IntegerField()
    buts_encaisses = serializers.IntegerField()
    difference_buts = serializers.IntegerField()
    points = serializers.IntegerField()


class StatistiquesGeneralesSerializer(serializers.Serializer):
    total_equipes = serializers.IntegerField()
    total_joueurs = serializers.IntegerField()
    total_matchs = serializers.IntegerField()
    matchs_joues = serializers.IntegerField()
    total_buts = serializers.IntegerField()
    moyenne_buts_par_match = serializers.FloatField()
    meilleure_attaque = serializers.DictField(allow_null=True)
    meilleure_defense = serializers.DictField(allow_null=True)
    equipe_plus_titre = serializers.DictField(allow_null=True)
    repartition_postes = serializers.DictField()
