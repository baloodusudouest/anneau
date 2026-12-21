<script>
  // 0.19 — Réglages › Sauvegardes : la collecte de nuit (heure, « Sauvegarder maintenant », dernière collecte), la liste
  // des sauvegardes avec ce qui a changé (ancienne page Sauvegardes, 0.10), et « Restaurer les réglages » de l'Anneau
  // lui-même (0.8). Les exports chiffrés des variables sont dans Réglages › Stack et variables, nulle part ailleurs.
  // 0.10 : les sauvegardes des réglages, en un seul endroit (avant : liste dans Réglages et vue dans Atlas).
  // Chaque sauvegarde se déplie : par appli, version et réglages, ce qui a changé depuis la précédente, applis ratées.
  // Lecture seule ; pour remettre un réglage, c'est « Restaurer » dans l'appli (ou dans Réglages pour l'Anneau).
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { normaliser, differences, libelle } from '$lib/sauvegardes.js'
  import { sensible } from '$lib/environnement.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import { dateHeure } from '$lib/dates.ts'
  import Repliable from '$lib/components/Repliable.svelte'

  let { ondeconnecte } = $props()
  let fichiers = $state([])          // [{date (identifiant), applis, ratees}], la plus récente d'abord
  let lues = $state({})              // identifiant → sauvegarde normalisée
  let ouverte = $state('')
  let message = $state('')
  let visibles = $state({})

  async function lire() {
    message = ''
    try { sv = await api.get('/api/sauvegardes'); heure = sv.heure; fichiers = sv.fichiers || [] }
    catch (x) { if (x.statut === 401) ondeconnecte?.(); else message = x.message }
    if (!fichiers.length && !message) message = 'Aucune sauvegarde pour l\'instant : la première se fait à l\'heure de la collecte, ou par « Sauvegarder maintenant ».'
  }

  // ---------------------------------------------------------------- la collecte (0.8)
  let sv = $state(null)
  let heure = $state('03:30')
  let msgSv = $state('')
  let attenteSv = $state(false)
  async function changerHeure() {
    attenteSv = true; msgSv = ''
    try { heure = (await api.put('/api/reglages', { reglages: { heure_sauvegarde: heure } })).reglages.heure_sauvegarde; msgSv = `Collecte chaque jour à ${heure}.` } catch (x) { msgSv = x.message }
    attenteSv = false
  }
  async function sauvegarder() {
    attenteSv = true; msgSv = ''
    try {
      const d = (await api.post('/api/sauvegardes')).derniere
      await lire()
      await lireDates()
      const n = Object.keys(d.ratees).length
      msgSv = d.erreur ? `Fichier non écrit : ${d.erreur}` : `Sauvegarde faite : ${d.applis.length} appli(s) lue(s)` + (n ? `, ${n} ratée(s).` : '.')
    } catch (x) { msgSv = x.message }
    attenteSv = false
  }

  // ---------------------------------------------------------------- restaurer les réglages de l'Anneau (0.8)
  let dates = $state([])
  let choix = $state('')
  let diff = $state(null)
  let msgRest = $state('')
  async function lireDates() {
    msgRest = ''; diff = null
    try { dates = (await api.get('/api/restaurer')).dates; choix = dates[0] || '' } catch (x) { dates = []; msgRest = x.message }
  }
  async function voir() {
    msgRest = ''
    try { diff = await api.get('/api/restaurer?le=' + encodeURIComponent(choix)) } catch (x) { msgRest = x.message }
  }
  async function restaurer() {
    try {
      const r = await api.post('/api/restaurer', { le: choix })
      heure = r.reglages.heure_sauvegarde; diff = null
      msgRest = r.restaures.length ? `Réglages du ${libelle(choix)} restaurés.` : 'Rien à changer.'
    } catch (x) { msgRest = x.message }
  }
  const quand = (iso) => dateHeure(iso)
  // 0.26 : les réglages de l'Anneau portent leur nom lisible, jamais la clé technique
  const REGLAGES = { heure_sauvegarde: 'Heure de la collecte de nuit', coffre_adresse: 'Adresse du coffre', veille: 'Applis en veille', cle_publique: 'Clé de chiffrement' }
  const nomReglage = (k) => REGLAGES[k] || 'Un réglage'
  const valeurReglage = (v) => (v === null || v === undefined || v === '' ? '(vide)' : v === true ? 'oui' : v === false ? 'non' : Array.isArray(v) ? (v.length ? v.length + ' applis' : 'aucune') : typeof v === 'object' ? JSON.stringify(v) : String(v))
  onMount(() => { lire(); lireDates() })

  // 0.25.0 : une sauvegarde de jour ne garde que les applis qui ont changé ; chaque appli se compare donc à la
  // sauvegarde plus ancienne la plus proche qui la contient (et pas forcément à la précédente de la liste)
  const precedenteAppli = (id, k) => {
    const i = fichiers.findIndex((f) => f.date === id)
    if (i < 0) return ''
    const p = fichiers.slice(i + 1).find((f) => (f.applis || []).includes(k))
    return p ? p.date : ''
  }
  const PERIODES = { mois: 'du mois', trimestre: 'du trimestre', annee: "de l'année" }
  const complete = (f) => (f.complete || []).map((k) => PERIODES[k]).filter(Boolean)
  async function obtenir(id) {
    if (!id || lues[id]) return lues[id]
    lues[id] = normaliser(await api.get('/api/sauvegardes/' + encodeURIComponent(id)), id)
    return lues[id]
  }
  async function basculer(id) {
    if (ouverte === id) { ouverte = ''; return }
    ouverte = id; visibles = {}; message = ''
    try {
      const s = await obtenir(id)
      const avant = new Set(Object.keys(s?.applis || {}).map((k) => precedenteAppli(id, k)).filter(Boolean))
      for (const p of avant) { try { await obtenir(p) } catch { /* précédente illisible : pas de différences */ } }
    }
    catch (x) { message = x.message }
  }

  const NOMS = { anneau: "L'Anneau", 'kit-urgence': "Kit d'urgence", 'douze-points': 'Douze points', 'chambre-noire': 'Chambre noire', 'verif-dates-photos': 'Éphéméride' }
  const nom = (id) => NOMS[id] || id.charAt(0).toUpperCase() + id.slice(1)
  const dit = (v) => (typeof v === 'string' ? v : JSON.stringify(v))
  const masquee = (id, k) => sensible(k.toUpperCase()) && !visibles[id + '.' + k]
  function applis(id) {
    const s = lues[id]
    if (!s) return []
    return Object.entries(s.applis)
      .map(([k, a]) => { const pa = precedenteAppli(id, k); const p = pa ? lues[pa] : null
        return { k, a, pa, d: p ? differences(a, p.applis[k] || null) : { nouvelle: false, version: null, lignes: [] } } })
      .sort((x, y) => nom(x.k).localeCompare(nom(y.k), 'fr'))
  }
