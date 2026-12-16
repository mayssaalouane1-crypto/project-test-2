"""Services métier : classement, statistiques et recherche avancée."""
from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q, Sum

from .models import Equipe, Joueur, Match


def _matchs_joues():
    return Match.objects.filter(statut='Joué')


def calculer_classement():
    """Calcule le classement complet à partir des matchs joués."""
    equipes = Equipe.objects.all()
    matchs = list(_matchs_joues().select_related('equipe_domicile', 'equipe_exterieure'))

    stats = {
        equipe.pk: {
            'equipe': equipe,
            'matchs_joues': 0,
            'victoires': 0,
            'nuls': 0,
            'defaites': 0,
            'buts_marques': 0,
            'buts_encaisses': 0,
            'forme': [],
        }
        for equipe in equipes
    }

    for match in matchs:
        dom = stats.get(match.equipe_domicile_id)
        ext = stats.get(match.equipe_exterieure_id)
        if not dom or not ext:
            continue
        for entry, bp, bc in ((dom, match.buts_domicile, match.buts_exterieur),
                              (ext, match.buts_exterieur, match.buts_domicile)):
            entry['matchs_joues'] += 1
            entry['buts_marques'] += bp
            entry['buts_encaisses'] += bc
            if bp > bc:
                entry['victoires'] += 1
                entry['points'] = entry.get('points', 0) + 3
                entry['forme'].append('V')
            elif bp == bc:
                entry['nuls'] += 1
                entry['points'] = entry.get('points', 0) + 1
                entry['forme'].append('N')
            else:
                entry['defaites'] += 1
                entry['forme'].append('D')

    classement = []
    for entry in stats.values():
        equipe = entry['equipe']
        bp = entry['buts_marques']
        bc = entry['buts_encaisses']
        points = sum(3 if r == 'V' else 1 if r == 'N' else 0 for r in entry['forme'])
        classement.append({
            'equipe_id': equipe.pk,
            'nom': equipe.nom,
            'ville': equipe.ville,
            'matchs_joues': entry['matchs_joues'],
            'victoires': entry['victoires'],
            'nuls': entry['nuls'],
            'defaites': entry['defaites'],
            'buts_marques': bp,
            'buts_encaisses': bc,
            'difference_buts': bp - bc,
            'points': points,
        })

    classement.sort(key=lambda row: (
        -row['points'],
        -row['difference_buts'],
        -row['buts_marques'],
        row['nom'],
    ))

    for position, row in enumerate(classement, start=1):
        row['position'] = position

    return classement


def statistiques_equipe(equipe):
    """Statistiques détaillées d'une équipe, avec les 5 derniers résultats."""
    classement = calculer_classement()
    ligne = next((row for row in classement if row['equipe_id'] == equipe.pk), None)
    base = ligne or {
        'matchs_joues': 0, 'victoires': 0, 'nuls': 0, 'defaites': 0,
        'buts_marques': 0, 'buts_encaisses': 0, 'difference_buts': 0,
    }
    matchs = list(_matchs_joues().filter(
        Q(equipe_domicile=equipe) | Q(equipe_exterieure=equipe)
    ).order_by('-date_match')[:5])

    forme = []
    for match in matchs:
        if match.equipe_domicile_id == equipe.pk:
            bp, bc = match.buts_domicile, match.buts_exterieur
        else:
            bp, bc = match.buts_exterieur, match.buts_domicile
        forme.append('V' if bp > bc else 'N' if bp == bc else 'D')

    return {
        'equipe_id': equipe.pk,
        'nom': equipe.nom,
        'ville': equipe.ville,
        **{k: base[k] for k in (
            'matchs_joues', 'victoires', 'nuls', 'defaites',
            'buts_marques', 'buts_encaisses', 'difference_buts',
        )},
        'points': (ligne or {}).get('points', 0),
        'forme': forme,
    }


def statistiques_generales():
    """Statistiques globales du tournoi."""
    total_equipes = Equipe.objects.count()
    total_joueurs = Joueur.objects.count()
    total_matchs = Match.objects.count()
    matchs_joues = _matchs_joues().count()
    total_buts = _matchs_joues().aggregate(
        total=Sum(F('buts_domicile') + F('buts_exterieur'))
    )['total'] or 0
    moyenne = round(total_buts / matchs_joues, 2) if matchs_joues else 0.0

    classement = calculer_classement()
    joueuses = [row for row in classement if row['matchs_joues'] > 0]

    meilleure_attaque = max(joueuses, key=lambda r: (r['buts_marques'], r['points']), default=None)
    meilleure_defense = min(joueuses, key=lambda r: (r['buts_encaisses'], r['matchs_joues']), default=None)
    equipe_plus_titre = max(joueuses, key=lambda r: (r['points'], r['difference_buts']), default=None)

    repartition_postes = dict(
        Joueur.objects.values('poste').annotate(total=Count('id')).values_list('poste', 'total')
    )

    def _mini(row, keys):
        if not row:
            return None
        return {k: row[k] for k in keys}

    return {
        'total_equipes': total_equipes,
        'total_joueurs': total_joueurs,
        'total_matchs': total_matchs,
        'matchs_joues': matchs_joues,
        'total_buts': total_buts,
        'moyenne_buts_par_match': moyenne,
        'meilleure_attaque': _mini(meilleure_attaque, ['nom', 'buts_marques']),
        'meilleure_defense': _mini(meilleure_defense, ['nom', 'buts_encaisses']),
        'equipe_plus_titre': _mini(equipe_plus_titre, ['nom', 'points']),
        'repartition_postes': repartition_postes,
    }


def recherche_avancee(query='', ville='', poste=''):
    """Recherche modulaire sur les équipes et les joueurs.

    Conçue pour pouvoir être remplacée par un moteur externe
    (par ex. Elasticsearch) sans changer les vues.
    """
    equipes_qs = Equipe.objects.all()
    joueurs_qs = Joueur.objects.select_related('equipe')

    if query:
        equipes_qs = equipes_qs.filter(
            Q(nom__icontains=query) | Q(ville__icontains=query)
        )
        joueurs_qs = joueurs_qs.filter(
            Q(nom__icontains=query) | Q(equipe__nom__icontains=query)
        )
    if ville:
        equipes_qs = equipes_qs.filter(ville__icontains=ville)
    if poste:
        joueurs_qs = joueurs_qs.filter(poste__iexact=poste)

    return {
        'equipes': list(equipes_qs.values('id', 'nom', 'ville')),
        'joueurs': list(joueurs_qs.values('id', 'nom', 'poste', 'equipe_id', 'equipe__nom')),
    }
