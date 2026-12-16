# Gestion de Tournoi de Football — Tableau de bord

Application web de gestion de tournoi de football : équipes, joueurs, matchs,
classement automatique et statistiques. Le tableau de bord (Bootstrap 5)
communique avec une base de données **Supabase** (PostgreSQL) : toutes les
données affichées proviennent de la base réelle, rien n'est simulé.

Le projet contient également un **backend Django 4.2 + Django REST Framework
complet** (dossier `backend/`) qui implémente exactement les mêmes règles
métier, les mêmes modèles et les mêmes endpoints REST — il constitue la
version « API Django » du même produit.

## Démarrage rapide (application fonctionnelle)

Aucune configuration n'est nécessaire : l'application est prête.

```bash
npm install
npm start
```

Le tableau de bord est disponible sur **http://localhost:3000**.

Lancer la vérification de bout en bout (12 tests contre la base réelle) :

```bash
npm test
```

## Fonctionnalités

- **Tableau de bord** : totaux (équipes, joueurs, matchs, matchs joués),
  derniers résultats, matchs à venir, top équipes, aperçu des points.
- **Équipes** : création, modification, suppression via modales, recherche
  par nom, filtre par ville, compteur de joueurs.
- **Joueurs** : CRUD complet, sélection d'équipe et de poste, recherche par
  nom, filtres par poste et par équipe.
- **Matchs** : création avec deux équipes différentes, saisie des scores,
  statut « Programmé » / « Joué », cartes de match attractives, filtres par
  statut, modification du résultat.
- **Classement** : table de championnat (Pos, Équipe, MJ, V, N, D, BP, BC,
  Diff, Pts), top 3 mis en valeur, calcul automatique côté base/serveur.
- **Statistiques** : buts totaux, moyenne par match, meilleure équipe,
  meilleure attaque, meilleure défense, répartition des postes avec graphique.

## Règles métier (appliquées par la base de données)

- Une équipe compte au maximum **11 joueurs** (déclencheur SQL).
- Une équipe ne peut pas jouer contre elle-même.
- Les scores ne peuvent pas être négatifs.
- Deux équipes ne se rencontrent qu'**une seule fois**, quel que soit l'ordre
  domicile/extérieur (index unique sur la paire non ordonnée).
- Le nom d'une équipe est unique, insensible à la casse.
- Victoire : **3 points** · Nul : **1 point** · Défaite : **0 point**.
- Seuls les matchs « Joué » comptent pour le classement.
- Le classement est recalculé à chaque affichage : toute création,
  modification ou suppression de match met les statistiques à jour.

## Structure du projet

```
.
├── index.html                # Tableau de bord (SPA multi-pages)
├── css/styles.css            # Styles (sidebar navy, accents verts)
├── js/config.js              # Configuration Supabase
├── js/api.js                 # Couche d'accès aux données
├── js/app.js                 # Logique des 6 pages
├── server.js                 # Serveur statique Node
├── verify_frontend_data.js   # Vérification de bout en bout
├── supabase/migrations/      # Schéma SQL (tables, contraintes, RLS)
├── backend/                  # Backend Django + DRF (référence)
│   ├── config/               # Réglages Django
│   ├── tournament/           # Modèles, serializers, vues, forms, tests
│   ├── requirements.txt
│   └── manage.py
├── Dockerfile
└── docker-compose.yml
```

## Backend Django (référence technique)

Le dossier `backend/` contient l'implémentation Django 4.2 complète :
modèles `Equipe`, `Joueur`, `Match`, serializers DRF, ViewSets avec filtres
et recherche, formulaires Django, administration configurée et **46 tests
unitaires** couvrant le classement, les statistiques et toutes les règles de
validation.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py test           # 46 tests
python manage.py runserver      # http://127.0.0.1:8000
```

Le backend Django sert également le tableau de bord : avec le serveur lancé,
ouvrez http://127.0.0.1:8000/ (les pages `css/` et `js/` du dashboard sont
servies depuis la racine du projet).

### Endpoints REST Django

| Méthode | Endpoint | Description |
|---|---|---|
| GET/POST | `/api/equipes/` | Liste / création d'équipes |
| GET/PUT/DELETE | `/api/equipes/{id}/` | Détail / modification / suppression |
| GET | `/api/equipes/{id}/joueurs/` | Joueurs d'une équipe |
| GET | `/api/equipes/{id}/statistiques/` | Statistiques d'une équipe |
| GET/POST | `/api/joueurs/` | Liste / création de joueurs |
| GET/PUT/DELETE | `/api/joueurs/{id}/` | Détail / modification / suppression |
| GET/POST | `/api/matchs/` | Liste / création de matchs |
| PUT/DELETE | `/api/matchs/{id}/` | Modification / suppression |
| GET | `/api/classement/` | Classement calculé |
| GET | `/api/statistiques/` | Statistiques globales |
| GET | `/api/recherche/` | Recherche avancée (`?q=`, `?ville=`, `?poste=`) |

Filtres disponibles : `?ville=` (équipes), `?poste=` et `?equipe=` (joueurs),
`?statut=` et `?equipe=` (matchs), `?search=` (recherche par nom).

## Docker (optionnel)

```bash
docker compose up --build
```

Le tableau de bord est alors servi sur http://localhost:3000.
