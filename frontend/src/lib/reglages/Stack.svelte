<script>
  // 0.19 — Réglages › Stack et variables (ancienne page Variables, 0.10). Le téléchargement de services.yaml est passé
  // dans Réglages › Services. Depuis la 0.19, le serveur refuse lui aussi d'écrire la clé publique ou un export en http
  // (403) ; lire et télécharger un export chiffré restent permis. La ligne « Vu par l'Anneau » dit par quel signal le
  // serveur sait que la page est sûre (étape zéro du conseil).
  // 0.10 : les variables de la stack et leur export chiffré, en un seul endroit (avant : Atlas › Fichiers).
  //  - la stack : homelab.yml importé dans l'Anneau (variables attendues), téléchargements de homelab.yml et services.yaml ;
  //  - la clé : paire age générée ici (la clé privée est montrée une fois, jamais gardée ni envoyée), clé publique et empreinte ;
  //  - chiffrer l'export de Portainer et le ranger ; ouvrir un export avec la clé privée ;
  //  - la liste des variables, avec les valeurs ouvertes (masquées), et la copie pour Portainer.
  // Règle (décision du 17/11/2026) : chiffrer et ouvrir seulement en contexte sûr (HTTPS). Le serveur ne reçoit
  // jamais que la clé publique et du texte déjà chiffré. Les valeurs ne vivent que dans cette page.
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { quand, taille } from '$lib/temps.js'
  import { dateHeure } from '$lib/dates.ts'
  import { chiffrer, dechiffrer, genererPaire, publiqueDe, clePriveeValide, sur, empreinte } from '$lib/chiffre.js'
  import { comprendre, sensible, pourPortainer, lienNote, noteVariable, resoudre, sansBlocMarkdown } from '$lib/environnement.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Repliable from '$lib/components/Repliable.svelte'

  let { ondeconnecte } = $props()
  const securise = sur()
  let message = $state('')
  const dire = (t) => (message = t)
  const echec = (x) => { if (x?.statut === 401) ondeconnecte?.(); else dire(x?.message || String(x)) }

  // ---------------------------------------------------------------- la stack
  let pile = $state({ present: false, variables: [], services: [], coffre: '', adresse_https: '' })
  let coffre = $state('')                // 0.22.5 : adresse de SilverBullet (liens vers les notes)
  let champStack = $state(null)
  async function lireStack() { try { pile = await api.get('/api/stack'); coffre = pile.coffre || ''; await lireTexteStack() } catch (x) { echec(x) } }
  // 0.20 : le texte du homelab (sans aucune valeur : seulement des références), pour le homelab avec ses valeurs
  let texteStack = $state('')
  async function lireTexteStack() {
    if (!pile.present) { texteStack = ''; return }
    try {
      const r = await fetch('/api/stack/fichier', { credentials: 'same-origin' })
      if (r.status === 401) { ondeconnecte?.(); return }
      texteStack = r.ok ? await r.text() : ''
    } catch { texteStack = '' }
  }
  // 0.20 : coller le homelab (par exemple copié depuis la note du coffre) : il remplace homelab.yml, vérifié par le serveur
  let colleStack = $state('')
  let envoiStack = $state(false)
  async function enregistrerStack() {
    const texte = sansBlocMarkdown(colleStack)
    if (!texte.trim()) { dire('Rien à enregistrer : colle d\'abord le homelab.'); return }
    envoiStack = true
    try {
      pile = await api.post('/api/stack', { texte }); await lireTexteStack(); colleStack = ''
      dire(`homelab.yml enregistré : ${pile.services.length} service(s), ${pile.variables.length} variable(s).`)
    } catch (x) { echec(x) }
    envoiStack = false
  }
  async function importerStack(ev) {
    const f = ev.target.files?.[0]
    ev.target.value = ''
    if (!f) return
    if (f.size > 512 * 1024) { dire('Ce fichier est trop gros pour être homelab.yml.'); return }
    try { pile = await api.post('/api/stack', { texte: await f.text() }); await lireTexteStack(); dire(`homelab.yml importé : ${pile.services.length} service(s), ${pile.variables.length} variable(s).`) }
    catch (x) { echec(x) }
  }
  async function changerCoffre() {
    try { coffre = (await api.put('/api/reglages', { reglages: { coffre_adresse: coffre } })).reglages.coffre_adresse; dire(coffre ? `Liens des notes vers ${coffre}.` : 'Liens des notes retirés.') } catch (x) { echec(x) }
  }

  // ---------------------------------------------------------------- la clé
  let cle = $state('')
  let cleSaisie = $state('')
  let paire = $state(null)            // { privee, publique } : la privée n'existe que dans cette variable
  let rangee = $state(false)
  let remplacer = $state(false)       // 0.11.2 (audit M7) : remplacer une clé déjà posée se confirme
  async function lireCle() { try { cle = (await api.get('/api/cle-publique')).cle_publique } catch (x) { echec(x) } }
  async function poserCle(v) {
    v = (v || '').trim()
    if (/^AGE-SECRET-KEY-/i.test(v)) { cleSaisie = ''; dire('C\'est une clé privée : elle ne doit jamais être donnée à l\'Anneau. Garde-la hors de la maison.'); return false }
    if (cle && v !== cle && !remplacer) { dire(`Une clé est déjà posée (empreinte ${empreinte(cle)}). Coche « Remplacer la clé actuelle » : les exports déjà rangés resteront lisibles seulement avec l'ancienne clé privée.`); return false }
    const corps = cle && v !== cle ? { cle_publique: v, actuelle: cle } : { cle_publique: v }
    try { cle = (await api.put('/api/cle-publique', corps)).cle_publique; remplacer = false; return true } catch (x) { echec(x); return false }
  }
  async function enregistrerSaisie() { if (await poserCle(cleSaisie)) { cleSaisie = ''; dire(cle ? 'Clé publique enregistrée.' : 'Clé publique retirée.') } }
  async function generer() { rangee = false; paire = await genererPaire(); dire('') }
  async function copier(texte, quoi) {
    try { await navigator.clipboard.writeText(texte); dire(`${quoi} copié${quoi.endsWith('e') ? 'e' : ''}.`) }
    catch { dire('Copie impossible ici : sélectionne le texte et copie-le à la main.') }
  }
  async function adopterPaire() {
    if (!rangee) { dire('Range d\'abord la clé privée dans le gestionnaire de mots de passe, puis coche la case.'); return }
    if (await poserCle(paire.publique)) { paire = null; rangee = false; dire('Nouvelle clé publique enregistrée. La clé privée a été effacée de la page.') }
  }

  // ---------------------------------------------------------------- chiffrer l'export de Portainer
  let colle = $state('')
  let champEnv = $state(null)
  async function choisirEnv(ev) {
    const f = ev.target.files?.[0]
    ev.target.value = ''
    if (f) colle = await f.text()
  }
  async function chiffrerEtRanger() {
    if (!securise) return
    const { valeurs } = comprendre(colle)
    if (!Object.keys(valeurs).length) { dire('Aucune ligne « NOM=valeur » dans ce texte : rien n\'a été chiffré.'); return }
    if (!cle) { dire('Pas encore de clé publique : génère une paire ou pose ta clé publique plus haut.'); return }
    try {
      const r = await api.postTexte('/api/variables-chiffrees', await chiffrer(colle, cle))
      colle = ''
      await lireExports()
      dire(`Export chiffré et rangé (${Object.keys(valeurs).length} variables). Le texte clair a été effacé de la page.`)
    } catch (x) { echec(x) }
  }
  // 0.26 : « Comparer avec la stack » ne range rien et ne vide pas le texte : on peut ensuite le chiffrer (plus bas)
  function comparer() {
    const { valeurs: v, ecartees } = comprendre(colle)
    if (!Object.keys(v).length) { dire('Aucune ligne « NOM=valeur » dans ce texte.'); return }
    ouvertes = { valeurs: v, source: 'le texte collé' }; visibles = {}
    dire(`${Object.keys(v).length} valeur(s) lue(s) dans la page seulement` + (ecartees ? `, ${ecartees} ligne(s) non comprise(s).` : '.'))
  }

  // ---------------------------------------------------------------- exports chiffrés et ouverture
  let exports = $state([])
  let privee = $state('')
  let ouvertes = $state(null)          // { valeurs, source } : seulement dans la mémoire de la page
  let visibles = $state({})
  async function lireExports() { try { exports = (await api.get('/api/variables-chiffrees')).exports } catch (x) { echec(x) } }
  async function ouvrir(x) {
    const choisi = x.nom
    if (!securise || !choisi) return
    if (!clePriveeValide(privee)) { dire('Clé privée mal formée : elle commence par AGE-SECRET-KEY-1 et fait 74 caractères.'); return }
    try {
      const r = await fetch('/api/variables-chiffrees/' + encodeURIComponent(choisi), { credentials: 'same-origin' })
      if (r.status === 401) { ondeconnecte?.(); return }
      if (!r.ok) throw new Error(`L'Anneau a répondu ${r.status}.`)
      const texte = await dechiffrer(new Uint8Array(await r.arrayBuffer()), privee)
      const { valeurs: v } = comprendre(texte)
      const proprio = cle && (await publiqueDe(privee)) !== cle
      ouvertes = { valeurs: v, source: 'l\'export du ' + dateHeure(x.le) }; visibles = {}
      dire(`Export du ${dateHeure(x.le)} ouvert : ${Object.keys(v).length} variable(s), dans cette page seulement.` + (proprio ? ' Attention : cette clé privée ne va pas avec la clé publique actuelle.' : ''))
    } catch (x) { dire(x.message || String(x)) }
    privee = ''
  }
  function oublier() { ouvertes = null; visibles = {}; privee = ''; colle = ''; voirResolu = false; resoluDeplie = false; dire('Valeurs oubliées : la page ne garde plus rien.') }

  // ---------------------------------------------------------------- la liste des variables
  let cherche = $state('')
  let resoluDeplie = $state(false)    // 0.20 : bloc « homelab avec ses valeurs » replié
  let voirResolu = $state(false)      // 0.20 : valeurs masquées tant que « Afficher » n'est pas touché
  const plat = (t) => (t || '').toLowerCase().normalize('NFD').replace(/\p{Mn}/gu, '')
  const liste = $derived(pile.variables.filter((v) => !cherche.trim() || plat(v.nom + ' ' + v.services.join(' ')).includes(plat(cherche.trim()))))
  const valeurs = $derived(ouvertes?.valeurs || null)
  const a = (nom) => valeurs && Object.prototype.hasOwnProperty.call(valeurs, nom)
  const connues = $derived(new Set(pile.variables.map((v) => v.nom)))
  const manquantes = $derived(valeurs ? pile.variables.filter((v) => v.defaut === null && !(a(v.nom) && valeurs[v.nom] !== '')) : [])
  const inconnues = $derived(valeurs && pile.present ? Object.keys(valeurs).filter((n) => !connues.has(n)).sort() : [])
  const portainer = $derived(valeurs ? pourPortainer(valeurs, pile.present ? pile.variables : null) : { texte: '', n: 0, vides: 0 })
  function telecharger(texte, nom) {
    const url = URL.createObjectURL(new Blob([texte], { type: 'text/plain;charset=utf-8' }))
    const l = Object.assign(document.createElement('a'), { href: url, download: nom })
    document.body.appendChild(l); l.click(); l.remove()
    setTimeout(() => URL.revokeObjectURL(url), 2000)
  }
  const telechargerEnv = () => telecharger(portainer.texte, 'homelab.env')
  // 0.20 : le homelab, chaque ${VAR} remplacé par sa valeur (règles de Docker Compose, commentaires intacts), dans la page seulement
  const resolu = $derived(valeurs && texteStack ? resoudre(texteStack, valeurs) : null)

  // 0.19 : ce que voit le serveur (https, par quel signal, garde coupée ou non)
  let vu = $state(null)
  async function lireHttps() { try { vu = await api.get('/api/https') } catch { vu = null } }
  const PAR = { direct: 'servie en https', relais: 'https par le relais Tailscale Serve', origine: 'https d\'après le navigateur', machine: 'ouverte sur la machine même' }

  onMount(() => { lireStack(); lireCle(); lireExports(); lireHttps() })
  const ancien = $derived(exports[0] ? (Date.now() - new Date(exports[0].le).getTime()) / 86400000 > 30 : false)
