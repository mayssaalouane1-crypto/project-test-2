/* ===== Application frontend — Tournoi Manager ===== */

/* ---------- Utilitaires ---------- */
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

function formatDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' }) +
    ' · ' + d.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = String(str ?? '');
  return div.innerHTML;
}

function badgePoste(poste) {
  const classes = { 'Gardien': 'gardien', 'Défenseur': 'defenseur', 'Milieu': 'milieu', 'Attaquant': 'attaquant' };
  return `<span class="badge badge-poste ${classes[poste] || 'milieu'}">${escapeHtml(poste)}</span>`;
}

function badgeStatut(statut) {
  const cls = statut === 'Joué' ? 'joue' : 'programme';
  return `<span class="badge badge-statut ${cls}">${escapeHtml(statut)}</span>`;
}

function diffCell(diff) {
  const cls = diff > 0 ? 'diff-positive' : diff < 0 ? 'diff-negative' : 'diff-zero';
  const sign = diff > 0 ? '+' : '';
  return `<span class="${cls}">${sign}${diff}</span>`;
}

function showError(el, message) {
  el.textContent = message;
  el.classList.remove('d-none');
}

function hideError(el) {
  el.classList.add('d-none');
}

function emptyState(message = "Aucune donnée disponible.") {
  return `<div class="empty-state"><i class="bi bi-inbox me-2"></i>${escapeHtml(message)}</div>`;
}

/* ---------- Modale de suppression ---------- */
let suppressionCallback = null;
const modalSuppression = new bootstrap.Modal($('#modalSuppression'));

function demanderSuppression(texte, callback) {
  $('#texteSuppression').textContent = texte;
  suppressionCallback = callback;
  modalSuppression.show();
}

$('#btnConfirmerSuppression').addEventListener('click', async () => {
  if (suppressionCallback) await suppressionCallback();
  suppressionCallback = null;
  modalSuppression.hide();
});

/* ---------- État partagé ---------- */
let equipesCache = [];

async function chargerEquipesCache() {
  const data = await EquipesAPI.list();
  equipesCache = data.results || data || [];
  return equipesCache;
}

function remplirSelectEquipes(selectEl, avecVide = true) {
  const current = selectEl.value;
  selectEl.innerHTML = (avecVide ? '<option value="">— Sélectionner —</option>' : '') +
    equipesCache.map(e => `<option value="${e.id}">${escapeHtml(e.nom)}</option>`).join('');
  if (current) selectEl.value = current;
}

/* =========================================================
   NAVIGATION
   ========================================================= */

const TITRES = {
  dashboard: 'Tableau de bord',
  equipes: 'Équipes',
  joueurs: 'Joueurs',
  matchs: 'Matchs',
  classement: 'Classement',
  statistiques: 'Statistiques',
};

const INIT_PARS_PAGE = {
  dashboard: initDashboard,
  equipes: initEquipes,
  joueurs: initJoueurs,
  matchs: initMatchs,
  classement: initClassement,
  statistiques: initStatistiques,
};

const pagesDejaInit = new Set();

function getPageDepuisURL() {
  const path = window.location.pathname;
  if (path.includes('equipes')) return 'equipes';
  if (path.includes('joueurs')) return 'joueurs';
  if (path.includes('matchs')) return 'matchs';
  if (path.includes('classement')) return 'classement';
  if (path.includes('statistiques')) return 'statistiques';
  return 'dashboard';
}

function activerPage(page) {
  $$('.page').forEach(p => p.classList.add('d-none'));
  $(`#page-${page}`).classList.remove('d-none');
  $$('.sidebar-nav .nav-link-item').forEach(link => {
    link.classList.toggle('active', link.dataset.page === page);
  });
  $('#pageTitle').textContent = TITRES[page] || 'Tableau de bord';
  if (!pagesDejaInit.has(page)) {
    INIT_PARS_PAGE[page]();
    pagesDejaInit.add(page);
  }
}

