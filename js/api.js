/* ===== Couche d'accès aux données — Supabase ===== */

const SUPABASE_URL = window.SUPABASE_URL;
const SUPABASE_ANON_KEY = window.SUPABASE_ANON_KEY;

if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
  throw new Error("Configuration Supabase manquante.");
}

const db = window.supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY);

const TABLES = { equipes: 'equipes', joueurs: 'joueurs', matchs: 'matchs' };

const POSTES = ['Gardien', 'Défenseur', 'Milieu', 'Attaquant'];

function extractError(error) {
  if (!error) return "Une erreur est survenue.";
  let message = error.message || String(error);
  if (message.includes('maximum de 11')) return message;
  if (message.includes('match_pas_meme_equipe') || message.includes('duplicate key') && message.includes('matchs_pair_unique')) {
    return "Ces deux équipes se sont déjà affrontées dans ce tournoi.";
  }
  if (message.includes('equipes_nom_lower_unique')) {
    return "Une équipe avec ce nom existe déjà.";
  }
  return message;
}

/* ---------- Transformation lignes -> objets "API" ---------- */
function mapEquipe(row) {
  return {
    id: row.id,
    nom: row.nom,
    ville: row.ville,
    date_creation: row.date_creation,
    nombre_joueurs: row.joueurs ? row.joueurs[0]?.count ?? 0 : 0,
  };
}

function mapJoueur(row) {
  return {
    id: row.id,
    nom: row.nom,
    poste: row.poste,
    equipe: row.equipe_id,
    equipe_nom: row.equipes ? row.equipes.nom : '',
    date_creation: row.date_creation,
  };
}

function mapMatch(row) {
  return {
    id: row.id,
    equipe_domicile: row.equipe_domicile_id,
    equipe_domicile_nom: row.equipe_domicile ? row.equipe_domicile.nom : '',
    equipe_exterieure: row.equipe_exterieure_id,
    equipe_exterieure_nom: row.equipe_exterieure ? row.equipe_exterieure.nom : '',
    buts_domicile: row.buts_domicile,
    buts_exterieur: row.buts_exterieur,
    date_match: row.date_match,
    statut: row.statut,
  };
}

/* ---------- API Équipes ---------- */
const EquipesAPI = {
  async list(params = '') {
    const query = new URLSearchParams(params);
    const search = query.get('search');
    const ville = query.get('ville');

    let request = db.from('equipes').select('id, nom, ville, date_creation, joueurs(count)');
    if (search) request = request.or(`nom.ilike.%${search}%,ville.ilike.%${search}%`);
    if (ville) request = request.ilike('ville', `%${ville}%`);
    request = request.order('nom', { ascending: true });

    const { data, error } = await request;
    if (error) throw { detail: extractError(error) };
    return { results: (data || []).map(mapEquipe) };
  },

  async create(data) {
    const { error } = await db.from('equipes').insert({ nom: data.nom, ville: data.ville });
    if (error) throw { detail: extractError(error) };
  },

  async update(id, data) {
    const { error } = await db.from('equipes').update({ nom: data.nom, ville: data.ville }).eq('id', id);
    if (error) throw { detail: extractError(error) };
  },

  async delete(id) {
    const { data: matchs } = await db.from('matchs').select('id')
      .or(`equipe_domicile_id.eq.${id},equipe_exterieure_id.eq.${id}`).limit(1);
    if (matchs && matchs.length) {
      throw { detail: "Impossible de supprimer cette équipe : elle participe à des matchs." };
    }
    const { error } = await db.from('equipes').delete().eq('id', id);
    if (error) throw { detail: extractError(error) };
  },

  async joueurs(equipeId) {
    const { data, error } = await db.from('joueurs').select('id, nom, poste, equipe_id, date_creation, equipes(nom)').eq('equipe_id', equipeId);
    if (error) throw { detail: extractError(error) };
    return (data || []).map(mapJoueur);
  },

  async statistiques(equipeId) {
    const classement = await StatsAPI.classement();
    const ligne = classement.find(r => r.equipe_id === equipeId);
    const equipe = (await this.list()).results.find(e => e.id === equipeId);
    if (!ligne || !equipe) throw { detail: "Équipe introuvable." };
    return { ...ligne, forme: ligne.forme || [] };
  },
};

