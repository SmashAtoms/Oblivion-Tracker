import type { ReactNode } from 'react'
import { ArrowDown, ArrowUp } from 'lucide-react'
import { Row } from './data'
import { cityHref } from './Almanac'
import { hallHref, QuestDownload } from './QuestIndex'

type GuideProps = {
  guide: Row
  link: (text: string, map?: boolean) => ReactNode
}
export function scrollToEntry(id: string) {
  const target = document.getElementById(id)
  target?.focus({ preventScroll: true })
  target?.scrollIntoView({ block: 'start' })
}
export function Briefing({ guide: q, link }: GuideProps) {
  const facts = [
    ['Quest giver', q.giver],
    ['Locations', q.loc],
    ['Requirements', q.requirements],
    ['Reward', q.reward],
    ['Fame / Infamy', q.fame || 'No change listed'],
  ]
  const branches = q.halls.filter(
    (h: string) => !q.giver.includes(h) && !q.loc.includes(h),
  )
  return (
    <>
      <div className="summaryText">{link(q.objective, true)}</div>
      <dl className="questFacts">
        {facts
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{link(v)}</dd>
            </div>
          ))}
        {!!branches.length && (
          <div>
            <dt>Guild halls</dt>
            <dd>
              {branches.map((h: string, i: number) => (
                <span key={h}>
                  {i > 0 ? ' · ' : ''}
                  <a href={hallHref(h)}>{h}</a>
                </span>
              ))}
            </dd>
          </div>
        )}
        {q.after && (
          <div>
            <dt>Leads to</dt>
            <dd>{link(q.after)}</dd>
          </div>
        )}
      </dl>
      {!!q.starts.length && (
        <div className="startLinks">
          {q.starts.map((c: string) => (
            <span key={c}>
              <a href={'#quests/' + encodeURIComponent(c)}>{c} quests</a> ·{' '}
              <a href={cityHref(c)}>City guide</a>
            </span>
          ))}
        </div>
      )}
    </>
  )
}

export function QuickRoute({
  guide: q,
  link,
  onStage,
}: GuideProps & { onStage: (n: number) => void }) {
  return (
    <>
      <ol className="routeSteps">
        {q.quick.map((s: Row, i: number) => (
          <li
            key={i}
            id={'step-' + (i + 1)}
            tabIndex={-1}
            className={s.sub ? 'branch' : ''}
          >
            <div className="stepContent">
              <span>{link(s.text)}</span>
              <div className="stepJumps">
                {s.stages.map((n: number) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => onStage(n)}
                    title={
                      q.alignment === 'editorial'
                        ? 'Show this journal entry'
                        : 'Suggested journal entry based on shared terms'
                    }
                  >
                    {q.alignment === 'editorial' ? 'Stage ' : 'See stage '}
                    {n}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => scrollToEntry('part-' + s.part)}
                  aria-label={'Details for step ' + (i + 1)}
                  title={q.parts[s.part - 1].heading}
                >
                  Details <ArrowDown size={13} />
                </button>
              </div>
            </div>
          </li>
        ))}
      </ol>
      <div className="routeCredit">
        {q.route === 'UESP'
          ? 'Quick steps from UESPWiki'
          : 'Atlas checklist for this journal'}{' '}
        ·{' '}
        <a
          href={'https://en.uesp.net/w/index.php?oldid=' + q.uesp.revision}
          rel="noreferrer"
          target="_blank"
        >
          Source revision ↗
        </a>
        {q.alignment === 'suggested' &&
          q.quick.some((s: Row) => s.stages.length > 0) &&
          ' · Suggested stage links'}
      </div>
    </>
  )
}
export function Walkthrough({ guide: q, link }: GuideProps) {
  return (
    <>
      {q.insight && <p className="questInsight">{link(q.insight)}</p>}
      {q.parts.map((part: Row, i: number) => {
        const range = q.quick.flatMap((s: Row, n: number) =>
          s.part === i + 1 ? [n + 1] : [],
        )
        return (
          <div
            key={i}
            className="walkChapter"
            id={'part-' + (i + 1)}
            tabIndex={-1}
          >
            <div className="line split wrap">
              <h3>{part.heading}</h3>
              {range.length > 0 && (
                <button
                  className="returnStep"
                  type="button"
                  onClick={() => scrollToEntry('step-' + range[0])}
                >
                  <ArrowUp size={14} />
                  {range.length > 1
                    ? 'Steps ' + range[0] + '–' + range.at(-1)
                    : 'Step ' + range[0]}
                </button>
              )}
            </div>
            <p>{link(part.text)}</p>
            {!!part.reading.length && (
              <details className="chapterReading">
                <summary>Read more from UESP</summary>
                {part.reading.map((v: string, j: number) => (
                  <p key={j}>{link(v)}</p>
                ))}
              </details>
            )}
            {part.sections?.map((s: Row, n: number) => (
              <details key={n} className="chapterReading">
                <summary>{s.heading} · UESP</summary>
                {s.paragraphs.map((v: string, j: number) => (
                  <p key={j}>{link(v)}</p>
                ))}
              </details>
            ))}
          </div>
        )
      })}
    </>
  )
}
export function Tips({ guide: q, link }: GuideProps) {
  return (
    <section id="tips" className="guideTips">
      <h2>Good to know</h2>
      <ul>
        {q.notes.map((note: string, i: number) => (
          <li key={i}>{link(note)}</li>
        ))}
      </ul>
    </section>
  )
}
export function QuestEvidence({ guide: q }: { guide: Row }) {
  const logs = q.journal.reduce((n: number, s: Row) => n + s.logs, 0)
  const matched = q.journal.reduce((n: number, s: Row) => n + s.matched, 0)
  return (
    <details className="questEvidence">
      <summary>Walkthrough sources &amp; checksums</summary>
      <p>
        Checklist and guide adapted from{' '}
        <a
          href={'https://en.uesp.net/w/index.php?oldid=' + q.uesp.revision}
          rel="noreferrer"
          target="_blank"
        >
          UESPWiki contributors · revision {q.uesp.revision}
        </a>{' '}
        under{' '}
        <a
          href="https://creativecommons.org/licenses/by-sa/2.5/"
          target="_blank"
          rel="noreferrer"
        >
          CC BY-SA 2.5
        </a>
        . Archived February 2025.
      </p>
      <p>
        {q.route === 'UESP'
          ? q.uesp.steps + ' ordered steps match the archived checklist.'
          : 'This entry has an Atlas route for its own objectives.'}{' '}
        {q.uesp.hasJournal
          ? matched +
            ' of ' +
            logs +
            ' Classic journal texts matched UESP at the same stage after formatting was removed.'
          : 'No independent UESP journal table was found for this entry.'}
      </p>
      {q.prima.pages.length ? (
        <>
          <strong>
            Prima {q.prima.related ? 'related chapter' : 'guide'} · shared names
            and terms
          </strong>
          {q.prima.pages.map((p: Row) => (
            <p key={p.page}>
              Page {p.page} · {p.shared.join(', ') || 'No shared names found'}
            </p>
          ))}
        </>
      ) : (
        <p>No matching Prima pages checked.</p>
      )}
      <p>
        Page matches and suggested stages help you find the relevant passages.
        Checksums detect source changes and do not establish agreement on every
        detail.
      </p>
      <code>Quest SHA-256 · {q.checksum}</code>
      <QuestDownload />
    </details>
  )
}