/* Sidebar mobile */
$('#sidebarToggle').addEventListener('click', () => {
  $('#sidebar').classList.add('open');
  $('#sidebarOverlay').classList.add('show');
});
$('#sidebarOverlay').addEventListener('click', () => {
  $('#sidebar').classList.remove('open');
  $('#sidebarOverlay').classList.remove('show');
});

/* =========================================================
   PAGE DASHBOARD
   ========================================================= */

async function initDashboard() {
  await rafraichirDashboard();
}

async function rafraichirDashboard() {
  try {
    const [stats, classement, matchs] = await Promise.all([
      StatsAPI.statistiques(),
      StatsAPI.classement(),
      MatchsAPI.list(),
    ]);

    $('#statEquipes').textContent = stats.total_equipes;
    $('#statJoueurs').textContent = stats.total_joueurs;
    $('#statMatchs').textContent = stats.total_matchs;
    $('#statMatchsJoues').textContent = stats.matchs_joues;

    const tousMatchs = matchs.results || matchs || [];
    const joues = tousMatchs.filter(m => m.statut === 'Joué')
      .sort((a, b) => new Date(b.date_match) - new Date(a.date_match));
    const programmes = tousMatchs.filter(m => m.statut === 'Programmé')
      .sort((a, b) => new Date(a.date_match) - new Date(b.date_match));

    afficherDerniersResultats(joues.slice(0, 5));
    afficherMatchsAVenir(programmes.slice(0, 5));
    afficherTopEquipes(classement.slice(0, 5));
    afficherApercuPoints(classement.slice(0, 6));
  } catch (err) {
    $('#derniersResultats').innerHTML = emptyState(err.detail || "Erreur de chargement.");
    $('#matchsAVenir').innerHTML = emptyState(err.detail || "Erreur de chargement.");
    marquerAPIHorsLigne();
  }
}

function ligneMatchCompact(m) {
  return `
    <div class="d-flex justify-content-between align-items-center px-3 py-2 border-bottom">
      <div class="small">
        <strong>${escapeHtml(m.equipe_domicile_nom)}</strong>
        <span class="mx-1">${m.statut === 'Joué' ? `${m.buts_domicile} - ${m.buts_exterieur}` : 'vs'}</span>
        <strong>${escapeHtml(m.equipe_exterieure_nom)}</strong>
      </div>
      <span class="text-muted" style="font-size:.78rem">${formatDate(m.date_match)}</span>
    </div>`;
}

function afficherDerniersResultats(matchs) {
  $('#derniersResultats').innerHTML = matchs.length
    ? matchs.map(ligneMatchCompact).join('')
    : emptyState("Aucun match joué pour le moment.");
}

function afficherMatchsAVenir(matchs) {
  $('#matchsAVenir').innerHTML = matchs.length
    ? matchs.map(ligneMatchCompact).join('')
    : emptyState("Aucun match programmé.");
}

function afficherTopEquipes(classement) {
  $('#topEquipes').innerHTML = classement.length
    ? classement.map(row => `
        <tr>
          <td><span class="rank-badge">${row.position}</span></td>
          <td class="fw-semibold">${escapeHtml(row.nom)}</td>
          <td>${row.matchs_joues}</td>
          <td>${diffCell(row.difference_buts)}</td>
          <td class="fw-bold">${row.points}</td>
        </tr>`).join('')
    : `<tr><td colspan="5">${emptyState("Aucune équipe enregistrée.")}</td></tr>`;
}

function afficherApercuPoints(classement) {
  const max = Math.max(1, ...classement.map(r => r.points));
  $('#apercuPoints').innerHTML = classement.length
    ? classement.map(row => `
        <div class="points-bar-row">
          <div class="d-flex justify-content-between">
            <span class="fw-semibold">${escapeHtml(row.nom)}</span>
            <span class="text-muted">${row.points} pts</span>
          </div>
          <div class="points-bar"><span style="width:${Math.round(row.points / max * 100)}%"></span></div>
        </div>`).join('')
    : emptyState("Aucune donnée de classement.");
}

