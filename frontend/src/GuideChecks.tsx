import { Download } from 'lucide-react'
import { fmt, Row, useAtlas } from './data'
import { BookButton } from './Guide'

function finding(note: Row) {
  if (note.matched.length) return 'Shared references'
  if (note.rev && note.prima) return 'Name in both sources'
  if (note.rev) return 'UESP only'
  if (note.prima) return 'Prima name only'
  return 'Game record only'
}

function revision(title: string, id: number) {
  return (
    'https://en.uesp.net/w/index.php?title=' +
    encodeURIComponent(title) +
    '&oldid=' +
    id
  )
}

export function StoryEvidence({ note, status }: { note?: Row; status?: Row }) {
  const { directory } = useAtlas()
  if (!note) return null
  const matches = note.matched.map((cue: string | Row) =>
    typeof cue === 'string' ? cue : cue.value + ' (p. ' + cue.page + ')',
  )
  return (
    <section className="storyEvidence">
      <h3>Background check</h3>
      <p>
        <strong>{finding(note)}</strong>
        {matches.length ? ' · ' + matches.join(' · ') : ''}
      </p>
      <p>
        {matches.length
          ? 'These subjects appear in both the UESP entry and the local guide near this name.'
          : note.prima
            ? 'The guide mentions the name. No further shared detail was established.'
            : directory.guide
              ? 'No clear name match in the indexed Prima guide.'
              : 'No matching Prima PDF was available at build time.'}
      </p>
      {note.rev > 0 && (
        <a
          className="link"
          href={revision(note.title, note.rev)}
          target="_blank"
          rel="noreferrer"
        >
          Adapted from UESP contributors · revision {note.rev} · CC BY-SA 2.5 ↗
        </a>
      )}
      {status && (
        <>
          <h3>Essential status</h3>
          <p>
            {status.label} at the start of the game.{' '}
            {status.condition && status.condition + '. '}
            {status.review &&
              'Check this entry against your quest stage. The sources differ or a match is missing.'}
          </p>
          <a
            className="link"
            href={revision(status.source, status.revision)}
            target="_blank"
            rel="noreferrer"
          >
            {status.source.replace(':', ' · ')} · revision {status.revision} ↗
          </a>
          <p>
            {status.listed
              ? 'Listed by UESP.'
              : 'No matching list entry. The game record supplies the starting flag.'}
            {status.summary && ' Article entry · ' + status.summary}
          </p>
        </>
      )}
      {!!note.pages?.length && (
        <div className="line wrap">
          {note.pages.map((n: number) => (
            <BookButton key={n} start={n} end={n} />
          ))}
        </div>
      )}
      <details className="storyHashes">
        <summary>Summary and source checksums</summary>
        {Object.entries<string>({
          Summary: note.checksum,
          'UESP article': note.wikiHash,
          'Essential status': status?.checksum,
          'UESP essential list': status?.sourceHash,
          'UESP list entry': status?.rowHash,
          'Prima PDF': directory.guide,
          ...Object.fromEntries(
            Object.entries(note.pageHashes).map(([n, h]) => [
              'Prima p. ' + n,
              h,
            ]),
          ),
        }).map(
          ([label, value]) =>
            value && (
              <div className="hashLine" key={label}>
                {label} SHA-256 <code>{value}</code>
              </div>
            ),
        )}
      </details>
    </section>
  )
}

// Only reference fields are exported. The active journal is never read.
export function storyReport(d: Row) {
  return {
    schema: 1,
    snapshot: d.snapshot,
    directorySHA256: d.checksum,
    sourceArchiveSHA256: d.referenceArchive,
    primaSHA256: d.guide,
    coverage: d.coverage,
    people: d.rows.map((r: Row) => ({
      id: r.id,
      name: r.name,
      finding: finding(r.story),
      story: r.story,
      essential: r.essential,
      gameSHA256: r.recordHash,
      profileSHA256: r.checksum,
    })),
    places: Object.values<Row>(d.placeStories).map((story) => ({
      id: story.id,
      finding: finding(story),
      story,
    })),
  }
}

export function StoryCoverage() {
  const { directory: d, remote } = useAtlas()
  if (!d?.coverage) return null
  const { people, places, essential, conditional, review } = d.coverage
  function save() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(storyReport(d), null, 2)], {
        type: 'application/json',
      }),
    )
    const a = document.createElement('a')
    a.href = url
    a.download = 'Atlas-Story-Checks.json'
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <div className="storyCoverage">
      <h3>Background checks</h3>
      {[
        ['People', people],
        ['Locations', places],
      ].map(([name, row]) => (
        <div className="checkLine" key={name}>
          <strong>
            {name} · {fmt(row.total)}
          </strong>
          <span>
            {fmt(row.shared)} with shared details · {fmt(row.both - row.shared)}{' '}
            name only in both · {fmt(row.total - row.both)} without a second
            match
          </span>
        </div>
      ))}
      <p>
        {fmt(essential)} initially essential · {fmt(conditional)} quest
        conditions · {fmt(review)} status checks to review
      </p>
      <p>
        Shared references are automatic comparisons. SHA-256 checks detect
        changes to the text and evidence. They cannot establish that every
        statement is correct.
      </p>
      {!remote && (
        <button className="link" onClick={save}>
          <Download size={16} /> Download all background checks
        </button>
      )}
    </div>
  )
}
