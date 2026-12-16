"""Tests unitaires Django pour l'application tournoi."""
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Equipe, Joueur, Match, validate_max_players
from .services import calculer_classement, statistiques_generales


class EquipeModelTests(TestCase):
    """Tests du modèle Équipe."""

    def test_creation_equipe(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        self.assertEqual(equipe.nom, "Paris FC")
        self.assertEqual(equipe.ville, "Paris")
        self.assertIsNotNone(equipe.date_creation)

    def test_nom_unique(self):
        Equipe.objects.create(nom="Paris FC", ville="Paris")
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            Equipe.objects.create(nom="Paris FC", ville="Lyon")

    def test_nom_obligatoire(self):
        equipe = Equipe(nom="", ville="Paris")
        with self.assertRaises(Exception):
            equipe.full_clean()

    def test_str_representation(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        self.assertEqual(str(equipe), "Paris FC")


class JoueurModelTests(TestCase):
    """Tests du modèle Joueur."""

    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Olympique Test", ville="Marseille")

    def test_creation_joueur(self):
        joueur = Joueur.objects.create(nom="Jean Dupont", poste="Attaquant", equipe=self.equipe)
        self.assertEqual(joueur.equipe, self.equipe)
        self.assertEqual(joueur.poste, "Attaquant")

    def test_relation_foreign_key(self):
        joueur = Joueur.objects.create(nom="Jean Dupont", poste="Milieu", equipe=self.equipe)
        self.assertIn(joueur, self.equipe.joueurs.all())

    def test_poste_choices(self):
        for poste in ('Gardien', 'Défenseur', 'Milieu', 'Attaquant'):
            joueur = Joueur(nom=f"J {poste}", poste=poste, equipe=self.equipe)
            joueur.full_clean()
            joueur.save()
            self.assertEqual(joueur.poste, poste)

    def test_poste_invalide(self):
        joueur = Joueur(nom="Test", poste="Bench", equipe=self.equipe)
        with self.assertRaises(Exception):
            joueur.full_clean()

    def test_maximum_11_joueurs(self):
        for i in range(11):
            joueur = Joueur(nom=f"Joueur {i}", poste="Milieu", equipe=self.equipe)
            joueur.full_clean()
            joueur.save()
        with self.assertRaises(ValidationError):
            validate_max_players(self.equipe)

    def test_maximum_11_via_full_clean(self):
        for i in range(11):
            Joueur.objects.create(nom=f"Joueur {i}", poste="Milieu", equipe=self.equipe)
        joueur = Joueur(nom="Joueur 12", poste="Gardien", equipe=self.equipe)
        with self.assertRaises(Exception):
            joueur.full_clean()


class MatchModelTests(TestCase):
    """Tests du modèle Match."""

    def setUp(self):
        self.equipe1 = Equipe.objects.create(nom="Équipe A", ville="Lyon")
        self.equipe2 = Equipe.objects.create(nom="Équipe B", ville="Nice")

    def test_creation_match(self):
        match = Match.objects.create(
            equipe_domicile=self.equipe1, equipe_exterieure=self.equipe2,
            buts_domicile=2, buts_exterieur=1,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        self.assertEqual(match.statut, "Joué")
        self.assertEqual(match.buts_domicile, 2)

    def test_equipe_contre_elle_meme(self):
        match = Match(
            equipe_domicile=self.equipe1, equipe_exterieure=self.equipe1,
            date_match="2025-06-01T15:00:00Z",
        )
        with self.assertRaises(Exception):
            match.full_clean()

    def test_pas_de_scores_negatifs(self):
        # PositiveIntegerField refuse les négatifs au niveau base de données :
        # on vérifie la contrainte via une insertion directe.
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Match.objects.create(
                    equipe_domicile=self.equipe1, equipe_exterieure=self.equipe2,
                    buts_domicile=-1, buts_exterieur=0,
                    date_match="2025-06-01T15:00:00Z", statut="Joué",
                )

    def test_pas_de_match_en_double(self):
        Match.objects.create(
            equipe_domicile=self.equipe1, equipe_exterieure=self.equipe2,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        doublon = Match(
            equipe_domicile=self.equipe2, equipe_exterieure=self.equipe1,
            date_match="2025-07-01T15:00:00Z",
        )
        with self.assertRaises(Exception):
            doublon.full_clean()


class ClassementTests(TestCase):
    """Tests du calcul automatique des points et du classement."""

    def setUp(self):
        self.a = Equipe.objects.create(nom="Alpha", ville="Lyon")
        self.b = Equipe.objects.create(nom="Bravo", ville="Nice")
        self.c = Equipe.objects.create(nom="Charlie", ville="Paris")

    def _match(self, dom, ext, bd, be):
        return Match.objects.create(
            equipe_domicile=dom, equipe_exterieure=ext,
            buts_domicile=bd, buts_exterieur=be,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )

    def test_calcul_points_victoire(self):
        self._match(self.a, self.b, 3, 1)
        classement = calculer_classement()
        alpha = next(r for r in classement if r['nom'] == 'Alpha')
        self.assertEqual(alpha['points'], 3)
        self.assertEqual(alpha['victoires'], 1)
        self.assertEqual(alpha['buts_marques'], 3)
        self.assertEqual(alpha['buts_encaisses'], 1)
        self.assertEqual(alpha['difference_buts'], 2)

    def test_calcul_points_nul(self):
        self._match(self.a, self.b, 1, 1)
        classement = calculer_classement()
        for nom in ('Alpha', 'Bravo'):
            row = next(r for r in classement if r['nom'] == nom)
            self.assertEqual(row['points'], 1)
            self.assertEqual(row['nuls'], 1)

    def test_defaite_zero_point(self):
        self._match(self.a, self.b, 2, 0)
        classement = calculer_classement()
        bravo = next(r for r in classement if r['nom'] == 'Bravo')
        self.assertEqual(bravo['points'], 0)
        self.assertEqual(bravo['defaites'], 1)

    def test_seuls_matchs_joues_comptent(self):
        Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            buts_domicile=5, buts_exterieur=0,
            date_match="2025-06-01T15:00:00Z", statut="Programmé",
        )
        classement = calculer_classement()
        for row in classement:
            self.assertEqual(row['matchs_joues'], 0)
            self.assertEqual(row['points'], 0)

    def test_ordre_classement(self):
        self._match(self.a, self.b, 2, 0)   # Alpha : 3 pts, diff +2
        self._match(self.c, self.b, 2, 0)   # Charlie : 3 pts, diff +2
        self._match(self.a, self.c, 1, 0)   # Alpha : 6 pts ; Charlie : 3, diff +1
        classement = calculer_classement()
        self.assertEqual(classement[0]['nom'], 'Alpha')
        self.assertEqual(classement[0]['points'], 6)
        self.assertEqual(classement[1]['nom'], 'Charlie')

    def test_departage_difference_buts(self):
        # Alpha et Charlie à 3 points, mais Alpha a une meilleure différence.
        self._match(self.a, self.b, 3, 0)
        self._match(self.c, self.b, 1, 0)
        classement = calculer_classement()
        self.assertEqual(classement[0]['nom'], 'Alpha')

    def test_mise_a_jour_match_recalcule(self):
        match = self._match(self.a, self.b, 0, 3)
        match.buts_domicile = 4
        match.buts_exterieur = 3
        match.save()
        classement = calculer_classement()
        alpha = next(r for r in classement if r['nom'] == 'Alpha')
        self.assertEqual(alpha['points'], 3)
        self.assertEqual(alpha['victoires'], 1)
        self.assertEqual(alpha['buts_marques'], 4)


class StatistiquesTests(TestCase):
    """Tests des statistiques générales."""

    def setUp(self):
        self.a = Equipe.objects.create(nom="Alpha", ville="Lyon")
        self.b = Equipe.objects.create(nom="Bravo", ville="Nice")

    def test_statistiques_vides(self):
        stats = statistiques_generales()
        self.assertEqual(stats['total_equipes'], 2)
        self.assertEqual(stats['total_matchs'], 0)
        self.assertEqual(stats['total_buts'], 0)
        self.assertEqual(stats['moyenne_buts_par_match'], 0.0)

    def test_statistiques_apres_match(self):
        Joueur.objects.create(nom="Joueur 1", poste="Gardien", equipe=self.a)
        Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            buts_domicile=2, buts_exterieur=1,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        stats = statistiques_generales()
        self.assertEqual(stats['matchs_joues'], 1)
        self.assertEqual(stats['total_buts'], 3)
        self.assertEqual(stats['moyenne_buts_par_match'], 3.0)
        self.assertEqual(stats['repartition_postes'].get('Gardien'), 1)


class EquipeAPITests(APITestCase):
    """Tests API des équipes."""

    def test_liste_equipes(self):
        Equipe.objects.create(nom="Paris FC", ville="Paris")
        response = self.client.get('/api/equipes/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data['count'], 1)

    def test_creation_equipe(self):
        response = self.client.post('/api/equipes/', {'nom': "Paris FC", 'ville': "Paris"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Equipe.objects.filter(nom="Paris FC").exists())

    def test_creation_equipe_nom_doublon(self):
        Equipe.objects.create(nom="Paris FC", ville="Paris")
        response = self.client.post('/api/equipes/', {'nom': "Paris FC", 'ville': "Lyon"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_detail_equipe(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        response = self.client.get(f'/api/equipes/{equipe.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nom'], "Paris FC")

    def test_modification_equipe(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        response = self.client.put(f'/api/equipes/{equipe.pk}/', {'nom': "Paris SG", 'ville': "Paris"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        equipe.refresh_from_db()
        self.assertEqual(equipe.nom, "Paris SG")

    def test_suppression_equipe(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        response = self.client.delete(f'/api/equipes/{equipe.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Equipe.objects.filter(pk=equipe.pk).exists())

    def test_suppression_equipe_avec_joueurs_refusee(self):
        equipe = Equipe.objects.create(nom="Paris FC", ville="Paris")
        Joueur.objects.create(nom="Joueur", poste="Milieu", equipe=equipe)
        response = self.client.delete(f'/api/equipes/{equipe.pk}/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filtre_ville(self):
        Equipe.objects.create(nom="Paris FC", ville="Paris")
        Equipe.objects.create(nom="Olympique", ville="Marseille")
        response = self.client.get('/api/equipes/?ville=Paris')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['ville'], 'Paris')


class JoueurAPITests(APITestCase):
    """Tests API des joueurs."""

    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Olympique Test", ville="Marseille")

    def test_creation_joueur(self):
        response = self.client.post('/api/joueurs/', {
            'nom': "Jean Dupont", 'poste': "Attaquant", 'equipe': self.equipe.pk,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_maximum_11_joueurs_api(self):
        for i in range(11):
            Joueur.objects.create(nom=f"Joueur {i}", poste="Milieu", equipe=self.equipe)
        response = self.client.post('/api/joueurs/', {
            'nom': "Joueur 12", 'poste': "Gardien", 'equipe': self.equipe.pk,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('11', str(response.data))

    def test_modification_ne_depassee_pas_la_limite(self):
        for i in range(11):
            Joueur.objects.create(nom=f"Joueur {i}", poste="Milieu", equipe=self.equipe)
        joueur = Joueur.objects.get(nom="Joueur 0")
        response = self.client.patch(f'/api/joueurs/{joueur.pk}/', {'nom': "Joueur 0 renommé"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filtre_poste(self):
        Joueur.objects.create(nom="Gardien 1", poste="Gardien", equipe=self.equipe)
        Joueur.objects.create(nom="Attaquant 1", poste="Attaquant", equipe=self.equipe)
        response = self.client.get('/api/joueurs/?poste=Gardien')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['poste'], 'Gardien')

    def test_filtre_equipe(self):
        autre = Equipe.objects.create(nom="Autre équipe", ville="Lyon")
        Joueur.objects.create(nom="Joueur A", poste="Milieu", equipe=self.equipe)
        Joueur.objects.create(nom="Joueur B", poste="Milieu", equipe=autre)
        response = self.client.get(f'/api/joueurs/?equipe={self.equipe.pk}')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['nom'], 'Joueur A')

    def test_joueurs_d_equipe_endpoint(self):
        Joueur.objects.create(nom="Joueur A", poste="Milieu", equipe=self.equipe)
        response = self.client.get(f'/api/equipes/{self.equipe.pk}/joueurs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class MatchAPITests(APITestCase):
    """Tests API des matchs."""

    def setUp(self):
        self.a = Equipe.objects.create(nom="Alpha", ville="Lyon")
        self.b = Equipe.objects.create(nom="Bravo", ville="Nice")
        self.c = Equipe.objects.create(nom="Charlie", ville="Paris")

    def _payload(self, dom=None, ext=None, bd=0, be=0, statut="Joué"):
        return {
            'equipe_domicile': (dom or self.a).pk,
            'equipe_exterieure': (ext or self.b).pk,
            'buts_domicile': bd, 'buts_exterieur': be,
            'date_match': "2025-06-01T15:00:00Z", 'statut': statut,
        }

    def test_creation_match(self):
        response = self.client.post('/api/matchs/', self._payload(bd=2, be=1), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Match.objects.count(), 1)

    def test_meme_equipe_refusee(self):
        response = self.client.post('/api/matchs/', self._payload(dom=self.a, ext=self.a), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_match_en_double_refuse(self):
        self.client.post('/api/matchs/', self._payload(), format='json')
        payload = self._payload(dom=self.b, ext=self.a, bd=1, be=2)
        response = self.client.post('/api/matchs/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('affrontées', str(response.data))

    def test_modification_score(self):
        match = Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        response = self.client.put(f'/api/matchs/{match.pk}/', self._payload(bd=3, be=0), format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        match.refresh_from_db()
        self.assertEqual(match.buts_domicile, 3)

    def test_filtre_statut(self):
        Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        Match.objects.create(
            equipe_domicile=self.b, equipe_exterieure=self.c,
            date_match="2025-07-01T15:00:00Z", statut="Programmé",
        )
        response = self.client.get('/api/matchs/?statut=Programmé')
        self.assertEqual(response.data['count'], 1)

    def test_suppression_match(self):
        match = Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        response = self.client.delete(f'/api/matchs/{match.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_statistiques_equipe_endpoint(self):
        Match.objects.create(
            equipe_domicile=self.a, equipe_exterieure=self.b,
            buts_domicile=2, buts_exterieur=1,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        response = self.client.get(f'/api/equipes/{self.a.pk}/statistiques/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['points'], 3)
        self.assertEqual(response.data['victoires'], 1)


class ClassementAPITests(APITestCase):
    """Tests de l'endpoint de classement."""

    def test_classement_vide(self):
        response = self.client.get('/api/classement/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_classement_avec_matchs(self):
        a = Equipe.objects.create(nom="Alpha", ville="Lyon")
        b = Equipe.objects.create(nom="Bravo", ville="Nice")
        Match.objects.create(
            equipe_domicile=a, equipe_exterieure=b,
            buts_domicile=2, buts_exterieur=1,
            date_match="2025-06-01T15:00:00Z", statut="Joué",
        )
        response = self.client.get('/api/classement/')
        self.assertEqual(response.data[0]['nom'], 'Alpha')
        self.assertEqual(response.data[0]['points'], 3)
        self.assertEqual(response.data[1]['nom'], 'Bravo')