/* =========================================================
   PAGE ÉQUIPES
   ========================================================= */

let equipeEnEdition = null;
const modalEquipe = new bootstrap.Modal($('#modalEquipe'));

async function initEquipes() {
  $('#btnNouvelleEquipe').addEventListener('click', () => ouvrirModalEquipe());
  $('#btnEnregistrerEquipe').addEventListener('click', enregistrerEquipe);
  $('#rechercheEquipe').addEventListener('input', chargerTableEquipes);
  $('#filtreVille').addEventListener('change', chargerTableEquipes);
  await rafraichirEquipes();
}

async function rafraichirEquipes() {
  await chargerEquipesCache();
  const villes = [...new Set(equipesCache.map(e => e.ville))].sort();
  const filtre = $('#filtreVille');
  const current = filtre.value;
  filtre.innerHTML = '<option value="">Toutes les villes</option>' +
    villes.map(v => `<option>${escapeHtml(v)}</option>`).join('');
  if (current) filtre.value = current;
  await chargerTableEquipes();
}

async function chargerTableEquipes() {
  const tbody = $('#tableEquipes tbody');
  tbody.innerHTML = `<tr><td colspan="4"><div class="spinner-box"><div class="spinner-border text-success"></div></div></td></tr>`;
  try {
    const recherche = $('#rechercheEquipe').value.trim();
    const ville = $('#filtreVille').value;
    const params = new URLSearchParams();
    if (recherche) params.set('search', recherche);
    if (ville) params.set('ville', ville);
    const data = await EquipesAPI.list(`?${params.toString()}`);
    const equipes = data.results || data || [];
    if (!equipes.length) {
      tbody.innerHTML = `<tr><td colspan="4">${emptyState("Aucune équipe trouvée.")}</td></tr>`;
      return;
    }
    tbody.innerHTML = equipes.map(e => `
      <tr>
        <td class="fw-semibold"><i class="bi bi-shield me-2 text-success"></i>${escapeHtml(e.nom)}</td>
        <td>${escapeHtml(e.ville)}</td>
        <td><span class="badge bg-secondary-subtle text-secondary-emphasis">${e.nombre_joueurs ?? 0} joueur(s)</span></td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-secondary me-1" onclick="ouvrirModalEquipe(${e.id})"><i class="bi bi-pencil"></i></button>
          <button class="btn btn-sm btn-outline-danger" onclick="supprimerEquipe(${e.id}, '${escapeHtml(e.nom).replace(/'/g, "\\'")}')"><i class="bi bi-trash"></i></button>
        </td>
      </tr>`).join('');
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="4">${emptyState(err.detail || "Erreur de chargement.")}</td></tr>`;
  }
}

function ouvrirModalEquipe(id = null) {
  equipeEnEdition = id;
  hideError($('#erreurEquipe'));
  $('#modalEquipeTitre').textContent = id ? "Modifier l'équipe" : "Nouvelle équipe";
  const equipe = equipesCache.find(e => e.id === id);
  $('#equipeNom').value = equipe ? equipe.nom : '';
  $('#equipeVille').value = equipe ? equipe.ville : '';
  modalEquipe.show();
}

async function enregistrerEquipe() {
  hideError($('#erreurEquipe'));
  const payload = { nom: $('#equipeNom').value.trim(), ville: $('#equipeVille').value.trim() };
  if (!payload.nom || !payload.ville) {
    showError($('#erreurEquipe'), "Le nom et la ville sont obligatoires.");
    return;
  }
  try {
    if (equipeEnEdition) await EquipesAPI.update(equipeEnEdition, payload);
    else await EquipesAPI.create(payload);
    modalEquipe.hide();
    await rafraichirEquipes();
  } catch (err) {
    showError($('#erreurEquipe'), err.detail || "Erreur lors de l'enregistrement.");
  }
}

async function supprimerEquipe(id, nom) {
  demanderSuppression(`Supprimer l'équipe « ${nom} » ? Cette action est irréversible.`, async () => {
    try {
      await EquipesAPI.delete(id);
      await rafraichirEquipes();
    } catch (err) {
      alert(err.detail || "Impossible de supprimer cette équipe.");
    }
  });
}

