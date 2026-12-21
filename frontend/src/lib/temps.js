// Durées et dates affichées. Les DATES passent par lib/dates.ts (socle 0.17.0, format.md § 11) : « 20 déc. 2026, 11:06 »,
// jamais « il y a 24 j » ni un format machine. Le relatif (« il y a 15 s ») ne sert qu'à l'état d'un service ou d'une
// vérification de moins d'un jour : au-delà, la date.
import { ilYA, ilYAOuDate, dateHeure } from '$lib/dates.ts'

/** « il y a 15 s » (moins d'un jour) ou « 20 déc. 2026, 11:06 » : un état qui vieillit (vérification, relecture). */
export const quand = (iso, maintenant = Date.now()) => ilYAOuDate(iso, maintenant)

/** « depuis 4 min » (moins d'un jour) ou « depuis le 17 déc. 2026, 10:12 » : une panne, une extinction. */
export function depuis(iso, maintenant = Date.now()) {
  const r = ilYA(iso, maintenant)
  if (r === "à l'instant") return r
  if (r) return 'depuis ' + r.replace(/^il y a /, '')
  const d = dateHeure(iso)
  return d ? 'depuis le ' + d : ''
}

/** Une durée en secondes : « 40 s », « 12 min », « 3 h » (le temps que dure une chose, pas une date). */
export const secondes = (n) => (n == null ? '' : n < 60 ? `${n} s` : n < 3600 ? `${Math.round(n / 60)} min` : `${Math.round(n / 3600)} h`)

/** « 9,1 Ko » (virgule française), « 812 o », « 1,2 Mo ». */
export function taille(octets) {
  const n = Math.max(0, Number(octets) || 0)
  if (n < 1024) return `${n} o`
  const v = n < 1048576 ? n / 1024 : n / 1048576
  return `${(Math.round(v * 10) / 10).toString().replace('.', ',')} ${n < 1048576 ? 'Ko' : 'Mo'}`
}
