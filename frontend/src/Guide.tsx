import { useState, useMemo, useRef } from 'react'
import { PersonLink, Names } from './Directory'
import { useQuestIndex } from './QuestIndex'
import { wikiUrl } from './Almanac'
import { useBestiary } from './Bestiary'
import {
  Briefing,
  QuickRoute,
  Walkthrough,
  Tips,
  QuestEvidence,
  scrollToEntry,
} from './Walkthrough'
import {
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Eye,
  EyeOff,
  Star,
  ZoomIn,
  ZoomOut,
  Check,
} from 'lucide-react'
import { api, Row, query, useAtlas, pretty, fmt, param } from './data'
import { Notes, Modal } from './Journal'

function Reader({
  start,
  end,
  close,
}: {
  start: number
  end: number
  close: () => void
}) {
  const [n, set] = useState(start),
    [size, zoom] = useState(100)
  const [fail, error] = useState(false)
  const sheet = useRef<HTMLDivElement>(null)
  const turn = (p: number) => {
    set(p)
    error(false)
    sheet.current?.scrollTo(0, 0)
  }
  return (
    <Modal label="Prima guide" close={close}>
      <div className="reader">
        <div className="readerTools">
          <button
            aria-label="Previous page"
            disabled={n === 1}
            onClick={() => turn(n - 1)}
          >
            <ChevronLeft />
          </button>
          <span>
            Page <b>{n}</b> / 545
          </span>
          <button
            aria-label="Next page"
            disabled={n === 545}
            onClick={() => turn(n + 1)}
          >
            <ChevronRight />
          </button>
          <button
            aria-label="Zoom out"
            disabled={size === 75}
            onClick={() => zoom(size - 25)}
          >
            <ZoomOut />
          </button>
          <button
            aria-label="Zoom in"
            disabled={size === 400}
            onClick={() => zoom(size + 25)}
          >
            <ZoomIn />
          </button>
          <button className="link" onClick={() => turn(start)}>
            Return to p. {start}
            {end > start ? '–' + end : ''}
          </button>
        </div>
        <div className="paperView" ref={sheet}>
          {fail ? (
            <p>
              Could not read this page. Check the local Prima PDF and reopen the
              guide.
            </p>
          ) : (
            <img
              key={n}
              style={{ width: size + '%' }}
              src={api + 'art/page/' + n}
              alt={'Prima guide page ' + n}
              onError={() => error(true)}
            />
          )}
        </div>
      </div>
    </Modal>
  )
}
export function BookButton({
  start,
  end,
  related = false,
}: {
  start: number
  end: number
  related?: boolean
}) {
  const [reading, show] = useState(false)
  return (
    <>
      <button className="bookButton" onClick={() => show(true)}>
        <BookOpen size={18} />
        {related ? 'Related chapter' : 'Prima guide'} ·{' '}
        {start === end ? 'p. ' + start : 'pp. ' + start + '–' + end}
      </button>
      {reading && <Reader start={start} end={end} close={() => show(false)} />}
    </>
  )
}

const assistance = [
  'Speak to Prior Maborel for permission to take his paint horse from the stable.',
  'Brother Piner offers The Warp in the West, a Block skill book.',
  'Ask Eronor for a Repair Hammer. Jauffre can also unlock the supply chest.',
]
const aliases: Row = {
  'Lucien Lachance': 'Lucien_Lachance',
  'The Gray Fox': 'The_Gray_Fox',
  'the Gray Fox': 'The_Gray_Fox',
}
function entryLink(r: Row, open: (v: Row) => void, label: string, key: number) {
  if (r.href)
    return (
      <a
        key={key}
        href={r.href}
        onClick={
          r.place
            ? () =>
                sessionStorage.setItem(
                  'city:' + r.id,
                  JSON.stringify({ tab: 'Places', q: r.place }),
                )
            : undefined
        }
      >
        {label}
      </a>
    )
  if (r.type === 'locations' || r.type === 'context')
    return (
      <a key={key} href={'#locations/' + encodeURIComponent(r.id)}>
        {label}
      </a>
    )
  if (r.type === 'people') return <PersonLink r={r} label={label} key={key} />
  if (r.type === 'web')
    return (
      <a
        key={key}
        rel="noreferrer"
        target="_blank"
        href={'https://en.uesp.net/wiki/Oblivion:' + r.path}
      >
        {label} ↗
      </a>
    )
  return (
    <button key={key} className="inlineLink" onClick={() => open(r)}>
      {label}
    </button>
  )
}
function hyperlink(names: Row, open: (v: Row) => void) {
  const all: Row = { ...names }
  for (const [name, entry] of Object.entries(names))
    if (name.includes("'")) all[name.replaceAll("'", '’')] = entry
  if (all['The Gray Fox']) all['the Gray Fox'] = all['The Gray Fox']
  for (const [k, path] of Object.entries(aliases))
    if (!all[k]) all[k] = { type: 'web', path }
  const keys = Object.keys(all)
    .filter((k) => k.length >= 4)
    .sort((a, b) => b.length - a.length)
  const pattern = new RegExp(
    '\\b(' +
      keys.map((k) => k.replace(/[.*+?^$()|[\]\\]/g, '\\$&')).join('|') +
      ')\\b',
    'g',
  )
  return (s: string, map = false) =>
    s.split(pattern).map((v, i) => {
      if (i % 2 === 0) return v
      const target = all[v]
      return map && target.mapHref ? (
        <a key={i} href={target.mapHref}>
          {v}
        </a>
      ) : (
        entryLink(target, open, v, i)
      )
    })
}
function jump(id: string) {
  document.getElementById(id)?.scrollIntoView({ block: 'start' })
}

