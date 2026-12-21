<script>
  // 0.26 : plus de surtitre ; six thèmes (« Connexions » devient « Liaisons », le Journal commun a le sien) rangés en
  // grille de trois sur téléphone, en une ligne sur PC : rien ne déborde. « Revenir à l'Anneau ». En bas : les lignes d'état,
  // puis la version (un clic ouvre le changelog) et « Se déconnecter » (format.md § 8).
  // 0.19 : « Réglages » en un seul écran (choix du 26/11/2026). L'accueil montre les thèmes, chacun avec son
  // état, un chiffre et, s'il y a lieu, une pastille (rouge lave : en panne ; bleu : à faire ; or : à traiter) ;
  // un clic ouvre le thème (#/reglages/<thème>), avec la barre des thèmes et « Revenir à l'Anneau ».
  // Chaque chose n'est qu'à un seul endroit : l'ancienne page Réglages, Variables, Sauvegardes et la Carte y sont rangées.
  import { tick } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import { THEMES, theme as leTheme, resumer } from '$lib/reglages/themes.js'
  import IconeTheme from '$lib/reglages/IconeTheme.svelte'
  import Services from '$lib/reglages/Services.svelte'
  import Stack from '$lib/reglages/Stack.svelte'
  import Sauvegardes from '$lib/reglages/Sauvegardes.svelte'
  import Liaisons from '$lib/reglages/Liaisons.svelte'
  import Maison from '$lib/reglages/Maison.svelte'
  import Journal from '$lib/components/Journal.svelte'

  let { session, deconnecter, ondeconnecte, onversion, theme = '', section = '' } = $props()
  const t = $derived(leTheme(theme))

  // ---------------------------------------------------------------- l'accueil : ce que chaque thème a à dire
  let lu = $state({})
  let lecture = $state(false)
  async function lireAccueil() {
    lecture = true
    const demandes = {
      etat: '/api/etat', sauvegardes: '/api/sauvegardes', stack: '/api/stack', exports: '/api/variables-chiffrees',
      cle: '/api/cle-publique', connexions: '/api/maison/services', carte: '/api/carte', https: '/api/https',
      journal: '/api/journal',
    }
    const cles = Object.keys(demandes)
    const r = await Promise.allSettled(cles.map((k) => api.get(demandes[k])))
    if (r.some((x) => x.status === 'rejected' && x.reason?.statut === 401)) { ondeconnecte?.(); return }
    const sortie = {}
    cles.forEach((k, i) => { if (r[i].status === 'fulfilled') sortie[k] = r[i].value })
    if (sortie.exports) sortie.exports = sortie.exports.exports
    if (sortie.cle) sortie.cle = sortie.cle.cle_publique
    lu = sortie
    lecture = false
  }
  const resume = $derived(resumer(lu))
  $effect(() => { if (!theme) lireAccueil() })

  // ---------------------------------------------------------------- une section précise (#/reglages/stack/exports)
  $effect(() => {
    const id = theme && section ? 'section-' + section : ''
    if (!id) return
    let essais = 0
    const viser = async () => {
      await tick()
      const el = document.getElementById(id)
      if (el) { el.scrollIntoView({ block: 'start' }); el.focus?.({ preventScroll: true }); return }
      if (++essais < 40) setTimeout(viser, 50)     // la section arrive avec sa lecture (2 s au plus)
    }
    viser()
  })
</script>

