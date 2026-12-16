// Vérification de bout en bout de la couche de données (mêmes requêtes que le frontend).
const { createClient } = require('@supabase/supabase-js');
const fs = require('fs');

// Lit la configuration depuis js/config.js (comme le navigateur).
const configMatch = fs.readFileSync('js/config.js', 'utf8');
const url = configMatch.match(/SUPABASE_URL = "([^"]+)"/)[1];
const key = configMatch.match(/SUPABASE_ANON_KEY = "([^"]+)"/)[1];
const supabase = createClient(url, key);

let failures = 0;
function check(label, cond, extra = '') {
  console.log(`${cond ? 'PASS' : 'FAIL'} — ${label}${extra ? ' :: ' + extra : ''}`);
  if (!cond) failures++;
}

(async () => {
  // Nettoyage préalable
  await supabase.from('matchs').delete().neq('id', 0);
  await supabase.from('joueurs').delete().neq('id', 0);
  await supabase.from('equipes').delete().neq('id', 0);

  // 1. Création d'équipes
  const { data: eq1, error: errE1 } = await supabase.from('equipes').insert({ nom: 'Paris FC', ville: 'Paris' }).select().single();
  check('création équipe 1', !errE1 && eq1?.nom === 'Paris FC', errE1?.message);
  const { data: eq2, error: errE2 } = await supabase.from('equipes').insert({ nom: 'OL', ville: 'Lyon' }).select().single();
  check('création équipe 2', !errE2, errE2?.message);

  // 2. Doublon de nom (insensible à la casse)
  const { error: errDup } = await supabase.from('equipes').insert({ nom: 'paris fc', ville: 'Nice' });
  check('doublon de nom refusé', !!errDup, errDup?.message?.slice(0, 60));

  // 3. Match même équipe refusé
  const { error: errSame } = await supabase.from('matchs').insert({
    equipe_domicile_id: eq1.id, equipe_exterieure_id: eq1.id, date_match: new Date().toISOString(),
  });
  check('même équipe refusé', !!errSame, errSame?.message?.slice(0, 60));

  // 4. Match valide
  const { data: m1, error: errM1 } = await supabase.from('matchs').insert({
    equipe_domicile_id: eq1.id, equipe_exterieure_id: eq2.id,
    buts_domicile: 2, buts_exterieur: 1, date_match: '2025-06-01T15:00:00Z', statut: 'Joué',
  }).select().single();
  check('création match', !errM1, errM1?.message);

  // 5. Doublon de confrontation (ordre inversé) refusé
  const { error: errDupM } = await supabase.from('matchs').insert({
    equipe_domicile_id: eq2.id, equipe_exterieure_id: eq1.id, date_match: '2025-07-01T15:00:00Z', statut: 'Joué',
  });
  check('match en double refusé', !!errDupM, errDupM?.message?.slice(0, 60));

  // 6. Limite de 11 joueurs
  let limiteOk = false, limiteMsg = '';
  for (let i = 0; i < 12; i++) {
    const { error } = await supabase.from('joueurs').insert({ nom: 'J' + i, poste: 'Milieu', equipe_id: eq1.id });
    if (error) { limiteOk = true; limiteMsg = error.message; break; }
  }
  check('limite de 11 joueurs appliquée', limiteOk, limiteMsg.slice(0, 60));

  // 7. Jointures (équipes + matchs)
  const { data: matchsJoin } = await supabase.from('matchs').select(`
    id, buts_domicile, buts_exterieur, statut, date_match,
    equipe_domicile:equipes!matchs_equipe_domicile_id_fkey(nom),
    equipe_exterieure:equipes!matchs_equipe_exterieure_id_fkey(nom)
  `);
  check('jointure matchs', matchsJoin?.length === 1
    && matchsJoin[0].equipe_domicile.nom === 'Paris FC'
    && matchsJoin[0].equipe_exterieure.nom === 'OL',
    JSON.stringify(matchsJoin?.[0]?.equipe_domicile));

  const { data: equipesCount } = await supabase.from('equipes').select('id, nom, joueurs(count)');
  check('comptage joueurs par équipe', equipesCount?.length === 2
    && equipesCount.find(e => e.nom === 'Paris FC')?.joueurs?.[0]?.count === 11,
    JSON.stringify(equipesCount?.map(e => [e.nom, e.joueurs])));

  // 8. Modification du score
  const { error: errUpd } = await supabase.from('matchs').update({ buts_domicile: 0, buts_exterieur: 5 }).eq('id', m1.id);
  check('modification score', !errUpd, errUpd?.message);

  // 9. Suppression équipe avec dépendances (joueurs en cascade, matchs bloquent)
  const { error: errDel } = await supabase.from('equipes').delete().eq('id', eq2.id);
  const { data: restantes } = await supabase.from('equipes').select('id');
  check('suppression équipe (cascade joueurs/matchs)', !errDel && restantes?.length === 1, errDel?.message?.slice(0, 60));

  // Nettoyage final
  await supabase.from('matchs').delete().neq('id', 0);
  await supabase.from('joueurs').delete().neq('id', 0);
  await supabase.from('equipes').delete().neq('id', 0);
  const { data: vides } = await supabase.from('equipes').select('id');
  check('nettoyage final', vides?.length === 0);

  console.log(failures === 0 ? '\nTOUS LES TESTS PASSENT' : `\n${failures} ÉCHEC(S)`);
  process.exit(failures ? 1 : 0);
})();