/* ---------- API Joueurs ---------- */
const JoueursAPI = {
  async list(params = '') {
    const query = new URLSearchParams(params);
    const search = query.get('search');
    const poste = query.get('poste');
    const equipe = query.get('equipe');

    let request = db.from('joueurs').select('id, nom, poste, equipe_id, date_creation, equipes(nom)');
    if (search) request = request.ilike('nom', `%${search}%`);
    if (poste) request = request.eq('poste', poste);
    if (equipe) request = request.eq('equipe_id', equipe);
    request = request.order('nom', { ascending: true });

    const { data, error } = await request;
    if (error) throw { detail: extractError(error) };
    return { results: (data || []).map(mapJoueur) };
  },

  async create(data) {
    const { error } = await db.from('joueurs').insert({
      nom: data.nom, poste: data.poste, equipe_id: data.equipe,
    });
    if (error) throw { detail: extractError(error) };
  },

  async update(id, data) {
    const { error } = await db.from('joueurs').update({
      nom: data.nom, poste: data.poste, equipe_id: data.equipe,
    }).eq('id', id);
    if (error) throw { detail: extractError(error) };
  },

  async delete(id) {
    const { error } = await db.from('joueurs').delete().eq('id', id);
    if (error) throw { detail: extractError(error) };
  },
};

/* ---------- API Matchs ---------- */
const MatchsAPI = {
  async list(params = '') {
    const query = new URLSearchParams(params);
    const statut = query.get('statut');
    const equipe = query.get('equipe');

    let request = db.from('matchs').select(`
      id, equipe_domicile_id, equipe_exterieure_id,
      buts_domicile, buts_exterieur, date_match, statut,
      equipe_domicile:equipes!matchs_equipe_domicile_id_fkey(nom),
      equipe_exterieure:equipes!matchs_equipe_exterieure_id_fkey(nom)
    `);
    if (statut) request = request.eq('statut', statut);
    if (equipe) request = request.or(`equipe_domicile_id.eq.${equipe},equipe_exterieure_id.eq.${equipe}`);
    request = request.order('date_match', { ascending: false });

    const { data, error } = await request;
    if (error) throw { detail: extractError(error) };
    return { results: (data || []).map(mapMatch) };
  },

  async create(data) {
    const { error } = await db.from('matchs').insert({
      equipe_domicile_id: data.equipe_domicile,
      equipe_exterieure_id: data.equipe_exterieure,
      buts_domicile: data.buts_domicile,
      buts_exterieur: data.buts_exterieur,
      date_match: data.date_match,
      statut: data.statut,
    });
    if (error) throw { detail: extractError(error) };
  },

  async update(id, data) {
    const { error } = await db.from('matchs').update({
      equipe_domicile_id: data.equipe_domicile,
      equipe_exterieure_id: data.equipe_exterieure,
      buts_domicile: data.buts_domicile,
      buts_exterieur: data.buts_exterieur,
      date_match: data.date_match,
      statut: data.statut,
    }).eq('id', id);
    if (error) throw { detail: extractError(error) };
  },

  async delete(id) {
    const { error } = await db.from('matchs').delete().eq('id', id);
    if (error) throw { detail: extractError(error) };
  },
};