/* =========================================================
   PAGE JOUEURS
   ========================================================= */

let joueurEnEdition = null;
const modalJoueur = new bootstrap.Modal($('#modalJoueur'));

async function initJoueurs() {
  $('#btnEnregistrerJoueur').addEventListener('click', enregistrerJoueur);
  $('#rechercheJoueur').addEventListener('input', chargerTableJoueurs);
  $('#filtrePoste').addEventListener('change', chargerTableJoueurs);
  $('#filtreJoueurEquipe').addEventListener('change', chargerTableJoueurs);
  await rafraichirJoueurs();
}

async function rafraichirJoueurs() {
  await chargerEquipesCache();
  remplirSelectEquipes($('#joueurEquipe'));
  const sel = $('#filtreJoueurEquipe');
  const current = sel.value;
  sel.innerHTML = '<option value="">Toutes les équipes</option>' +
    equipesCache.map(e => `<option value="${e.id}">${escapeHtml(e.nom)}</option>`).join('');
  if (current) sel.value = current;
  await chargerTableJoueurs();
}

async function chargerTableJoueurs() {
  const tbody = $('#tableJoueurs tbody');
  tbody.innerHTML = `<tr><td colspan="4"><div class="spinner-box"><div class="spinner-border text-success"></div></div></td></tr>`;
  try {
    const params = new URLSearchParams();
    const recherche = $('#rechercheJoueur').value.trim();
    const poste = $('#filtrePoste').value;
    const equipe = $('#filtreJoueurEquipe').value;
    if (recherche) params.set('search', recherche);
    if (poste) params.set('poste', poste);
    if (equipe) params.set('equipe', equipe);
    const data = await JoueursAPI.list(`?${params.toString()}`);
    const joueurs = data.results || data || [];
    if (!joueurs.length) {
      tbody.innerHTML = `<tr><td colspan="4">${emptyState("Aucun joueur trouvé.")}</td></tr>`;
      return;
    }
    tbody.innerHTML = joueurs.map(j => `
      <tr>
        <td class="fw-semibold">${escapeHtml(j.nom)}</td>
        <td>${badgePoste(j.poste)}</td>
        <td><i class="bi bi-shield me-1 text-success"></i>${escapeHtml(j.equipe_nom)}</td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-secondary me-1" onclick="ouvrirModalJoueur(${j.id})"><i class="bi bi-pencil"></i></button>
          <button class="btn btn-sm btn-outline-danger" onclick="supprimerJoueur(${j.id}, '${escapeHtml(j.nom).replace(/'/g, "\\'")}')"><i class="bi bi-trash"></i></button>
        </td>
      </tr>`).join('');
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="4">${emptyState(err.detail || "Erreur de chargement.")}</td></tr>`;
  }
}

function ouvrirModalJoueur(id = null) {
  joueurEnEdition = id;
  hideError($('#erreurJoueur'));
  $('#modalJoueurTitre').textContent = id ? "Modifier le joueur" : "Nouveau joueur";
  remplirSelectEquipes($('#joueurEquipe'));
  if (id) {
    db.from('joueurs').select('id, nom, poste, equipe_id').eq('id', id).maybeSingle()
      .then(({ data, error }) => {
        if (error || !data) {
          showError($('#erreurJoueur'), "Impossible de charger ce joueur.");
          return;
        }
        $('#joueurNom').value = data.nom;
        $('#joueurPoste').value = data.poste;
        $('#joueurEquipe').value = data.equipe_id;
      });
  } else {
    $('#joueurNom').value = '';
    $('#joueurPoste').value = '';
    $('#joueurEquipe').value = '';
  }
  modalJoueur.show();
}

async function enregistrerJoueur() {
  hideError($('#erreurJoueur'));
  const payload = {
    nom: $('#joueurNom').value.trim(),
    poste: $('#joueurPoste').value,
    equipe: $('#joueurEquipe').value ? parseInt($('#joueurEquipe').value, 10) : null,
  };
  if (!payload.nom || !payload.poste || !payload.equipe) {
    showError($('#erreurJoueur'), "Le nom, le poste et l'équipe sont obligatoires.");
    return;
  }
  try {
    if (joueurEnEdition) await JoueursAPI.update(joueurEnEdition, payload);
    else await JoueursAPI.create(payload);
    modalJoueur.hide();
    await rafraichirJoueurs();
  } catch (err) {
    showError($('#erreurJoueur'), err.detail || "Erreur lors de l'enregistrement.");
  }
}

async function supprimerJoueur(id, nom) {
  demanderSuppression(`Supprimer le joueur « ${nom} » ?`, async () => {
    try {
      await JoueursAPI.delete(id);
      await rafraichirJoueurs();
    } catch (err) {
      alert(err.detail || "Impossible de supprimer ce joueur.");
    }
  });
}

/* =========================================================
   PAGE MATCHS
   ========================================================= */

let matchEnEdition = null;
let filtreStatutActuel = '';
const modalMatch = new bootstrap.Modal($('#modalMatch'));

async function initMatchs() {
  $('#btnEnregistrerMatch').addEventListener('click', enregistrerMatch);
  $$('[data-statut-filter]').forEach(btn => {
    btn.addEventListener('click', () => {
      $$('[data-statut-filter]').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      filtreStatutActuel = btn.dataset.statutFilter;
      chargerMatchs();
    });
  });
  await rafraichirMatchs();
}

async function rafraichirMatchs() {
  await chargerEquipesCache();
  remplirSelectEquipes($('#matchDomicile'));
  remplirSelectEquipes($('#matchExterieur'));
  await chargerMatchs();
}

async function chargerMatchs() {
  const conteneur = $('#listeMatchs');
  conteneur.innerHTML = `<div class="col-12"><div class="card"><div class="card-body spinner-box"><div class="spinner-border text-success"></div></div></div></div>`;
  try {
    const params = new URLSearchParams();
    if (filtreStatutActuel) params.set('statut', filtreStatutActuel);
    const data = await MatchsAPI.list(`?${params.toString()}`);
    const matchs = (data.results || data || [])
      .sort((a, b) => new Date(b.date_match) - new Date(a.date_match));
    if (!matchs.length) {
      conteneur.innerHTML = `<div class="col-12"><div class="card"><div class="card-body">${emptyState("Aucun match enregistré.")}</div></div></div>`;
      return;
    }
    conteneur.innerHTML = matchs.map(m => carteMatch(m)).join('');
  } catch (err) {
    conteneur.innerHTML = `<div class="col-12"><div class="card"><div class="card-body">${emptyState(err.detail || "Erreur de chargement.")}</div></div></div>`;
  }
}

function carteMatch(m) {
  const joue = m.statut === 'Joué';
  const score = joue
    ? `${m.buts_domicile} – ${m.buts_exterieur}`
    : 'À venir';
  return `
    <div class="col-md-6 col-xl-4">
      <div class="match-card">
        <div class="match-teams">
          <span class="match-team home">${escapeHtml(m.equipe_domicile_nom)}</span>
          <span class="match-score ${joue ? '' : 'upcoming'}">${escapeHtml(score)}</span>
          <span class="match-team away">${escapeHtml(m.equipe_exterieure_nom)}</span>
        </div>
        <div class="match-meta">
          <span>${formatDate(m.date_match)}</span>
          <div class="d-flex gap-1 align-items-center">
            ${badgeStatut(m.statut)}
            <button class="btn btn-sm btn-outline-secondary" onclick="ouvrirModalMatch(${m.id})"><i class="bi bi-pencil"></i></button>
            <button class="btn btn-sm btn-outline-danger" onclick="supprimerMatch(${m.id})"><i class="bi bi-trash"></i></button>
          </div>
        </div>
      </div>
    </div>`;
}

function ouvrirModalMatch(id = null) {
  matchEnEdition = id;
  hideError($('#erreurMatch'));
  $('#modalMatchTitre').textContent = id ? "Modifier le match" : "Nouveau match";
  remplirSelectEquipes($('#matchDomicile'));
  remplirSelectEquipes($('#matchExterieur'));
  if (id) {
    MatchsAPI.list().then(data => {
      const match = (data.results || data || []).find(m => m.id === id);
      if (!match) return;
      $('#matchDomicile').value = match.equipe_domicile;
      $('#matchExterieur').value = match.equipe_exterieure;
      $('#matchButsDom').value = match.buts_domicile;
      $('#matchButsExt').value = match.buts_exterieur;
      $('#matchStatut').value = match.statut;
      const d = new Date(match.date_match);
      const pad = n => String(n).padStart(2, '0');
      $('#matchDate').value = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
    });
  } else {
    $('#matchDomicile').value = '';
    $('#matchExterieur').value = '';
    $('#matchButsDom').value = 0;
    $('#matchButsExt').value = 0;
    $('#matchStatut').value = 'Programmé';
    $('#matchDate').value = '';
  }
  modalMatch.show();
}

async function enregistrerMatch() {
  hideError($('#erreurMatch'));
  const payload = {
    equipe_domicile: $('#matchDomicile').value ? parseInt($('#matchDomicile').value, 10) : null,
    equipe_exterieure: $('#matchExterieur').value ? parseInt($('#matchExterieur').value, 10) : null,
    buts_domicile: parseInt($('#matchButsDom').value || '0', 10),
    buts_exterieur: parseInt($('#matchButsExt').value || '0', 10),
    date_match: $('#matchDate').value ? new Date($('#matchDate').value).toISOString() : null,
    statut: $('#matchStatut').value,
  };
  if (!payload.equipe_domicile || !payload.equipe_exterieure || !payload.date_match) {
    showError($('#erreurMatch'), "Les deux équipes ainsi que la date du match sont obligatoires.");
    return;
  }
  try {
    if (matchEnEdition) await MatchsAPI.update(matchEnEdition, payload);
    else await MatchsAPI.create(payload);
    modalMatch.hide();
    await chargerMatchs();
  } catch (err) {
    showError($('#erreurMatch'), err.detail || "Erreur lors de l'enregistrement.");
  }
}

async function supprimerMatch(id) {
  demanderSuppression("Supprimer ce match ? Le classement sera recalculé.", async () => {
    try {
      await MatchsAPI.delete(id);
      await chargerMatchs();
    } catch (err) {
      alert(err.detail || "Impossible de supprimer ce match.");
    }
  });
}

/* =========================================================
   PAGE CLASSEMENT
   ========================================================= */

async function initClassement() {
  await chargerClassement();
}

async function chargerClassement() {
  const tbody = $('#tableClassement');
  tbody.innerHTML = `<tr><td colspan="10"><div class="spinner-box"><div class="spinner-border text-success"></div></div></td></tr>`;
  try {
    const classement = await StatsAPI.classement();
    if (!classement.length) {
      tbody.innerHTML = `<tr><td colspan="10">${emptyState("Aucune équipe enregistrée. Créez des équipes et des matchs pour générer le classement.")}</td></tr>`;
      return;
    }
    tbody.innerHTML = classement.map(row => `
      <tr class="${row.position <= 3 ? `rank-${row.position}` : ''}">
        <td><span class="rank-badge">${row.position}</span></td>
        <td class="team-cell"><i class="bi bi-shield me-2 text-success"></i>${escapeHtml(row.nom)}
          <span class="text-muted fw-normal ms-1" style="font-size:.8rem">${escapeHtml(row.ville)}</span></td>
        <td>${row.matchs_joues}</td>
        <td>${row.victoires}</td>
        <td>${row.nuls}</td>
        <td>${row.defaites}</td>
        <td>${row.buts_marques}</td>
        <td>${row.buts_encaisses}</td>
        <td>${diffCell(row.difference_buts)}</td>
        <td class="points-cell">${row.points}</td>
      </tr>`).join('');
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="10">${emptyState(err.detail || "Erreur de chargement.")}</td></tr>`;
  }
}