export function Article({ slug }: { slug: string }) {
  const beasts = useBestiary().data
  const { cid, open, change, busy, directory } = useAtlas()
  const index = query('reference/index'),
    ref = index.data
  const entries: Row[] = Object.values(ref?.articles || {})
  const base = entries.find((a) => a.ed === slug || a.id === slug)
  const supplement = useQuestIndex()
  const guide = base && supplement.data?.quests[base.ed]
  const meta = guide
    ? { ...base, start: guide.prima.start, end: guide.prima.end }
    : base
  const { data: r, error } = query(
    'quests/' + meta?.id + '?character_id=' + cid,
    !!meta,
  )
  const [revealed, reveal] = useState(false)
  const [focusStage, setStage] = useState<number | null>(null)
  const seeStage = (n: number) => {
    reveal(false)
    setStage(n)
    requestAnimationFrame(() => scrollToEntry('stage-' + n))
  }
  const link = useMemo(
    () =>
      hyperlink(
        {
          ...beasts?.links,
          ...directory?.aliases,
          ...ref?.names,
          ...guide?.links,
        },
        open,
      ),
    [beasts, directory, ref, open, guide],
  )
  if (!r)
    return (
      <p>
        {error?.message ||
          index.error?.message ||
          (ref && !meta
            ? 'Quest unavailable in this catalog.'
            : 'Opening quest…')}{' '}
        <a className="link" href="#quests">
          Quest journal
        </a>
      </p>
    )
  const series = entries
    .filter((x) => x.category === r.category)
    .sort((a, b) => a.order - b.order)
  const ordinal = series.findIndex((x) => x.id === r.id)
  const prev = series[ordinal - 1],
    next = series[ordinal + 1]
  const related = r.links.filter(
    (l: Row) => l.type !== 'people' && l.type !== 'locations',
  )
  const s = r.state,
    amulet = r.ed === 'MQ02'
  const linked = r.links.filter(
    (l: Row) => l.type === 'people' || l.type === 'locations',
  )
  const stages: Row[] = r.stages || []
  const checked = stages.filter((st) => s.stages[st.key]).length
  const sample = stages
    .flatMap((st) => st.logs)
    .find((log) => log.text?.trim())?.text
  const print = !!meta?.start
  const url = guide
    ? wikiUrl(guide.uesp.title)
    : 'https://en.uesp.net/wiki/' +
      (r.category === 'Shivering Isles' ? 'Shivering:' : 'Oblivion:') +
      encodeURIComponent(r.name.replaceAll(' ', '_'))
  return (
    <>
      <div className="breadcrumbs line wrap">
        <a href="#quests">Quests</a>
        <ChevronRight size={15} />
        <a href={'#quests/' + encodeURIComponent(r.category)}>{r.category}</a>
        <ChevronRight size={15} />
        <span>
          {ordinal + 1} of {series.length}
        </span>
      </div>
      <article className="paper">
        <div className="headline">
          <img alt="" src={api + 'art/icon/' + r.id} />
          <div>
            <div className="kicker">
              {r.category} · {r.ed}
            </div>
            <h1>
              <Names text={r.name} />
            </h1>
          </div>
          <div className="line">
            <select
              aria-label="Quest status"
              disabled={busy}
              value={s.status}
              onChange={(e) => change(r, { status: e.target.value })}
            >
              {[
                'not_started',
                'in_progress',
                'completed',
                'failed',
                'blocked',
                'unavailable',
                'repeatable_active',
              ].map((k) => (
                <option key={k} value={k}>
                  {pretty(k)}
                </option>
              ))}
            </select>
            <button
              title="Favorite quest"
              aria-label="Favorite quest"
              aria-pressed={s.favorite}
              disabled={busy}
              className="mark"
              onClick={() => change(r, { favorite: !s.favorite })}
            >
              <Star size={20} fill={s.favorite ? 'currentColor' : 'none'} />
            </button>
          </div>
        </div>
        <div className="anchors">
          <button onClick={() => jump('quick')}>Quick walkthrough</button>
          <button onClick={() => jump('walk')}>Detailed walkthrough</button>
          {!!guide?.notes.length && (
            <button onClick={() => jump('tips')}>Good to know</button>
          )}
          <button onClick={() => jump('notes')}>My notes</button>
          <button onClick={() => jump('journal')}>
            Journal entries ({checked}/{stages.length})
          </button>
        </div>
        {supplement.error && (
          <p role="status">
            Showing the shorter local guide. {supplement.error.message}
          </p>
        )}
        <div className="lead">
          <div>
            {guide ? (
              <Briefing guide={guide} link={link} />
            ) : (
              <>
                <div className="summaryText">
                  {amulet
                    ? link(
                        'Deliver the Amulet of Kings to Jauffre at Weynon Priory.',
                      )
                    : link(
                        sample && sample.length <= 380
                          ? sample
                          : meta?.steps[0] || r.name,
                      )}
                </div>
                <dl>
                  {amulet ? (
                    <>
                      <dt>Quest giver</dt>
                      <dd>
                        {link(
                          'Emperor Uriel Septim VII in the Imperial Prison Sewer',
                        )}
                      </dd>
                      <dt>Location</dt>
                      <dd>{link('Weynon Priory')}, near Chorrol</dd>
                      <dt>Rewards</dt>
                      <dd>Fame +1, supplies, a horse and a Block skill book</dd>
                    </>
                  ) : (
                    <>
                      {!!linked.length && (
                        <>
                          <dt>Quest targets</dt>
                          <dd>
                            {linked.map((l: Row, i: number) => (
                              <span key={l.id}>
                                {i > 0 ? ' · ' : ''}
                                {entryLink(l, open, l.name, i)}
                              </span>
                            ))}
                          </dd>
                        </>
                      )}
                      {meta?.level && (
                        <>
                          <dt>Minimum level</dt>
                          <dd>{meta.level}</dd>
                          <dt>Reward</dt>
                          <dd>{link(meta.reward || '')}</dd>
                        </>
                      )}
                      <dt>Quest ID</dt>
                      <dd>{r.ed}</dd>
                    </>
                  )}
                </dl>
              </>
            )}
            {ref.available && print && (
              <div style={{ marginTop: 16 }}>
                <BookButton
                  start={meta!.start}
                  end={meta!.end}
                  related={meta!.related}
                />
              </div>
            )}
          </div>
          <figure>
            <img
              src={api + 'art/quest/' + r.ed}
              alt={amulet ? 'Weynon Priory' : r.category}
            />
            <figcaption>
              {amulet ? 'Weynon Priory' : r.category} ·{' '}
              {ref.available ? 'Prima' : 'Classic'}
            </figcaption>
          </figure>
        </div>
        <div className="adjacent">
          {prev ? (
            <a href={'#quest/' + prev.ed}>
              <span>← Previous in guide</span>
              {prev.name}
            </a>
          ) : (
            <span />
          )}
          {next && (
            <a href={'#quest/' + next.ed}>
              <span>Next in guide →</span>
              {next.name}
            </a>
          )}
        </div>
        <section id="quick">
          <h2>Quick walkthrough</h2>
          {guide ? (
            <QuickRoute guide={guide} link={link} onStage={seeStage} />
          ) : meta?.steps?.length ? (
            <ol>
              {meta.steps.map((step: string, i: number) => (
                <li key={i}>{link(step)}</li>
              ))}
            </ol>
          ) : (
            <p>See the journal entries below.</p>
          )}
          <button
            className={'finish ' + (s.done ? 'complete' : '')}
            disabled={busy}
            onClick={() => change(r, { done: !s.done })}
          >
            <Check size={17} />
            {s.done ? 'Completed · Reopen' : 'Mark complete'}
          </button>
        </section>
        {!!guide?.notes.length && <Tips guide={guide} link={link} />}
        <section id="walk">
          <h2>Detailed walkthrough</h2>
          {guide ? (
            <Walkthrough guide={guide} link={link} />
          ) : (
            amulet && (
              <>
                <h3>Leaving the sewers</h3>
                <p>
                  {link(
                    'Collect anything you left in the tutorial area before the handoff. You can fast travel to Weynon Priory or follow the road toward Chorrol.',
                  )}
                </p>
                <h3>At the priory</h3>
                <p>
                  {link(
                    'Enter Weynon House and take the stairs on the right. Look for Jauffre at his desk. Give him the Amulet of Kings, then ask about assistance before leaving.',
                  )}
                </p>
                <ul>
                  {assistance.map((s, i) => (
                    <li key={i}>{link(s)}</li>
                  ))}
                </ul>
              </>
            )
          )}
          {print ? (
            <div className="sources">
              {ref.available ? (
                <BookButton
                  start={meta!.start}
                  end={meta!.end}
                  related={meta!.related}
                />
              ) : (
                <span>
                  Prima {meta!.related ? 'related chapter' : 'guide'} · pp.{' '}
                  {meta!.start}–{meta!.end} · PDF offline
                </span>
              )}
              <a target="_blank" rel="noreferrer" href={url}>
                Read on UESP <ArrowUpRight size={15} />
              </a>
            </div>
          ) : (
            <p>
              No matching section in this guide.{' '}
              <a href={url} target="_blank" rel="noreferrer">
                Look up on UESP ↗
              </a>
            </p>
          )}
          {print && !meta!.related && ref.available && (
            <details className="inPlace">
              <summary>Read the walkthrough here</summary>
              <Pages start={meta!.start} end={meta!.end} />
            </details>
          )}
        </section>
        {related.length > 0 && (
          <section>
            <h2>Related entries</h2>
            {related.map((v: Row, i: number) => (
              <div key={v.id}>
                {entryLink(v, open, v.name, i)} · {v.relation}
              </div>
            ))}
          </section>
        )}
        <section id="notes">
          <h2>My notes</h2>
          <Notes initial={s.notes} save={(notes) => change(r, { notes })} />
        </section>
        <section id="journal">
          <h2>Journal entries</h2>
          <div className="line split wrap">
            <span>
              Some stages are alternatives. Check only those you’ve reached.
            </span>
            <button
              className="line inlineLink"
              onClick={() => {
                setStage(null)
                reveal(!revealed && focusStage === null)
              }}
            >
              {revealed || focusStage !== null ? (
                <EyeOff size={16} />
              ) : (
                <Eye size={16} />
              )}
              {revealed || focusStage !== null
                ? 'Hide spoilers'
                : 'Reveal journal'}
            </button>
          </div>
          <table className="journalTable">
            <thead>
              <tr>
                <th>Stage</th>
                <th>Journal entry</th>
              </tr>
            </thead>
            <tbody>
              {stages.map((st) => (
                <tr
                  key={st.key}
                  id={'stage-' + st.number}
                  tabIndex={-1}
                  className={
                    (s.stages[st.key] ? 'reached' : '') +
                    (focusStage === st.number ? ' activeStage' : '')
                  }
                >
                  <td>
                    <label>
                      <input
                        type="checkbox"
                        aria-label={'Stage ' + st.number}
                        checked={!!s.stages[st.key]}
                        disabled={busy}
                        onChange={() =>
                          change(r, {
                            stage: st.key,
                            checked: !s.stages[st.key],
                          })
                        }
                      />
                      {st.number}
                    </label>
                    {r.sources.length > 1 && <small>{st.source}</small>}
                  </td>
                  <td>
                    {revealed ||
                    s.stages[st.key] ||
                    focusStage === st.number ? (
                      <>
                        {st.logs.some((l: Row) => l.end) && (
                          <b>Finishes quest</b>
                        )}
                        {st.logs.some((l: Row) => l.text)
                          ? st.logs.map(
                              (l: Row, i: number) =>
                                l.text && (
                                  <p key={i}>
                                    {l.conditional && <em>Conditional · </em>}
                                    {link(l.text)}
                                  </p>
                                ),
                            )
                          : 'No journal text'}
                      </>
                    ) : (
                      <button
                        className="inlineLink"
                        onClick={() => reveal(true)}
                      >
                        Reveal journal text
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {guide && <QuestEvidence guide={guide} />}
          <details>
            <summary>Source &amp; identifiers</summary>
            {r.plugin} · {r.ed} · {r.form} · byte {r.offset}
            <p>
              Links match names and journal targets in the classic catalog. Some
              rewards and relationships may be missing. Previous and next links
              follow the reading order.
            </p>
          </details>
        </section>
      </article>
    </>
  )
}
function Pages({ start, end }: { start: number; end: number }) {
  const [n, set] = useState(start)
  return (
    <div className="inlineScan">
      <div className="line split">
        <button disabled={n === start} onClick={() => set(n - 1)}>
          ← Previous
        </button>{' '}
        Page {n}{' '}
        <button disabled={n === end} onClick={() => set(n + 1)}>
          Next →
        </button>
      </div>
      <img
        loading="lazy"
        alt={'Prima guide p. ' + n}
        src={api + 'art/page/' + n}
      />
    </div>
  )
}
