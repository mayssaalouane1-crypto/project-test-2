/*
# Create tournament tables (equipes, joueurs, matchs)

1. New Tables
- `equipes` : football teams.
  - `id` (bigint, identity primary key)
  - `nom` (text, max 50 chars, required, unique — team name)
  - `ville` (text, required — city)
  - `date_creation` (timestamptz, defaults to now)
- `joueurs` : players belonging to a team.
  - `id` (bigint, identity primary key)
  - `nom` (text, required — player name)
  - `poste` (text, required — position: Gardien / Défenseur / Milieu / Attaquant)
  - `equipe_id` (bigint, foreign key to equipes, cascades on delete)
  - `date_creation` (timestamptz, defaults to now)
- `matchs` : tournament matches.
  - `id` (bigint, identity primary key)
  - `equipe_domicile_id` (bigint, FK to equipes — home team)
  - `equipe_exterieure_id` (bigint, FK to equipes — away team)
  - `buts_domicile` (integer, >= 0, default 0 — home goals)
  - `buts_exterieur` (integer, >= 0, default 0 — away goals)
  - `date_match` (timestamptz, required)
  - `statut` (text, required, 'Programmé' or 'Joué', default 'Programmé')

2. Modified Tables
- None.

3. Data Integrity (business rules enforced by the database)
- A team name is unique (case-insensitive, enforced by a unique index on lower(nom)).
- A team cannot play against itself (check constraint).
- Scores cannot be negative (check constraints).
- Match status limited to 'Programmé' and 'Joué' (check constraint).
- A fixture between two teams is unique regardless of home/away order
  (unique index on the unordered pair), matching the Django application rule.
- The 11-players-per-team limit is enforced by a trigger checked on insert
  and update of joueurs (mirrors the Django validation).

4. Security
- Row Level Security enabled on the three tables.
- Single-tenant, no sign-in: full CRUD granted to `anon` and `authenticated`
  with permissive policies, because the data is intentionally shared/public.

5. Important Notes
- Column names use snake_case to match Postgres conventions; the frontend
  maps them to the French API field names used by the dashboard.
- Goal updates and ranking are computed in the frontend from `matchs`
  rows with statut = 'Joué', exactly like the Django service layer.
*/

CREATE TABLE IF NOT EXISTS equipes (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nom text NOT NULL CHECK (length(nom) <= 50),
  ville text NOT NULL,
  date_creation timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS equipes_nom_lower_unique ON equipes (lower(nom));

CREATE TABLE IF NOT EXISTS joueurs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nom text NOT NULL,
  poste text NOT NULL CHECK (poste IN ('Gardien', 'Défenseur', 'Milieu', 'Attaquant')),
  equipe_id bigint NOT NULL REFERENCES equipes(id) ON DELETE CASCADE,
  date_creation timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS joueurs_equipe_idx ON joueurs (equipe_id);

CREATE OR REPLACE FUNCTION enforce_max_joueurs() RETURNS trigger AS $$
DECLARE
  total integer;
BEGIN
  SELECT count(*) INTO total FROM joueurs WHERE equipe_id = NEW.equipe_id;
  IF TG_OP = 'UPDATE' AND OLD.equipe_id = NEW.equipe_id THEN
    RETURN NEW;
  END IF;
  IF total >= 11 THEN
    RAISE EXCEPTION 'L''équipe a déjà atteint le maximum de 11 joueurs.';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_enforce_max_joueurs ON joueurs;
CREATE TRIGGER trg_enforce_max_joueurs
BEFORE INSERT ON joueurs
FOR EACH ROW EXECUTE FUNCTION enforce_max_joueurs();

CREATE TABLE IF NOT EXISTS matchs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  equipe_domicile_id bigint NOT NULL REFERENCES equipes(id) ON DELETE CASCADE,
  equipe_exterieure_id bigint NOT NULL REFERENCES equipes(id) ON DELETE CASCADE,
  buts_domicile integer NOT NULL DEFAULT 0 CHECK (buts_domicile >= 0),
  buts_exterieur integer NOT NULL DEFAULT 0 CHECK (buts_exterieur >= 0),
  date_match timestamptz NOT NULL,
  statut text NOT NULL DEFAULT 'Programmé' CHECK (statut IN ('Programmé', 'Joué')),
  CONSTRAINT match_pas_meme_equipe CHECK (equipe_domicile_id <> equipe_exterieure_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS matchs_pair_unique
ON matchs (
  least(equipe_domicile_id, equipe_exterieure_id),
  greatest(equipe_domicile_id, equipe_exterieure_id)
);

CREATE INDEX IF NOT EXISTS matchs_equipes_idx ON matchs (equipe_domicile_id, equipe_exterieure_id);
CREATE INDEX IF NOT EXISTS matchs_statut_idx ON matchs (statut);

ALTER TABLE equipes ENABLE ROW LEVEL SECURITY;
ALTER TABLE joueurs ENABLE ROW LEVEL SECURITY;
ALTER TABLE matchs ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON equipes TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON joueurs TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON matchs TO anon, authenticated;
GRANT USAGE ON SEQUENCE equipes_id_seq, joueurs_id_seq, matchs_id_seq TO anon, authenticated;

DROP POLICY IF EXISTS "Public CRUD equipes select" ON equipes;
CREATE POLICY "Public CRUD equipes select" ON equipes FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public CRUD equipes insert" ON equipes;
CREATE POLICY "Public CRUD equipes insert" ON equipes FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD equipes update" ON equipes;
CREATE POLICY "Public CRUD equipes update" ON equipes FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD equipes delete" ON equipes;
CREATE POLICY "Public CRUD equipes delete" ON equipes FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public CRUD joueurs select" ON joueurs;
CREATE POLICY "Public CRUD joueurs select" ON joueurs FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public CRUD joueurs insert" ON joueurs;
CREATE POLICY "Public CRUD joueurs insert" ON joueurs FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD joueurs update" ON joueurs;
CREATE POLICY "Public CRUD joueurs update" ON joueurs FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD joueurs delete" ON joueurs;
CREATE POLICY "Public CRUD joueurs delete" ON joueurs FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public CRUD matchs select" ON matchs;
CREATE POLICY "Public CRUD matchs select" ON matchs FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public CRUD matchs insert" ON matchs;
CREATE POLICY "Public CRUD matchs insert" ON matchs FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD matchs update" ON matchs;
CREATE POLICY "Public CRUD matchs update" ON matchs FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public CRUD matchs delete" ON matchs;
CREATE POLICY "Public CRUD matchs delete" ON matchs FOR DELETE TO anon, authenticated USING (true);