</script>

<section class="rounded-2xl border bg-card p-5" aria-label="Sauvegarde" id="section-collecte" tabindex="-1">
  <h2 class="text-intertitre font-semibold">Collecte de nuit</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">Chaque jour, l'Anneau demande leurs réglages aux applis maison du fichier des services et les range dans son dossier (emporté par Hyper Backup). Jamais de secret : une réponse qui en porte un est refusée. Gardées : les 7 derniers jours (seulement les applis qui ont changé), plus une copie complète du mois, du trimestre et de l'année, et les 5 dernières faites à la main.</p>
  <div class="mt-3 flex flex-wrap items-end gap-3">
    <label class="grid gap-1 text-secondaire" for="heure-sauvegarde">Heure de la collecte
      <input id="heure-sauvegarde" type="time" step="60" bind:value={heure} class="h-11 rounded-xl border bg-background px-3 text-courant" />
    </label>
    <Button variant="outline" onclick={changerHeure} disabled={attenteSv}>Enregistrer l'heure</Button>
    <Button onclick={sauvegarder} disabled={attenteSv}>{attenteSv ? 'Collecte…' : 'Sauvegarder maintenant'}</Button>
  </div>
  {#if msgSv}<p class="mt-3 text-secondaire" role="status" id="message-sauvegarde">{msgSv}</p>{/if}
  {#if sv}
    <div class="mt-4" aria-label="Dernière collecte" role="group">
      <h3 class="text-secondaire font-semibold">Dernière collecte</h3>
      {#if !sv.derniere}<p class="mt-1 text-secondaire text-muted-foreground">Aucune pour l'instant.</p>
      {:else}
        <p class="mt-1 text-secondaire">{quand(sv.derniere.le)} ({sv.derniere.automatique ? 'automatique' : 'à la demande'}) : {sv.derniere.applis.length} appli(s) lue(s){sv.derniere.applis.length ? ' : ' + sv.derniere.applis.join(', ') : ''}.</p>
        {#if sv.derniere.erreur}<p class="mt-1 text-secondaire text-destructive" role="alert">Fichier non écrit : {sv.derniere.erreur}</p>{/if}
        {#if Object.keys(sv.derniere.eteintes || {}).length}
          <Repliable class="mt-1" titre="Applis éteintes" nombre={Object.keys(sv.derniere.eteintes).length}>
            <ul class="list-disc pl-5 text-secondaire text-muted-foreground" aria-label="Applis éteintes">
              {#each Object.entries(sv.derniere.eteintes) as [n, raison]}<li class="break-words">{n} : {raison}</li>{/each}
            </ul>
          </Repliable>
        {/if}
        {#if Object.keys(sv.derniere.ratees).length}
          <Repliable class="mt-1" titre="Applis non lues" nombre={Object.keys(sv.derniere.ratees).length} ouvert={true}>
            <ul class="list-disc pl-5 text-secondaire" aria-label="Applis non lues">
              {#each Object.entries(sv.derniere.ratees) as [n, raison]}<li class="break-words"><span class="text-[var(--app-texte)]">{n}</span> : {raison}</li>{/each}
            </ul>
          </Repliable>
        {/if}
      {/if}
    </div>
  {/if}
</section>

<section class="mt-3 rounded-2xl border bg-card p-5" aria-label="Sauvegardes gardées" id="section-liste" tabindex="-1">
  <h2 class="text-intertitre font-semibold">Sauvegardes gardées</h2>

  <p class="mt-1 text-secondaire text-muted-foreground">Les réglages que chaque appli maison rend à l'Anneau, une sauvegarde par jour (et une par « Sauvegarder maintenant »). Ouvre une sauvegarde pour voir ce qui a changé depuis la précédente. Pour remettre un réglage d'une appli : « Restaurer » dans l'appli elle-même.</p>

  {#if message}<p class="mt-3 text-secondaire" role="status" id="message-sauvegardes">{message}</p>{/if}

  {#if fichiers.length}
    <Repliable class="mt-3" titre="Les sauvegardes" nombre={fichiers.length}>
    <ul class="grid gap-2" aria-label="Liste des sauvegardes">
      {#each fichiers as f (f.date)}
        {@const n = Object.keys(f.ratees || {}).length}
        <li class="rounded-2xl border bg-card">
          <Button variant="ghost" class="h-auto min-h-12 w-full flex-wrap justify-between gap-x-4 gap-y-1 whitespace-normal px-4 py-2 text-left" aria-expanded={ouverte === f.date} onclick={() => basculer(f.date)}>
            <span class="font-medium">{libelle(f.date)}</span>
            <span class="text-secondaire text-muted-foreground">{#if complete(f).length}<span class="text-foreground">Complète&nbsp;· </span>{/if}{f.applis.length} appli(s){#if n}<span class="text-[var(--app-texte)]">&nbsp;· {n} ratée(s)</span>{/if}</span>
          </Button>
          {#if ouverte === f.date}
            {@const s = lues[f.date]}
            <div class="border-t px-4 pb-4 pt-3" role="region" aria-label={'Sauvegarde du ' + libelle(f.date)}>
              {#if !s}<p class="text-secondaire text-muted-foreground">Lecture…</p>
              {:else}
                <p class="text-secondaire text-muted-foreground">{complete(f).length ? `Copie complète ${complete(f).join(', ')} : toutes les applis. ` : (f.inchangees?.length ? `${f.inchangees.length} appli(s) sans changement, pas recopiée(s) : leur dernière copie reste dans une sauvegarde plus ancienne. ` : '')}Chaque appli est comparée à sa copie précédente.
                  </p>
                <div class="mt-2"><Button variant="outline" href={`/api/sauvegardes/${f.date}?telecharger=true`} download={`sauvegarde-${f.date}.json`}>Télécharger cette sauvegarde</Button></div>
                {#if s.avertissement}<p class="mt-1 text-secondaire text-[var(--app-texte)]">{s.avertissement}</p>{/if}
                {#if Object.keys(s.ratees).length}
                  <div class="mt-2 rounded-xl border border-destructive/50 p-3 text-secondaire" role="alert" aria-label="Applis ratées">
                    <strong>{Object.keys(s.ratees).length} appli(s) ratée(s)</strong> : leurs réglages ne sont pas dans cette sauvegarde.
                    <ul class="mt-1 list-disc pl-5">{#each Object.entries(s.ratees) as [k, r] (k)}<li class="break-words"><strong>{nom(k)}</strong>{r ? ` : ${r}` : ''}</li>{/each}</ul>
                  </div>
                {/if}
                <Repliable class="mt-3" titre="Réglages par appli" nombre={applis(f.date).length}>
                <ul class="grid gap-2">
                  {#each applis(f.date) as { k, a, d, pa } (k)}
                    <li class="rounded-xl border p-3" aria-label={'Réglages de ' + nom(k)}>
                      <div class="flex flex-wrap items-center gap-2">
                        <span class="min-w-0 flex-1 break-words font-medium">{nom(k)}</span>
                        {#if a.version}<span class="rounded-full border px-2 text-petit">{a.version}</span>{/if}
                        {#if d.nouvelle}<span class="rounded-full border border-[var(--app)] px-2 text-petit text-[var(--app-texte)]">nouvelle</span>
                        {:else if d.version}<span class="rounded-full border border-[var(--app)] px-2 text-petit text-[var(--app-texte)]">était {d.version.avant || '?'}</span>{/if}
                      </div>
                      {#if Object.keys(a.reglages).length || d.lignes.length}
                        <dl class="mt-2 grid gap-1 text-secondaire">
                          {#each Object.entries(a.reglages) as [cle, v] (cle)}
                            {@const l = d.lignes.find((x) => x.cle === cle)}
                            <div class={['grid grid-cols-[minmax(0,10rem)_minmax(0,1fr)] gap-3 rounded-lg px-2 py-1', l && 'bg-muted shadow-[inset_2px_0_0_var(--app)]']}>
                              <dt class="min-w-0 break-words"><code>{cle}</code></dt>
                              <dd class="min-w-0 break-words">
                                {#if masquee(k, cle)}<span class="text-muted-foreground">••••••</span> <Button variant="outline" class="ml-1" onclick={() => (visibles[k + '.' + cle] = true)}>Afficher</Button>
                                {:else}{#if l?.sorte === 'change'}<s class="text-muted-foreground">{dit(l.avant)}</s> → {/if}{dit(v)}{#if l?.sorte === 'ajoute'} <span class="text-petit text-[var(--app-texte)]">ajouté</span>{/if}{/if}
                              </dd>
                            </div>
                          {/each}
                          {#each d.lignes.filter((x) => x.sorte === 'retire') as l (l.cle)}
                            <div class="grid grid-cols-[minmax(0,10rem)_minmax(0,1fr)] gap-3 rounded-lg bg-muted px-2 py-1 shadow-[inset_2px_0_0_var(--app)]">
                              <dt class="min-w-0 break-words"><code>{l.cle}</code></dt><dd><s class="text-muted-foreground">{masquee(k, l.cle) ? '••••••' : dit(l.avant)}</s> <span class="text-petit">retiré</span></dd>
                            </div>
                          {/each}
                        </dl>
                      {:else}<p class="mt-1 text-secondaire text-muted-foreground">Aucun réglage rendu.</p>{/if}
                      {#if pa && !d.nouvelle && !d.version && !d.lignes.length}<p class="mt-1 text-secondaire text-muted-foreground">Rien n'a changé.</p>{/if}
                    </li>
                  {:else}
                    <li class="text-secondaire text-muted-foreground">Aucune appli dans cette sauvegarde.</li>
                  {/each}
                </ul>
                </Repliable>
              {/if}
            </div>
          {/if}
        </li>
      {/each}
    </ul>
    </Repliable>
  {/if}
</section>

<!-- 0.26 : une zone à part (marge, pourtour d'avertissement, phrase d'avant) : restaurer écrase les réglages actuels -->
<section class="mt-10 rounded-2xl border border-dashed border-[var(--app)]/50 bg-card p-5" aria-label="Restaurer" id="section-restaurer" tabindex="-1">
  <h2 class="text-intertitre font-semibold">Restaurer les réglages de l'Anneau</h2>
  <p class="mt-1 text-secondaire text-muted-foreground">À part des sauvegardes ci-dessus : ceci remet les réglages de l'Anneau lui-même (l'heure de la collecte, par exemple) tels qu'ils étaient un jour donné. Les réglages actuels sont remplacés ; le Journal garde une ligne, qu'on peut annuler. Chaque appli maison a son propre bouton dans ses Réglages.</p>
  {#if !dates.length}
    <p class="mt-3 text-secondaire text-muted-foreground">Aucune sauvegarde à restaurer pour l'instant.</p>
    <Button class="mt-3" variant="outline" onclick={lireDates}>Chercher les sauvegardes</Button>
  {:else}
    <div class="mt-3 flex flex-wrap items-end gap-3">
      <label class="grid gap-1 text-secondaire" for="date-restaurer">Sauvegarde du
        <select id="date-restaurer" bind:value={choix} onchange={() => (diff = null)} class="h-11 rounded-xl border bg-background px-3 text-courant">
          {#each dates as d}<option value={d}>{libelle(d)}</option>{/each}
        </select>
      </label>
      <Button variant="outline" onclick={voir}>Voir les différences</Button>
    </div>
    {#if diff}
      {#if diff.differences.length}
        <Repliable class="mt-3" titre="Différences" nombre={diff.differences.length} ouvert={true}>
          <ul class="divide-y text-secondaire" aria-label="Différences">
            {#each diff.differences as d (d.cle)}<li class="flex flex-wrap justify-between gap-x-4 px-2 py-1.5"><span>{nomReglage(d.cle)}</span><span>{valeurReglage(d.actuel)} → {valeurReglage(d.sauve)}</span></li>{/each}
          </ul>
        </Repliable>
        <Button class="mt-3" variant="relancer" onclick={restaurer}>Restaurer ces réglages</Button>
      {:else}
        <p class="mt-3 text-secondaire">Aucune différence avec les réglages actuels.</p>
      {/if}
    {/if}
  {/if}
  {#if msgRest}<p class="mt-3 text-secondaire" role="status" id="message-restaurer">{msgRest}</p>{/if}
</section>

<style>
  section:focus { outline: none; }
</style>