</script>

<div class="stack">

  {#if message}<p class="sticky top-2 z-10 mb-3 break-words rounded-xl border border-[var(--app)] bg-card px-4 py-2 text-secondaire" role="status" id="message-variables">{message}</p>{/if}

  {#if !securise}
    <p class="mb-3 rounded-2xl border border-destructive/60 bg-card p-4 text-secondaire" role="alert" aria-label="Page non sûre">
      L'Anneau est ouvert en <strong>http</strong> : chiffrer et ouvrir un export sont désactivés, car une page servie en clair sur le réseau
      peut être modifiée en route et lire ce qu'on y colle.
      {#if pile.adresse_https}
        <!-- 0.10.1 : adresse tirée des tuiles https (Tailscale Serve) ; Tailscale doit être allumé sur l'appareil -->
        <a class="font-semibold underline" href="{pile.adresse_https}/#/reglages/stack" id="lien-https">Ouvrir cette page en https</a>
        (<code class="break-all">{pile.adresse_https}</code>, Tailscale allumé sur cet appareil),
      {:else}
        Ouvre l'Anneau par son adresse <strong>https</strong> (Tailscale, port 9094),
      {/if}
      ou déchiffre sur le PC avec <code>age -d -i cle.txt export.age</code> (fiche « L'Anneau ne démarre plus » du coffre).
    </p>
  {/if}

  {#if vu}
    <p class="mb-3 text-petit text-muted-foreground" id="vu-par-l-anneau">Vu par l'Anneau : page {vu.https ? PAR[vu.par] : 'en http'}{vu.garde ? '' : ' · garde https coupée (ANNEAU_GARDE_HTTPS=non)'}.</p>
  {/if}

  <!-- ===================================================== 1. le homelab -->
  <section class="rounded-2xl border bg-card p-5" aria-label="Le homelab" id="section-fichiers" tabindex="-1">
    <h2 class="text-intertitre font-semibold">Le homelab</h2>
    <p class="mt-1 text-secondaire">
      {#if pile.present}<code>homelab.yml</code> importé {quand(pile.le)} : {pile.services.length} service(s), {pile.variables.length} variable(s).
      {:else}<code>homelab.yml</code> n'est pas encore importé : sans lui, la liste des variables attendues est vide.{/if}
    </p>
    <p class="mt-1 text-secondaire text-muted-foreground">Le coffre fait foi : copie le bloc YAML de la note <em>homelab.yml</em> et colle-le ci-dessous (les lignes ``` sont retirées toutes seules), ou importe-le en fichier. Il ne doit contenir que des références <code>${'{'}…{'}'}</code> : une valeur en clair fait tout refuser.</p>
    <input bind:this={champStack} class="sr-only" type="file" accept=".yml,.yaml,text/yaml,text/plain" aria-label="Choisir homelab.yml" onchange={importerStack} />
    <div class="mt-3 flex flex-wrap items-center gap-3">
      <Button variant="outline" onclick={() => champStack?.click()}>Importer homelab.yml</Button>
      {#if pile.present}<Button variant="outline" href="/api/stack/fichier" download="homelab.yml">Télécharger homelab.yml</Button>{/if}
    </div>
    <!-- 0.20 : coller le homelab ; il remplace homelab.yml, vérifié par le serveur comme un fichier importé -->
    <label class="mt-4 grid gap-1 text-secondaire" for="coller-homelab">Ou coller le homelab
      <textarea id="coller-homelab" bind:value={colleStack} rows="6" spellcheck="false" autocomplete="off" placeholder="services:&#10;  …" class="w-full min-w-0 rounded-xl border bg-background p-3 font-mono text-secondaire"></textarea>
    </label>
    <div class="mt-2 flex flex-wrap gap-3">
      <!-- 0.26 : tant qu'il n'y a rien à enregistrer, le bouton est en pourtour seul (jamais un bouton plein grisé) -->
      <Button variant="valider" attente={!colleStack.trim()} pourquoi="Colle d'abord le homelab, ou importe le fichier." disabled={envoiStack} onclick={enregistrerStack}>{envoiStack ? 'Vérification…' : 'Enregistrer le homelab'}</Button>
      {#if colleStack}<Button variant="outline" onclick={() => (colleStack = '')} disabled={envoiStack}>Effacer</Button>{/if}
    </div>
  </section>

  <!-- ===================================================== 2. les environnements et les variables de la stack -->
  <section class="mt-3 rounded-2xl border bg-card p-5" aria-label="Environnements et variables de la stack" id="section-variables" tabindex="-1">
    <h2 class="text-intertitre font-semibold">Environnements et variables de la stack</h2>
    <p class="mt-1 text-secondaire text-muted-foreground">Dans Portainer › Stacks › homelab › Editor › Environment variables › <em>Advanced mode</em> : tout copier, coller ici, puis comparer avec les variables que la stack attend. Rien n'est envoyé à l'Anneau : la comparaison se fait dans la page.</p>
    <label class="sr-only" for="texte-portainer">Environnement de Portainer</label>
    <textarea id="texte-portainer" bind:value={colle} rows="5" spellcheck="false" autocomplete="off" disabled={!securise}
      placeholder={securise ? 'NOM=valeur, une par ligne' : 'Désactivé en http'} class="mt-3 w-full min-w-0 rounded-xl border bg-background p-3 font-mono text-secondaire"></textarea>
    <input bind:this={champEnv} class="sr-only" type="file" accept=".env,text/plain" aria-label="Choisir un fichier d'environnement" onchange={choisirEnv} />
    <div class="mt-2 flex flex-wrap gap-3">
      <Button variant="relancer" attente={!colle.trim()} pourquoi="Colle d'abord l'environnement de Portainer." disabled={!securise} onclick={comparer}>Comparer avec la stack</Button>
      <Button variant="outline" onclick={() => champEnv?.click()} disabled={!securise}>Choisir un fichier</Button>
    </div>

    {#if valeurs}
      <div class="mt-3 grid gap-2 rounded-xl border p-3 text-secondaire" role="group" aria-label="Valeurs ouvertes">
        <p>Valeurs lues dans <strong class="break-words">{ouvertes.source}</strong>, dans cette page seulement.
          {#if pile.present}{manquantes.length ? `${manquantes.length} variable(s) à remplir absente(s) ou vide(s).` : 'Toutes les variables à remplir ont une valeur.'}{/if}</p>
        {#if manquantes.length}
          <Repliable titre="À remplir" nombre={manquantes.length}>
            <ul class="grid gap-1 px-2 text-secondaire" aria-label="Variables à remplir">{#each manquantes as v (v.nom)}<li><code class="break-all">{v.nom}</code></li>{/each}</ul>
          </Repliable>
        {/if}
        {#if inconnues.length}
          <Repliable titre="La stack n'utilise plus" nombre={inconnues.length}>
            <p class="px-2 pb-1 text-muted-foreground">Ces variables sont dans l'environnement collé, mais plus dans le homelab : elles ne sont pas reprises dans le texte à coller dans Portainer.</p>
            <ul class="grid gap-1 px-2 text-secondaire" aria-label="Variables que la stack n'utilise plus">{#each inconnues as n (n)}<li><code class="break-all">{n}</code></li>{/each}</ul>
          </Repliable>
        {/if}
        <div class="flex flex-wrap gap-3">
          <Button variant="outline" onclick={oublier}>Oublier les valeurs</Button>
        </div>
      </div>

      <!-- 0.20 : les variables à coller dans Portainer -->
      <div class="mt-3 grid gap-2 rounded-xl border p-3 text-secondaire" role="group" aria-label="Variables à coller dans Portainer">
        <h3 class="font-semibold">Variables à coller dans Portainer</h3>
        <p class="text-muted-foreground">{portainer.n} ligne(s) pour Portainer › Stacks › homelab › <em>Environment variables</em> › <em>Advanced mode</em> (tout remplacer). Les facultatives absentes ne sont pas écrites : leur défaut est gardé.</p>
        <p class="text-[var(--app-texte)]">Mots de passe et jetons en clair dans cette zone.</p>
        <label class="sr-only" for="texte-recoller">Texte à recoller dans Portainer</label>
        <textarea id="texte-recoller" readonly rows="8" spellcheck="false" value={portainer.texte} onfocus={(ev) => ev.currentTarget.select()} class="w-full min-w-0 rounded-xl border bg-background p-3 font-mono text-secondaire"></textarea>
        <div class="flex flex-wrap gap-3">
          <Button onclick={() => copier(portainer.texte, 'Texte pour Portainer')}>Copier les variables</Button>
          <Button variant="outline" onclick={telechargerEnv}>Télécharger homelab.env</Button>
        </div>
      </div>

      <!-- 0.20 : le homelab avec ses valeurs (replié, masqué, jamais envoyé au serveur) -->
      <div class="mt-3 grid gap-2 rounded-xl border p-3 text-secondaire" role="group" aria-label="Homelab avec ses valeurs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="font-semibold">Homelab avec ses valeurs</h3>
          <Button variant="outline" aria-expanded={resoluDeplie} aria-controls="bloc-resolu" onclick={() => { resoluDeplie = !resoluDeplie; if (!resoluDeplie) voirResolu = false }}>{resoluDeplie ? 'Replier' : 'Déplier'}</Button>
        </div>
        {#if resoluDeplie}
          <div id="bloc-resolu" class="grid gap-2">
            {#if !pile.present || !texteStack}
              <p class="text-muted-foreground">Enregistre d'abord le homelab plus haut (importer ou coller).</p>
            {:else if resolu}
              <p>{resolu.remplacees.length} variable(s) remplacée(s) par leur valeur ; les valeurs par défaut (<code>${'{'}VAR:-…{'}'}</code>) sont appliquées ; les commentaires ne sont pas touchés. Rien n'est envoyé à l'Anneau.</p>
              {#if resolu.manquantes.length}
                <div id="non-remplies">
                  <Repliable titre="Non remplies (laissées telles quelles)" nombre={resolu.manquantes.length}>
                    <ul class="grid gap-1 px-2" aria-label="Variables non remplies">{#each resolu.manquantes as n (n)}<li><code class="break-all">{n}</code></li>{/each}</ul>
                  </Repliable>
                </div>
              {/if}
              <div class="flex flex-wrap gap-3">
                <Button variant="outline" aria-pressed={voirResolu} onclick={() => (voirResolu = !voirResolu)}>{voirResolu ? 'Masquer' : 'Afficher'}</Button>
                <Button onclick={() => copier(resolu.texte, 'Homelab avec ses valeurs')}>Copier le homelab</Button>
                <Button variant="outline" onclick={() => telecharger(resolu.texte, 'homelab-avec-valeurs.yml')}>Télécharger</Button>
              </div>
              {#if voirResolu}
                <p class="text-[var(--app-texte)]">Mots de passe et jetons en clair dans cette zone.</p>
                <label class="sr-only" for="texte-resolu">Homelab avec ses valeurs</label>
                <textarea id="texte-resolu" readonly rows="14" spellcheck="false" value={resolu.texte} onfocus={(ev) => ev.currentTarget.select()} class="w-full min-w-0 rounded-xl border bg-background p-3 font-mono text-petit"></textarea>
              {:else}
                <p class="text-muted-foreground">Valeurs masquées : « Afficher » pour les voir, ou copie directement.</p>
              {/if}
            {/if}
          </div>
        {/if}
      </div>
    {/if}

    <!-- 0.26 : la liste des variables : un bloc repliable, un nom par ligne -->
    <div class="mt-4">
      <label class="sr-only" for="cherche-variable">Chercher une variable</label>
      <input id="cherche-variable" type="search" bind:value={cherche} placeholder="Chercher : variable ou service" class="mb-2 h-11 w-full min-w-0 rounded-xl border bg-background px-3 text-courant" />
      {#if !pile.present}
        <p class="text-secondaire text-muted-foreground">Enregistre le homelab plus haut pour voir la liste.</p>
      {:else}
        <!-- le seuil du Repliable est figé au montage : une recherche remonte le bloc, ouvert, sur les seules lignes trouvées -->
        {#key !!cherche.trim()}
        <Repliable titre="Variables attendues" nombre={liste.length} ouvert={cherche.trim() ? true : undefined}>
          <ul id="liste-variables" class="divide-y text-secondaire" aria-label="Liste des variables">
            {#each liste as v (v.nom)}
              <li class="grid gap-1 px-2 py-2">
                <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <code class="break-all font-medium">{v.nom}</code>
                  {#if v.defaut === null}<span class="text-petit text-[var(--app-texte)]">à remplir</span>{:else}<span class="text-petit text-muted-foreground">facultative{v.defaut ? ` (défaut : ${v.defaut})` : ''}</span>{/if}
                  {#if lienNote(coffre, noteVariable(v.nom))}<a class="text-petit underline underline-offset-4" href={lienNote(coffre, noteVariable(v.nom))}>Note dans le coffre</a>{/if}
                </div>
                <p class="break-words text-muted-foreground">{v.services.join(', ')}</p>
                {#if valeurs}
                  <p class="flex flex-wrap items-center gap-2 break-all">
                    {#if !a(v.nom)}<span class="text-muted-foreground">absente</span>
                    {:else if sensible(v.nom) && !visibles[v.nom]}<span class="text-muted-foreground">••••••</span> <Button variant="outline" aria-label={'Afficher la valeur de ' + v.nom} onclick={() => (visibles[v.nom] = true)}>Afficher</Button>
                    {:else}<span class="select-all">{valeurs[v.nom] || '(vide)'}</span>{#if sensible(v.nom)} <Button variant="outline" aria-label={'Masquer la valeur de ' + v.nom} onclick={() => (visibles[v.nom] = false)}>Masquer</Button>{/if}{/if}
                  </p>
                {/if}
              </li>
            {:else}
              <li class="px-2 py-2 text-muted-foreground">Aucune variable ne correspond.</li>
            {/each}
          </ul>
        </Repliable>
        {/key}
      {/if}
    </div>
    <div class="mt-4 flex flex-wrap items-end gap-3">
      <label class="grid gap-1 text-secondaire" for="adresse-coffre">Adresse de Nexlore (liens vers les notes du coffre)
        <input id="adresse-coffre" type="url" inputmode="url" placeholder="https://<NAS>:9101" bind:value={coffre} class="h-11 min-w-0 rounded-xl border bg-background px-3 text-courant" />
      </label>
      <Button variant="outline" onclick={changerCoffre}>Enregistrer l'adresse</Button>
    </div>
  </section>

  <!-- ===================================================== 3. le chiffrement -->
  <section class="mt-3 rounded-2xl border bg-card p-5" aria-label="Chiffrement" id="section-chiffrement" tabindex="-1">
    <h2 class="text-intertitre font-semibold">Chiffrement</h2>
    <p class="mt-1 text-secondaire" aria-label="Clé publique">
      {#if cle}Clé publique : <code class="break-all">{cle}</code><br /><span class="text-muted-foreground">Empreinte à comparer avec la copie du coffre : <strong class="text-foreground">{empreinte(cle)}</strong></span>
      {:else}Pas encore de clé publique : rien ne peut être chiffré.{/if}
    </p>
    {#if cle}
      <label class="mt-2 inline-flex min-h-11 items-center gap-2 text-secondaire"><input type="checkbox" bind:checked={remplacer} class="size-4 accent-[var(--app)]" /> Remplacer la clé actuelle (les exports déjà rangés resteront lisibles seulement avec l'ancienne clé privée)</label>
    {/if}
    {#if paire}
      <div class="mt-3 grid gap-2 rounded-xl border border-[var(--app)] p-3" role="group" aria-label="Nouvelle paire">
        <p class="text-secondaire"><strong>Clé privée, montrée une seule fois.</strong> Range-la dans le gestionnaire de mots de passe, hors du NAS. L'Anneau ne la garde pas : sans elle, les exports sont illisibles.</p>
        <label class="sr-only" for="cle-privee-neuve">Clé privée neuve</label>
        <textarea id="cle-privee-neuve" readonly rows="2" spellcheck="false" class="min-w-0 rounded-xl border bg-background p-2 font-mono text-secondaire break-all" value={paire.privee} onfocus={(ev) => ev.currentTarget.select()}></textarea>
        <div class="flex flex-wrap items-center gap-3">
          <Button variant="outline" onclick={() => copier(paire.privee, 'Clé privée')}>Copier la clé privée</Button>
          <label class="inline-flex min-h-11 items-center gap-2 text-secondaire"><input type="checkbox" bind:checked={rangee} class="size-4 accent-[var(--app)]" /> Je l'ai rangée hors de la maison</label>
        </div>
        <p class="text-secondaire text-muted-foreground">Clé publique qui va avec : <code class="break-all">{paire.publique}</code> (empreinte {empreinte(paire.publique)})</p>
        <div class="flex flex-wrap gap-3">
          <Button variant="valider" attente={!rangee} pourquoi="Range d'abord la clé privée hors de la maison, puis coche la case." onclick={adopterPaire}>Utiliser cette paire</Button>
          <Button variant="outline" onclick={() => { paire = null; rangee = false }}>Abandonner</Button>
        </div>
      </div>
    {:else}
      <div class="mt-3 flex flex-wrap items-end gap-3">
        <Button variant="outline" onclick={generer} disabled={!securise}>Générer une paire de clés</Button>
        <label class="grid min-w-0 flex-1 basis-60 gap-1 text-secondaire" for="cle-publique">Ou poser une clé publique (age1…)
          <input id="cle-publique" type="text" autocomplete="off" spellcheck="false" bind:value={cleSaisie} placeholder="age1…" class="h-11 min-w-0 rounded-xl border bg-background px-3 text-courant" />
        </label>
        <Button variant="outline" onclick={enregistrerSaisie} disabled={!securise}>Enregistrer la clé</Button>
      </div>
    {/if}

    <h3 class="mt-5 font-semibold">Chiffrer l'environnement de Portainer</h3>
    <p class="mt-1 text-secondaire text-muted-foreground">Le texte collé plus haut est chiffré dans la page avec la clé publique ; seul le texte chiffré part vers l'Anneau. À refaire après chaque changement de variable.</p>
    {#if ancien}<p class="mt-2 text-secondaire text-[var(--app-texte)]">Le dernier export a plus de 30 jours.</p>{/if}
    <div class="mt-2 flex flex-wrap gap-3">
      <Button variant="valider" attente={!colle.trim()} pourquoi="Colle d'abord l'environnement de Portainer, plus haut." disabled={!securise} onclick={chiffrerEtRanger}>Chiffrer et ranger</Button>
    </div>

    <!-- Les exports rangés : une ligne chacun (date, taille), comme dans le Journal ; jamais un nom de fichier -->
    <div id="section-exports" tabindex="-1" class="mt-5">
      <h3 class="font-semibold">Exports chiffrés</h3>
      {#if exports.length}
        <label class="mt-2 grid gap-1 text-secondaire" for="cle-privee">Clé privée, pour ouvrir un export (jamais gardée ni envoyée)
          <input id="cle-privee" type="password" autocomplete="off" spellcheck="false" bind:value={privee} disabled={!securise} placeholder="AGE-SECRET-KEY-1…" class="h-11 min-w-0 rounded-xl border bg-background px-3 font-mono text-courant" />
        </label>
        <Repliable titre="Exports rangés" nombre={exports.length} class="mt-2">
          <ul class="divide-y text-secondaire" aria-label="Liste des exports">
            {#each exports as x (x.nom)}
              <li class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-2 py-2">
                <span>Export chiffré · {dateHeure(x.le)} · {taille(x.taille)}</span>
                <span class="flex flex-wrap gap-2">
                  <Button variant="outline" href={`/api/variables-chiffrees/${x.nom}`} download={x.nom} aria-label={'Télécharger l\'export du ' + dateHeure(x.le)}>Télécharger</Button>
                  <Button variant="outline" attente={!privee} pourquoi="Saisis d'abord la clé privée, au-dessus de la liste." disabled={!securise} onclick={() => ouvrir(x)} aria-label={'Ouvrir l\'export du ' + dateHeure(x.le)}>Ouvrir</Button>
                </span>
              </li>
            {/each}
          </ul>
        </Repliable>
      {:else}
        <p class="mt-1 text-secondaire text-muted-foreground">Aucun export chiffré rangé.</p>
      {/if}
    </div>
  </section>
</div>

<style>
  section:focus, div:focus { outline: none; }
</style>