<main class={['mx-auto px-[max(1rem,env(safe-area-inset-left))] pt-[calc(1.25rem+env(safe-area-inset-top))] pb-[calc(2rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8',
              theme === 'maison' ? 'max-w-6xl' : theme ? 'max-w-3xl' : 'max-w-5xl']}>
  <header class="mb-4 flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
    <h1 class="titre">{t ? t.nom : 'Réglages'}</h1>
    <span class="flex flex-wrap items-center gap-x-5">
      {#if t}<a class="inline-flex min-h-11 items-center text-secondaire underline underline-offset-4" href="#/reglages">Tous les réglages</a>{/if}
      <a class="inline-flex min-h-11 items-center text-secondaire underline underline-offset-4" href="#/">Revenir à l'Anneau</a>
    </span>
  </header>
  {#if !t}
    <!-- ===================================================== l'accueil -->
    {#if lu.https?.lecture_seule}
      <p class="mb-4 rounded-2xl border p-4 text-secondaire" role="status" id="bandeau-lecture-seule">
        <strong>Lecture seule.</strong> L'Anneau n'envoie aucun ordre aux autres services (Portainer, Watchtower, Home Assistant).
        Ses propres fichiers restent modifiables ici.
      </p>
    {/if}
    <ul class="themes" aria-label="Thèmes des réglages" aria-busy={lecture}>
      {#each THEMES as x (x.id)}
        {@const r = resume[x.id]}
        <li>
          <a class="theme" href={'#/reglages/' + x.id} data-signal={r.signal?.niveau || ''} aria-describedby={'dit-' + x.id}>
            <span class="tete"><IconeTheme id={x.id} taille={22} /><span class="nom">{x.nom}</span></span>
            <span class="mesure"><span class="chiffre">{r.chiffre}</span>{#if r.unite}<span class="unite">{r.unite}</span>{/if}</span>
            <span class="phrase" id={'dit-' + x.id}>{r.phrase}</span>
            {#if r.signal}<span class="signal"><span class="point" aria-hidden="true"></span>{r.signal.texte}</span>{/if}
          </a>
        </li>
      {/each}
    </ul>
    <!-- Lignes d'état (format.md § 8) : sans nom de variable -->
    <ul class="mt-6 grid gap-1 text-secondaire text-muted-foreground" aria-label="État" id="lignes-etat">
      <li>Écriture : {lu.https ? (lu.https.lecture_seule ? 'lecture seule (aucun ordre n\'est envoyé aux autres services)' : 'permise') : '—'}</li>
      <li>Page : {lu.https ? (lu.https.https ? 'sûre (https)' : 'en http : chiffrer et ouvrir un export sont désactivés') : '—'}</li>
    </ul>
  {:else}
    <!-- ===================================================== un thème -->
    <nav class="barre" aria-label="Thèmes">
      {#each THEMES as x (x.id)}
        <a href={'#/reglages/' + x.id} aria-current={x.id === theme ? 'page' : undefined}><IconeTheme id={x.id} taille={17} />{x.nom}</a>
      {/each}
    </nav>
    <div class="mt-5">
      {#key theme}
        {#if theme === 'services'}<Services {ondeconnecte} />
        {:else if theme === 'stack'}<Stack {ondeconnecte} />
        {:else if theme === 'sauvegardes'}<Sauvegardes {ondeconnecte} />
        {:else if theme === 'liaisons'}<Liaisons {ondeconnecte} />
        {:else if theme === 'maison'}<Maison {ondeconnecte} />
        {:else if theme === 'journal'}<Journal />{/if}
      {/key}
    </div>
  {/if}

  <!-- Version (un clic ouvre le changelog) et déconnexion, tout en bas -->
  <p class="mt-8 flex items-center justify-between gap-3 text-secondaire text-muted-foreground">
    <Button variant="link" class="px-0" onclick={onversion} aria-haspopup="dialog" aria-label={`Nouveautés de la version ${session.version}`}>L'Anneau {session.version}</Button>
    <Button variant="outline" onclick={deconnecter}>Se déconnecter</Button>
  </p>
</main>

<style>
  /* Accueil : cinq thèmes. Sur PC, deux larges puis trois (6 colonnes) ; sur téléphone, une colonne.
     Le nom du thème est écrit à la plume, comme l'inscription de l'anneau : c'est le seul ornement de l'écran. */
  .themes { display: grid; gap: 0.75rem; grid-template-columns: 1fr; list-style: none; margin: 0; padding: 0; }
  @media (min-width: 720px) { .themes { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  .theme { display: grid; gap: 0.35rem; align-content: start; height: 100%; min-height: 9.5rem; padding: 1rem 1.15rem 1.1rem;
           border: 1px solid var(--border); border-radius: 1.1rem; background: var(--card); color: var(--foreground); text-decoration: none; }
  .theme:hover { border-color: color-mix(in srgb, var(--foreground) 22%, var(--border)); }
  .theme:focus-visible { outline: 2px solid var(--ring); outline-offset: 2px; }
  .theme[data-signal='panne'] { border-color: color-mix(in srgb, var(--destructive) 55%, var(--border)); }
  .theme[data-signal='action'] { border-color: color-mix(in srgb, var(--spectre) 45%, var(--border)); }
  .theme[data-signal='traiter'] { border-color: color-mix(in srgb, var(--app) 40%, var(--border)); }
  .tete { display: flex; align-items: center; gap: 0.55rem; color: var(--muted-foreground); }
  .nom { font-family: var(--plume); font-weight: 700; font-size: 2.05rem; line-height: 1; color: var(--app); }
  .mesure { display: flex; align-items: baseline; gap: 0.4rem; margin-top: 0.35rem; }
  .mesure .chiffre { font-size: 2.3rem; }
  .unite { font-size: 0.9rem; color: var(--muted-foreground); }
  .phrase { font-size: 0.875rem; color: var(--muted-foreground); max-width: 34ch; }
  .signal { display: inline-flex; align-items: center; gap: 0.45rem; margin-top: 0.25rem; font-size: 0.85rem; font-weight: 500; }
  .point { width: 0.55rem; height: 0.55rem; border-radius: 9999px; background: var(--muted-foreground); flex: none; }
  [data-signal='panne'] .signal { color: var(--destructive); } [data-signal='panne'] .point { background: var(--destructive); }
  [data-signal='action'] .signal { color: var(--spectre); } [data-signal='action'] .point { background: var(--spectre); }
  [data-signal='traiter'] .signal { color: var(--app); } [data-signal='traiter'] .point { background: var(--app); }

  /* Barre des thèmes (0.26) : une grille de trois colonnes sur téléphone, une ligne sur PC ; elle passe à la ligne au lieu de
     déborder à droite. Le thème ouvert en clair et souligné (jamais en or : l'or dit « à traiter »). */
  .barre { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 0.25rem; border-bottom: 1px solid var(--border); }
  .barre a { display: flex; align-items: center; justify-content: center; gap: 0.4rem; min-width: 0; min-height: 2.75rem; padding: 0.2rem 0.4rem;
             font-size: var(--text-secondaire); line-height: 1.15; text-align: center; color: var(--muted-foreground); text-decoration: none;
             border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .barre a:hover { color: var(--foreground); }
  .barre a[aria-current='page'] { color: var(--foreground); border-bottom-color: var(--foreground); font-weight: 600; }
  @media (min-width: 720px) { .barre { display: flex; flex-wrap: wrap; gap: 0 0.25rem; } .barre a { flex: none; padding: 0 0.7rem; } }
</style>
