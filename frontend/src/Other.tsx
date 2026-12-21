import { Identity, Choices, DeleteProfile, FieldNotes } from './Identity'
import { SecondPC } from './Sharing'
import { useEffect, useState } from 'react'
import {
  ArrowUpRight,
  Download,
  Plus,
  Upload,
  ShieldCheck,
  RefreshCw,
  Search,
} from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import {
  api,
  Row,
  useAtlas,
  load,
  param,
  query,
  client,
  choose,
  fmt,
} from './data'
import { Chips, List, Modal, Result } from './Journal'
import { SteamButton } from './SteamSync'

import { Scene, sceneTitles } from './Theme'
export { MapPage } from './MapPage'
export function ProfileEditor({
  initial,
  close,
}: {
  initial?: Row
  close: () => void
}) {
  const { saveProfile } = useAtlas()
  const [form, set] = useState<Row>(
    initial ? { ...initial } : { name: '', level: 1 },
  )
  return (
    <Modal small label="Character profile" close={close}>
      <h2>{initial ? 'Edit character' : 'New character'}</h2>
      <p>Classic edition · Local progress</p>
      <form
        onSubmit={async (e) => {
          e.preventDefault()
          if (await saveProfile(form)) close()
        }}
      >
        {Object.entries({
          name: 'Name',
          level: 'Level',
        }).map(([k, label]) => (
          <label className="field" key={k}>
            {label}
            <input
              name={k === 'name' ? 'profileName' : k}
              autoFocus={k === 'name'}
              type={k === 'level' ? 'number' : 'text'}
              required={k === 'name' || k === 'level'}
              min="1"
              max="9999"
              maxLength={80}
              value={form[k] ?? ''}
              onChange={(e) =>
                set({
                  ...form,
                  [k]: k === 'level' ? Number(e.target.value) : e.target.value,
                })
              }
            />
          </label>
        ))}
        <Choices form={form} set={set} />
        <button
          className="primary"
          disabled={!form.name?.trim() || !form.level}
        >
          {initial ? 'Save changes' : 'Create character'}
        </button>
      </form>
      {initial && <DeleteProfile c={initial} close={close} />}
    </Modal>
  )
}
export function Character({ tab }: { tab: string }) {
  const { summary, edit, characters, switchTo, cid } = useAtlas(),
    c = summary.character
  return (
    <>
      <div className="pagehead">
        <h1>Character</h1>
        <div className="line wrap">
          <SteamButton />
          <button className="soft" onClick={() => edit({})}>
            <Plus /> New character
          </button>
        </div>
      </div>
      <Chips
        active={tab === 'inventory' ? 'profile' : tab || 'profile'}
        set={(x) => choose('character/' + x)}
        options={['profile', 'notes', 'favorites']}
      />
      {!tab || tab === 'profile' || tab === 'inventory' ? (
        <>
          <div className="card padded profileSheet">
            <Scene name="inn" className="profilePainting" />
            <div className="line split">
              <h2>{c.name}</h2>
              <button className="soft" onClick={() => edit(c)}>
                Edit profile
              </button>
            </div>
            <Identity c={c} />
            <h3>Field notes</h3>
            <FieldNotes c={c} />
          </div>
          <h3>Local characters</h3>
          <div className="card list">
            {characters.map((x: Row) => (
              <button
                className="related"
                key={x.id}
                onClick={() => switchTo(x.id)}
              >
                {x.name}
                <small>
                  Level {x.level} · {x.id === cid ? 'Active' : 'Switch'}
                </small>
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          {tab === 'notes' && (
            <div className="card padded">
              <h2>Field notes</h2>
              <FieldNotes c={c} />
              <h3>Notes on journal entries</h3>
            </div>
          )}
          <List kind="search" preset={tab === 'notes' ? 'notes' : 'favorite'} />
        </>
      )}
    </>
  )
}
export function Importer() {
  const [scan, set] = useState<any>(null),
    [scanning, setScanning] = useState(false),
    [job, status] = useState<Row>({}),
    [scope, change] = useState('official')
  const { notify, manifest } = useAtlas()
  const [folder, setFolder] = useState('')
  const [selectedFolder, selectFolder] = useState('')
  useEffect(() => {
    if (job.status === 'running') {
      const id = setTimeout(
        () =>
          load('imports/current')
            .then((r) => {
              status(r)
              if (r.status === 'ready') client.invalidateQueries()
            })
            .catch((e) => notify(e.message)),
        1200,
      )
      return () => clearTimeout(id)
    }
  }, [job])
  useEffect(() => {
    load('imports/current').then(status).catch(e => notify(e.message))
    if (!manifest) scanFor('')
  }, [])
  function go(url: string, cb: any) {
    return load(url, 'POST')
      .then(cb)
      .catch((e) => notify(e.message))
  }
  function scanFor(directory: string) {
    setScanning(true)
    set(null)
    const route = directory
      ? 'imports/scan-folder?directory=' + encodeURIComponent(directory)
      : 'imports/scan'
    return go(route, (results: Row[]) => {
      selectFolder(directory)
      set(results)
    }).finally(() => setScanning(false))
  }
  return (
    <div className="card padded">
      {manifest ? (
        <h2>Import game files</h2>
      ) : (
        <>
          <div className="eyebrow">Classic edition · Step 1 of 2</div>
          <h1>Build your Oblivion catalog</h1>
        </>
      )}
      <p>
        Scan your classic Steam installation, choose the official content to
        include and select <strong>Build catalog</strong>. Atlas reads the game
        files and leaves your saves untouched.
      </p>
      <button
        className={manifest || scan?.length ? 'soft' : 'primary'}
        disabled={scanning || job.status === 'running'}
        onClick={() => scanFor('')}
      >
        <Search /> {scanning ? 'Scanning…' : 'Scan Steam'}
      </button>
      <details>
        <summary>Use a different Classic Oblivion folder</summary>
        <label>
          Classic Oblivion installation or Data folder
          <input value={folder} onChange={event => setFolder(event.target.value)} />
        </label>
        <button className="soft" disabled={!folder.trim() || scanning || job.status === 'running'}
          onClick={() => scanFor(folder.trim())}>
          Check folder
        </button>
      </details>
      {!manifest && !scan && job.status !== 'running' && (
        <p>
          Next, create your own character. Your progress and notes stay on this
          PC.
        </p>
      )}
      {scan &&
        (!scan.length ? (
          <p>
            Atlas couldn’t find classic Oblivion. Install it through Steam, then
            scan again.
          </p>
        ) : (
          scan.map((s: Row) => (
            <div key={s.edition}>
              <h3>
                {s.edition} · build {s.build}
              </h3>
              {s.edition !== 'classic' && (
                <p>
                  Atlas can detect Remastered, but V1 requires classic Oblivion.
                </p>
              )}
              <details>
                <summary>{s.files.length} plugin files</summary>
                {s.files.map((p: Row) => (
                  <p key={p.name}>
                    {p.name} · {p.classification}
                    <br />
                    <code>{p.sha256}</code>
                  </p>
                ))}
              </details>
              {s.edition === 'classic' && (
                <div className="line wrap">
                  <select
                    aria-label="Content profile"
                    value={scope}
                    onChange={(e) => change(e.target.value)}
                  >
                    <option value="official">Installed official plugins</option>
                    <option value="base">Oblivion.esm only</option>
                  </select>
                  <button
                    className="primary"
                    disabled={scanning || job.status === 'running'}
                    onClick={() => go('imports/run?profile=' + scope +
                      '&directory=' + encodeURIComponent(selectedFolder), status)}
                  >
                    Build catalog
                  </button>
                </div>
              )}
            </div>
          ))
        ))}
      {job.step && (
        <p>
          {job.status} · {job.step}
        </p>
      )}
      {job.status === 'running' && (
        <button className="soft" onClick={() => go('imports/cancel', status)}>
          Cancel import
        </button>
      )}
    </div>
  )
}
export function GuideSetup({ next }: { next?: () => void }) {
  const { notify } = useAtlas()
  const [state, setState] = useState<Row | null>(null)
  useEffect(() => {
    let active = true
    load('guides/status').then((value) => {
      if (active) setState(value)
    }).catch((error) => { if (active) notify(error.message) })
    return () => { active = false }
  }, [])
  useEffect(() => {
    if (state?.job?.status !== 'running') return
    const id = setInterval(() => load('guides/status').then(setState).catch((error) => notify(error.message)), 1500)
    return () => clearInterval(id)
  }, [state?.job?.status])
  return <div className="card padded">
    {next && <div className="eyebrow">Classic edition · Step 2 of 3</div>}
    <h1>Prepare your local guides</h1>
    {!state ? <p>Checking bundled guide checksums…</p> : state.status === 'ready' ? <>
      <p>People, daily routines, quests, creatures, cities and loot guides match your catalog.</p>
      {next && <button className="primary" onClick={next}>Continue to journal</button>}
    </> : <>
      <p>The bundled guides do not match this game catalog. Build matching guides here so walkthroughs and people details are accurate. This downloads a checked UESP archive and can take several minutes. Your journal and preferences stay intact.</p>
      <p>{Object.entries(state.sections || {}).map(([name, value]) => `${name}: ${value}`).join(' · ')}</p>
      {state.job?.step && <p>{state.job.status} · {state.job.step}</p>}
      <button className="primary" disabled={state.job?.status === 'running'} onClick={() =>
        load('guides/build', 'POST').then((value) => setState({ ...state, job: value })).catch((error) => notify(error.message))
      }>Build matching guides (internet required)</button>
      {next && <button className="soft" onClick={next}>Continue with basic catalog; guides unavailable</button>}
    </>}
  </div>
}
function Backups() {
  const { cid, notify } = useAtlas(),
    { data, refetch } = query('backups')
  const [preview, set] = useState<Row | null>(null)
  async function read(f?: File) {
    if (!f) return
    try {
      if (f.size > 32000000) throw Error('Choose a file under 32 MB.')
      const raw = JSON.parse(await f.text())
      set({ raw, ...(await load('backups/restore-preview', 'POST', raw)) })
    } catch (e: any) {
      notify(e.message)
    }
  }
  return (
    <div className="card padded">
      <h2>Backups &amp; transfer</h2>
      <p>
        Save all characters, progress, and notes. Restoring creates separate
        profiles and leaves your existing characters intact.
      </p>
      <div className="line wrap">
        <button
          className="primary"
          onClick={async () => {
            try {
              await load('backups', 'POST')
              refetch()
              notify('Backup saved on this computer.')
            } catch (e: any) {
              notify(e.message)
            }
          }}
        >
          <Download />
          Create backup
        </button>
        <label className="soft file">
          <Upload />
          Restore JSON
          <input
            type="file"
            accept=".json"
            onChange={(e) => read(e.target.files?.[0])}
          />
        </label>
        <a className="soft" href={api + 'characters/' + cid + '/export.csv'}>
          Export current CSV
        </a>
      </div>
      {preview && (
        <div>
          <h3>Restore preview</h3>
          <p>
            {preview.profiles.join(', ')} · {preview.rows} entries ·{' '}
            {preview.orphans} orphaned ·{' '}
            {preview.different_snapshot ? 'Different catalog' : 'Same catalog'}
          </p>
          <code>{preview.sha256}</code>
          <div className="line">
            <button
              className="primary"
              onClick={async () => {
                try {
                  await load(
                    'backups/restore?confirm=true',
                    'POST',
                    preview.raw,
                  )
                  set(null)
                  client.invalidateQueries()
                  notify('Restored as separate characters.')
                } catch (e: any) {
                  notify(e.message)
                }
              }}
            >
              Confirm import as new
            </button>
            <button className="soft" onClick={() => set(null)}>
              Cancel
            </button>
          </div>
        </div>
      )}
      <h3>Local backups</h3>
      {data?.length ? (
        data.map((s: string) => (
          <a className="related" key={s} href={api + 'backups/' + s}>
            <Download />
            {s}
          </a>
        ))
      ) : (
        <small>No manual backups yet.</small>
      )}
    </div>
  )
}
function Appearance() {
  const { remote } = useAtlas()
  const scenes = query('art/scenes').data || []
  const { wall, setWall, notify } = useAtlas(),
    { data, refetch } = query('wallpapers', !remote)
  async function upload(f?: File) {
    if (!f) return
    try {
      if (f.size > 16000000) throw Error('Choose an image under 16 MB.')
      setWall(await load('wallpapers', 'POST', f))
      refetch()
    } catch (e: any) {
      notify(e.message)
    }
  }
  return (
    <div className="card padded">
      <h2>Journal artwork</h2>
      <div className="gallery">
        {Object.entries(sceneTitles)
          .filter(([id]) => scenes.includes(id))
          .map(([id, label]) => (
            <button
              key={id}
              aria-pressed={(wall || 'vista') === id}
              onClick={() => setWall(id)}
            >
              <Scene name={id} />
              <span>{String(label)}</span>
            </button>
          ))}
      </div>
      {!remote && (
        <>
          <p>
            Use a local JPEG, PNG or WebP on your overview. Your original image
            stays untouched.
          </p>
          <div className="line wrap">
            <label className="soft file">
              <Upload />
              Choose image
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => upload(e.target.files?.[0])}
              />
            </label>
            <a
              target="_blank"
              rel="noreferrer"
              className="link"
              href="https://en.uesp.net/wiki/General:Wallpapers#Oblivion"
            >
              UESP wallpapers <ArrowUpRight />
            </a>
          </div>
        </>
      )}
      <h3>Background</h3>
      <Chips
        active={wall}
        set={setWall}
        options={[
          ['etching', 'Journal etching'],
          ['none', 'Off'],
          ...(data || []).map((s: string, i: number) => [
            s,
            'Image ' + (i + 1),
          ]),
        ]}
      />
      {wall &&
        wall !== 'etching' &&
        !remote &&
        !(wall in sceneTitles) &&
        wall !== 'none' && (
          <img
            className="thumbnail"
            src={api + 'wallpapers/' + wall}
            alt="Selected wallpaper"
          />
        )}
    </div>
  )
}
function Audit() {
  const { manifest: m, notify, summary } = useAtlas(),
    { data: c } = query('catalog/counts'),
    { data: issues } = query('catalog/issues')
  const [checked, check] = useState('')
  const sum = (o: Row) => Object.values<number>(o).reduce((a, b) => a + b, 0)
  return (
    <>
      <div className="card padded">
        <h2>Classic · provisional</h2>
        <p>
          Steam build {m.build} · {m.load_order.length} plugins ·{' '}
          {new Date(m.created).toLocaleString()}
        </p>
        {c && (
          <p>
            {fmt(sum(c.raw))} occurrences · {fmt(sum(c.winners))} winning
            records · {fmt(m.counts.item_records)} item records ·{' '}
            {fmt(m.counts.tracked_objectives)} catalog entries ·{' '}
            {fmt(summary.grand[1])} tracked objectives
          </p>
        )}
        <p>
          {issues?.unresolved_origins.length} invalid origins ·{' '}
          {issues?.unlinked_targets.length} unlinked targets ·{' '}
          {issues?.excluded_creature_targets?.length ?? 0} creature targets
          outside scope · {summary.orphans} orphaned progress entries
        </p>
        {issues?.warnings.map((x: string) => (
          <p key={x}>◇ {x}</p>
        ))}
        <div className="line wrap">
          <button
            className="soft"
            onClick={async () => {
              try {
                check('Checking…')
                await load('catalog/verify')
                check('Checksums match')
              } catch (e: any) {
                check('')
                notify(e.message)
              }
            }}
          >
            <ShieldCheck /> Verify files
          </button>
          <a className="soft" href={api + 'catalog/report'}>
            Download report
          </a>
          {checked}
        </div>
        <details>
          <summary>Snapshot &amp; SHA-256</summary>
          {Object.entries({ snapshot: m.snapshot_id, ...m.hashes }).map(
            ([k, v]) => (
              <p key={k}>
                {k}
                <code>{String(v)}</code>
              </p>
            ),
          )}
        </details>
        <details>
          <summary>Source order &amp; file hashes</summary>
          {m.source_files.map((p: Row) => (
            <p key={p.name}>
              {p.selected ? p.order : 'Excluded'} · {p.name} · {fmt(p.bytes)}{' '}
              bytes<code>{p.sha256}</code>
            </p>
          ))}
        </details>
        <details>
          <summary>How progress is counted</summary>
          <p>
            Only completed quests and discovered locations count toward
            progress. Repeatable quests count once. Stage checks, clearing a
            location and character links are independent. The catalog audit
            includes all reference records.
          </p>
          {c &&
            Object.entries<Row>(c.categories).map(([t, b]) => (
              <p key={t}>
                {t} ·{' '}
                {Object.entries(b)
                  .map(([k, n]) => k + ' ' + n)
                  .join(' · ')}
              </p>
            ))}
        </details>
      </div>
      <Importer />
      <GuideSetup />
    </>
  )
}
export function Settings({ tab }: { tab: string }) {
  const { remote, version } = useAtlas()
  if (remote)
    return (
      <>
        <div className="pagehead">
          <h1>Second PC</h1>
        </div>
        <p>
          You’re connected to your gaming PC. Choose a backdrop for this
          browser. Manage sharing, backups and imports on your gaming PC.
        </p>
        <Appearance />
      </>
    )
  return (
    <>
      <div className="pagehead">
        <h1>Settings</h1>
        <small>Oblivion Atlas {version}</small>
      </div>
      <Chips
        active={tab || 'data'}
        set={(x) => choose('settings/' + x)}
        options={[
          ['data', 'Data audit'],
          ['backups', 'Backups'],
          ['appearance', 'Appearance'],
          ['second-pc', 'Second PC'],
        ]}
      />
      {tab === 'second-pc' ? (
        <SecondPC />
      ) : tab === 'appearance' ? (
        <Appearance />
      ) : tab === 'backups' ? (
        <Backups />
      ) : (
        <Audit />
      )}
    </>
  )
}
