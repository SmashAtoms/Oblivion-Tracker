import { useState } from 'react'
import { api, load, query, client, Row, useAtlas, choose } from './data'
import { Trash2, Feather } from 'lucide-react'
import { Notes } from './Journal'

const fields: Record<string, string> = {
  race: 'Race',
  job: 'Class',
  birthsign: 'Birthsign',
}
const normalize = (value: string) =>
  (value || '')
    .toLowerCase()
    .replace(/[^a-z]/g, '')
    .replace(/^khajit$/, 'khajiit')
function match(options: Row[], value: string) {
  return options?.find((o) => normalize(o.name) === normalize(value))
}
function Badge({ option }: { option?: Row }) {
  return option?.icon ? (
    <img alt="" src={api + 'art/field/' + option.icon} />
  ) : (
    <Feather size={21} />
  )
}
export function Identity({ c }: { c: Row }) {
  const { edit } = useAtlas()
  const options = query('reference/fieldbook').data?.options
  return (
    <div className="identity">
      <strong>Level {c.level}</strong>
      {Object.entries(fields).map(([field, label]) => {
        const option = match(options?.[field], c[field])
        return (
          <button
            key={field}
            onClick={() => edit(c)}
            title={option?.description || label}
            className={'insignia ' + (!c[field] ? 'empty' : '')}
          >
            <Badge option={option} />
            <span>
              <small>{label}</small>
              {option?.name || c[field] || 'Choose'}
            </span>
          </button>
        )
      })}
    </div>
  )
}
export function Choices({ form, set }: { form: Row; set: (r: Row) => void }) {
  const { data, error } = query('reference/fieldbook')
  const [custom, customize] = useState(false)
  if (!data && !error) return <p>Reading the character illustrations…</p>
  return (
    <div className="profileChoices">
      {Object.entries(fields).map(([field, label]) => {
        const options: Row[] = data?.options[field] || []
        const value = form[field] || ''
        const selected = match(options, value)
        const extra = value && !selected
        const customJob = field === 'job' && (custom || extra)
        return (
          <div key={field} className="profileChoice">
            <div className="insignia">
              <Badge option={selected} />
            </div>
            <div>
              <label className="field">
                {label}
                {error ? (
                  <input
                    maxLength={80}
                    value={value}
                    onChange={(e) => set({ ...form, [field]: e.target.value })}
                  />
                ) : (
                  <select
                    name={field}
                    value={customJob ? 'custom' : selected?.name || value}
                    onChange={(e) => {
                      const next = e.target.value
                      if (field === 'job') customize(next === 'custom')
                      set({ ...form, [field]: next === 'custom' ? '' : next })
                    }}
                  >
                    <option value="">Choose {label.toLowerCase()}</option>
                    {extra && field !== 'job' && <option>{value}</option>}
                    {options.map((o) => (
                      <option key={o.name}>{o.name}</option>
                    ))}
                    {field === 'job' && (
                      <option value="custom">Custom class…</option>
                    )}
                  </select>
                )}
              </label>
              {!!customJob && !error && (
                <input
                  aria-label="Custom class"
                  placeholder="Custom class"
                  value={value}
                  maxLength={80}
                  onChange={(e) => set({ ...form, job: e.target.value })}
                />
              )}
              {selected?.description && <small>{selected.description}</small>}
            </div>
          </div>
        )
      })}
      <small>
        Race emblems use magic effects from the game. Class and birthsign
        illustrations come from character creation.
      </small>
    </div>
  )
}
export function DeleteProfile({ c, close }: { c: Row; close: () => void }) {
  const { remote, characters, switchTo, notify } = useAtlas()
  const [prompt, ask] = useState(false),
    [text, type] = useState(''),
    [error, fail] = useState(''),
    [busy, lock] = useState(false)
  if (remote) return null
  if (!prompt)
    return (
      <button className="link deleteProfile" onClick={() => ask(true)}>
        <Trash2 size={16} />
        Delete profile
      </button>
    )
  async function remove() {
    lock(true)
    try {
      await load('characters/' + c.id, 'DELETE', { confirm_name: text })
      close()
      switchTo(characters.find((v: Row) => v.id !== c.id)?.id || '')
      choose('overview')
      await client.invalidateQueries({ queryKey: ['characters'] })
      client.removeQueries({
        predicate: (q) => String(q.queryKey[0]).includes(c.id),
      })
      notify('Profile removed · Verified backup saved')
    } catch (e: any) {
      fail(e.message)
      lock(false)
    }
  }
  return (
    <div className="dangerZone">
      <h3>Delete {c.name}?</h3>
      <p>
        This removes this character’s notes, progress and history. Atlas saves
        and verifies a backup first.
      </p>
      <label className="field">
        Type {c.name} to confirm
        <input
          autoComplete="off"
          value={text}
          onChange={(e) => type(e.target.value)}
        />
      </label>
      {error && <p role="alert">{error}</p>}
      <div className="line">
        <button className="soft" disabled={busy} onClick={() => ask(false)}>
          Cancel
        </button>
        <button
          disabled={text !== c.name || busy}
          className="soft deleteProfile"
          onClick={remove}
        >
          Confirm deletion
        </button>
      </div>
    </div>
  )
}
export function FieldNotes({ c }: { c: Row }) {
  const { notify } = useAtlas()
  return (
    <Notes
      label="Field notes"
      initial={c.notes}
      save={async (notes) => {
        try {
          await load('characters/' + c.id + '/notes', 'PATCH', {
            notes,
            previous: c.notes,
          })
          await client.invalidateQueries({
            queryKey: ['characters/' + c.id + '/summary'],
          })
          await client.invalidateQueries({ queryKey: ['characters'] })
          notify('Field notes saved')
          return true
        } catch (e: any) {
          notify(e.message)
          await client.invalidateQueries({
            queryKey: ['characters/' + c.id + '/summary'],
          })
          return false
        }
      }}
    />
  )
}
