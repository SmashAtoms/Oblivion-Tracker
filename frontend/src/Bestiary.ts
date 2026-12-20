import { useQuery } from '@tanstack/react-query'
import { api, Row, useAtlas } from './data'
import { foldName, supplement } from './Directory'

export const creatureHref = (name: string) =>
  '#creatures/' + encodeURIComponent(name)
export const creaturePhoto = (r: Row) =>
  r.image
    ? '/atlas-creatures/' + r.image
    : api + 'art/creature/' + encodeURIComponent(r.photo || '')

export function useBestiary() {
  const { manifest } = useAtlas()
  const snapshot = manifest?.snapshot_id
  return useQuery<Row>({
    queryKey: ['reference/creatures', snapshot],
    queryFn: async () => {
      const data = await supplement('creatures', snapshot)
      const byName: Row = {},
        bySpell: Row = {},
        links: Row = {}
      for (const r of data.creatures) {
        r.spells = []
        byName[r.name] = r
        links[r.name] = { href: creatureHref(r.name) }
        if (!r.name.endsWith('s')) links[r.name + 's'] = links[r.name]
      }
      for (const s of data.summons) {
        bySpell[s.id] = s
        for (const t of s.actors) byName[t.entry].spells.push(s)
      }
      for (const r of data.creatures) {
        r.search = foldName(
          [
            r.name,
            r.group,
            r.family,
            r.actor.id,
            r.actor.editor,
            r.actor.soul,
            r.blurb,
            ...r.drops.map((d: Row) => d.name),
            ...r.actor.abilities.flatMap((a: Row) => [
              a.name,
              ...a.effects.map((e: Row) => e.name),
            ]),
            ...r.spells.map((s: Row) => s.name),
          ].join(' '),
        )
      }
      return { ...data, byName, bySpell, links }
    },
    enabled: !!snapshot,
    staleTime: Infinity,
  })
}

export function creatureLevel(a: Row, player: number) {
  return a.scaled
    ? Math.max(
        1,
        a.minLevel,
        Math.min(player + a.level, a.maxLevel || Infinity),
      )
    : a.level
}
export function stat(a: Row, key: string, player: number) {
  if (a[key] == null) return null
  return a.scaled ? a[key] * creatureLevel(a, player) : a[key]
}
export function summonAt(spell: Row, level: number) {
  return (
    spell.actors.filter((t: Row) => t.min <= level).at(-1) || spell.actors[0]
  )
}
export const summonHP = (spell: Row, level: number) =>
  stat(summonAt(spell, level).actor, 'health', level) ??
  spell.checks.uesp?.health
export const spellTitle = (name: string) => name.replaceAll('~', '')