/* =========================================================
   PAGE STATISTIQUES
   ========================================================= */

let chartPostes = null;

async function initStatistiques() {
  await chargerStatistiques();
}

async function chargerStatistiques() {
  try {
    const stats = await StatsAPI.statistiques();
    $('#statTotalButs').textContent = stats.total_buts;
    $('#statMoyenneButs').textContent = stats.moyenne_buts_par_match;
    $('#statMeilleureEquipe').textContent = stats.equipe_plus_titre
      ? `${stats.equipe_plus_titre.nom} (${stats.equipe_plus_titre.points} pts)` : '—';
    $('#statMeilleureAttaque').textContent = stats.meilleure_attaque
      ? `${stats.meilleure_attaque.nom} (${stats.meilleure_attaque.buts_marques} buts)` : '—';

    $('#meilleureDefense').innerHTML = stats.meilleure_defense
      ? `<div class="d-flex align-items-center gap-3">
           <div class="stat-icon bg-primary-subtle text-primary"><i class="bi bi-shield-check"></i></div>
           <div>
             <div class="fw-bold fs-5">${escapeHtml(stats.meilleure_defense.nom)}</div>
             <div class="text-muted small">${stats.meilleure_defense.buts_encaisses} but(s) encaissé(s)</div>
           </div>
         </div>`
      : emptyState("Aucun match joué pour le moment.");

    const postes = stats.repartition_postes || {};
    const entrees = Object.entries(postes);
    $('#repartitionPostes').innerHTML = entrees.length
      ? entrees.map(([poste, total]) => `
          <div class="poste-row">
            <div class="d-flex justify-content-between">
              <span>${badgePoste(poste)}</span>
              <span class="fw-semibold">${total} joueur(s)</span>
            </div>
          </div>`).join('')
      : emptyState("Aucun joueur enregistré.");

    dessinerChartPostes(postes);
  } catch (err) {
    marquerAPIHorsLigne();
  }
}

function dessinerChartPostes(postes) {
  const canvas = $('#chartPostes');
  if (!canvas || typeof Chart === 'undefined') return;
  const labels = ['Gardien', 'Défenseur', 'Milieu', 'Attaquant'];
  const data = labels.map(l => (postes[l] || 0));
  if (chartPostes) chartPostes.destroy();
  chartPostes = new Chart(canvas.getContext('2d'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Nombre de joueurs',
        data,
        backgroundColor: ['#f0b429', '#3d7bd1', '#1a9c4b', '#d64545'],
        borderRadius: 8,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
}

/* ---------- État de l'API ---------- */
function marquerAPIHorsLigne() {
  const badge = $('#apiStatus');
  badge.classList.remove('bg-success-subtle', 'text-success-emphasis');
  badge.classList.add('bg-danger-subtle', 'text-danger-emphasis');
  badge.innerHTML = '<i class="bi bi-circle-fill api-dot"></i> API injoignable';
}

/* ---------- Démarrage ---------- */
document.addEventListener('DOMContentLoaded', () => {
  const page = getPageDepuisURL();
  activerPage(page);
});