/* ---------- API Classement / Statistiques / Recherche ---------- */
const StatsAPI = {
  async classement() {
    const [{ data: equipes, error: errE }, { data: matchs, error: errM }] = await Promise.all([
      db.from('equipes').select('id, nom, ville').order('nom'),
      db.from('matchs').select('equipe_domicile_id, equipe_exterieure_id, buts_domicile, buts_exterieur, date_match').eq('statut', 'Joué').order('date_match', { ascending: true }),
    ]);
    if (errE) throw { detail: extractError(errE) };
    if (errM) throw { detail: extractError(errM) };

    const table = new Map((equipes || []).map(e => [e.id, {
      equipe_id: e.id, nom: e.nom, ville: e.ville,
      matchs_joues: 0, victoires: 0, nuls: 0, defaites: 0,
      buts_marques: 0, buts_encaisses: 0, difference_buts: 0, points: 0, forme: [],
    }]));

    for (const m of matchs || []) {
      const dom = table.get(m.equipe_domicile_id);
      const ext = table.get(m.equipe_exterieure_id);
      if (!dom || !ext) continue;
      for (const [entry, bp, bc] of [[dom, m.buts_domicile, m.buts_exterieur], [ext, m.buts_exterieur, m.buts_domicile]]) {
        entry.matchs_joues += 1;
        entry.buts_marques += bp;
        entry.buts_encaisses += bc;
        entry.difference_buts = entry.buts_marques - entry.buts_encaisses;
        if (bp > bc) { entry.victoires += 1; entry.points += 3; entry.forme.push('V'); }
        else if (bp === bc) { entry.nuls += 1; entry.points += 1; entry.forme.push('N'); }
        else { entry.defaites += 1; entry.forme.push('D'); }
      }
    }

    const classement = [...table.values()].sort((a, b) =>
      b.points - a.points || b.difference_buts - a.difference_buts || b.buts_marques - a.buts_marques || a.nom.localeCompare(b.nom)
    );
    classement.forEach((row, i) => { row.position = i + 1; });
    return classement;
  },

  async statistiques() {
    const [classement, { results: equipes }, { results: joueurs }, { results: matchs }] = await Promise.all([
      this.classement(),
      EquipesAPI.list(),
      JoueursAPI.list(),
      MatchsAPI.list(),
    ]);

    const joues = matchs.filter(m => m.statut === 'Joué');
    const total_buts = joues.reduce((sum, m) => sum + m.buts_domicile + m.buts_exterieur, 0);
    const moyenne = joues.length ? Math.round(total_buts / joues.length * 100) / 100 : 0.0;

    const actives = classement.filter(r => r.matchs_joues > 0);
    const meilleure_attaque = actives.length ? [...actives].sort((a, b) => b.buts_marques - a.buts_marques || b.points - a.points)[0] : null;
    const meilleure_defense = actives.length ? [...actives].sort((a, b) => a.buts_encaisses - b.buts_encaisses || b.points - a.points)[0] : null;
    const equipe_plus_titre = actives.length ? actives[0] : null;

    const repartition_postes = {};
    for (const j of joueurs) repartition_postes[j.poste] = (repartition_postes[j.poste] || 0) + 1;

    return {
      total_equipes: equipes.length,
      total_joueurs: joueurs.length,
      total_matchs: matchs.length,
      matchs_joues: joues.length,
      total_buts,
      moyenne_buts_par_match: moyenne,
      meilleure_attaque: meilleure_attaque ? { nom: meilleure_attaque.nom, buts_marques: meilleure_attaque.buts_marques } : null,
      meilleure_defense: meilleure_defense ? { nom: meilleure_defense.nom, buts_encaisses: meilleure_defense.buts_encaisses } : null,
      equipe_plus_titre: equipe_plus_titre ? { nom: equipe_plus_titre.nom, points: equipe_plus_titre.points } : null,
      repartition_postes,
    };
  },

  async recherche(q = '', ville = '', poste = '') {
    const [equipesRes, joueursRes] = await Promise.all([
      EquipesAPI.list(ville ? `ville=${encodeURIComponent(ville)}` : (q ? `search=${encodeURIComponent(q)}` : '')),
      JoueursAPI.list(poste ? `poste=${encodeURIComponent(poste)}` : (q ? `search=${encodeURIComponent(q)}` : '')),
    ]);
    return {
      equipes: equipesRes.results.map(e => ({ id: e.id, nom: e.nom, ville: e.ville })),
      joueurs: joueursRes.results.map(j => ({ id: j.id, nom: j.nom, poste: j.poste, equipe_nom: j.equipe_nom })),
    };
  },
};
