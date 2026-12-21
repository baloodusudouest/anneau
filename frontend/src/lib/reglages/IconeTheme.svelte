<script>
  // 0.19 : pictogramme de chaque thème des réglages (trait fin, comme les icônes des familles).
  // 0.26 : plus de {@html} (format.md § 12, contrôle de la CI) : chaque trait est un élément SVG décrit en données.
  let { id, taille = 20 } = $props()
  const t = (d) => ({ tag: 'path', d })
  const r = (x, y, width, height, rx) => ({ tag: 'rect', x, y, width, height, rx })
  const TRACES = {
    services: [r(4, 4, 7, 7, 1.5), r(13, 4, 7, 7, 1.5), r(4, 13, 7, 7, 1.5), r(13, 13, 7, 7, 1.5)],
    stack: [t('M12 4 3.5 8.5 12 13l8.5-4.5L12 4Z'), t('m3.5 12.5 8.5 4.5 8.5-4.5'), t('m3.5 16.5 8.5 4.5 8.5-4.5')],
    sauvegardes: [r(3.5, 4.5, 17, 4.5, 1), t('M5 9v9.5a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9'), t('M10 13h4')],
    liaisons: [t('M9 7V3.5M15 7V3.5'), t('M6.5 7h11v3.5a5.5 5.5 0 0 1-11 0V7Z'), t('M12 16v4.5')],
    maison: [t('M4 11.5 12 5l8 6.5'), t('M6.5 10v9h11v-9'), t('M10.5 19v-5h3v5')],
    journal: [t('M7 4.5h10a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1v-13a1 1 0 0 1 1-1Z'), t('M9 9h6M9 12.5h6M9 16h3.5')],
  }
</script>

<svg viewBox="0 0 24 24" width={taille} height={taille} fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  {#each TRACES[id] || [] as { tag, ...attributs }}<svelte:element this={tag} {...attributs} />{/each}
</svg>
