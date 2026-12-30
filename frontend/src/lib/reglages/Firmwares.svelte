<script>
  // 0.31.0 : les appareils flashés à la main (cadres PicPak) : version installée face à la version publiée. Un clic sur la
  // ligne ouvre les dernières modifications du firmware (GitHub), les nouvelles d'abord, celle qui est installée marquée.
  // Les titres viennent des auteurs du firmware : montrés comme du texte, jamais comme du HTML.
  import ChevronDown from '@lucide/svelte/icons/chevron-down'
  import { api } from '$lib/api.js'
  import { onMount } from 'svelte'

  let liste = $state(null)
  let echec = $state('')
  const jour = (d) => new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' })
  const etat = (f) => f.erreur ? 'publié : non lu' : f.a_jour ? 'à jour'
    : f.plus ? `plus de ${f.nouveaux} modifications depuis` : `${f.nouveaux} modification${f.nouveaux > 1 ? 's' : ''} depuis`
  onMount(async () => { try { liste = (await api.get('/api/firmwares')).firmwares } catch (x) { liste = []; echec = x?.message || String(x) } })
</script>

{#if echec}<p class="mt-3 text-secondaire text-destructive" role="alert">{echec}</p>{/if}
{#if liste?.length}
  <h3 class="mt-4 text-secondaire font-semibold">Appareils flashés à la main</h3>
  {#each liste as f (f.cle)}
    <details class="firmware mt-2 rounded-xl border" data-firmware={f.cle}>
      <summary class="flex min-h-11 cursor-pointer items-center gap-3 px-3 py-2">
        <span class="min-w-0 flex-1">
          <b class="font-semibold">{f.nom}</b>
          <span class="block text-secondaire text-muted-foreground">Installé {f.version || f.commit} · Publié {f.publiee || '—'}</span>
        </span>
        <span class="etat text-petit" class:neuf={f.a_jour === false}>{etat(f)}</span>
        <ChevronDown class="fleche size-4 shrink-0" aria-hidden="true" />
      </summary>
      <div class="border-t px-3 py-3 text-secondaire">
        {#if f.erreur}<p class="text-destructive" role="alert">{f.erreur}.</p>
        {:else}
          <p class="text-muted-foreground">Ce dépôt n'a pas de journal des versions : voici ses dernières modifications du firmware, en anglais.</p>
          <ul class="mt-2 grid gap-2" aria-label={'Modifications du firmware de ' + f.nom}>
            {#each f.changements as c (c.commit)}
              <li>
                <a href={c.lien} target="_blank" rel="noopener noreferrer" class="underline underline-offset-4">{c.titre || c.commit}</a>
                <small class="block text-petit text-muted-foreground">{jour(c.date)} · {c.commit}{#if c.nouveau}{' · '}<b class="neuf">nouveau</b>{/if}{#if c.installe}{' · '}<b>installé ici</b>{/if}</small>
              </li>
            {/each}
          </ul>
        {/if}
        <p class="mt-3"><a href={f.lien} target="_blank" rel="noopener noreferrer" class="inline-flex min-h-11 items-center underline underline-offset-4">Tout voir sur GitHub</a></p>
        <p class="text-petit text-muted-foreground">La version installée est celle écrite dans <code>services.yaml</code> : à changer après un flashage.</p>
      </div>
    </details>
  {/each}
{/if}

<style>
  .firmware { overflow-wrap: anywhere; }
  .firmware summary { list-style: none; }
  .firmware summary::-webkit-details-marker { display: none; }
  .firmware :global(.fleche) { transition: transform 0.15s; }
  .firmware[open] :global(.fleche) { transform: rotate(180deg); }
  .etat { color: var(--muted-foreground); text-align: right; max-width: 45%; }
  .neuf { color: var(--spectre); }
  @media (prefers-reduced-motion: reduce) { .firmware :global(.fleche) { transition: none; } }
</style>
