<script>
  // 0.13 : « Mis à jour depuis votre dernière visite ». Lue une fois par ouverture de l'Anneau (après une connexion, ou au
  // premier chargement avec une session valide) : les changements de version vus par la veille depuis le dernier « Vu ».
  // Rien à dire : pas de fenêtre. « Vu » enregistre l'heure côté serveur (une pour l'Anneau, pas par navigateur).
  import { onMount, tick } from 'svelte'
  import { api } from '$lib/api.js'
  import { ilYAOuDate } from '$lib/dates.ts'
  import { Button } from '$lib/components/ui/button/index.js'
  import Repliable from '$lib/components/Repliable.svelte'

  let changements = $state([])
  let erreur = $state('')
  let bouton = $state(null)

  onMount(async () => {
    try {
      changements = (await api.get('/api/versions/nouveautes')).changements || []
      if (changements.length) { await tick(); bouton?.focus() }
    } catch { changements = [] }          // l'Anneau répond mal : pas de fenêtre, l'écran dira le reste
  })

  async function vu() {
    erreur = ''
    try { await api.post('/api/versions/vues', { jusqu_a: changements[0]?.le }); changements = [] } catch (x) { erreur = x.message }
  }

  // 0.26 : une date commune (lib/dates.ts) : « 20 déc. 2026, 05:04 » ; l'état qui vieillit dit « il y a 5 min »
  const quand = (iso) => ilYAOuDate(iso)
</script>

{#if changements.length}
  <div class="voile">
    <div class="fenetre" role="dialog" aria-modal="true" aria-labelledby="titre-nouveautes">
      <h2 id="titre-nouveautes" class="plume">Mis à jour depuis votre dernière visite</h2>
      <Repliable titre="Applis mises à jour" nombre={changements.length} class="w-full">
        <ul>
          {#each changements as c (c.cle + c.le)}
            <li><b>{c.tuile}</b>{#if c.machine} <small>· {c.machine}</small>{/if} {c.de} → {c.vers} <small>({quand(c.le)})</small></li>
          {/each}
        </ul>
      </Repliable>
      {#if erreur}<p class="text-secondaire" role="alert">{erreur}</p>{/if}
      <Button class="h-11 px-6 text-courant" bind:ref={bouton} onclick={vu}>Vu</Button>
    </div>
  </div>
{/if}

<style>
  .voile { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; padding: max(1rem, env(safe-area-inset-top)) 1rem;
           background: rgb(10 8 6 / 0.72); }
  .fenetre { display: flex; flex-direction: column; align-items: flex-start; gap: 0.9rem; width: 100%; max-width: 28rem; max-height: 85dvh;
             overflow-y: auto; padding: 1.3rem 1.4rem; border: 1px solid color-mix(in srgb, var(--app) 45%, var(--border)); border-radius: 1.1rem;
             background: var(--card); box-shadow: 0 1rem 3rem rgb(0 0 0 / 0.5); }
  .plume { margin: 0; font-family: var(--plume); font-weight: 700; font-size: 2rem; line-height: 1.05; color: var(--app); }
  ul { display: grid; gap: 0.5rem; margin: 0; padding: 0; list-style: none; font-size: var(--text-courant); overflow-wrap: anywhere; }
  b { font-weight: 600; }
  small { color: var(--muted-foreground); font-size: var(--text-petit); }
</style>
