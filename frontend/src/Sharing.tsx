import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Monitor, Wifi, ShieldCheck } from 'lucide-react'
import { load, client, Row } from './data'

export function SecondPC() {
  const [pending, setPending] = useState(false)
  const [problem, setProblem] = useState('')
  const { data: state, error } = useQuery<Row>({
    queryKey: ['sharing'],
    queryFn: () => load('sharing'),
    refetchInterval: (query) => (query.state.data?.active ? 3000 : false),
    refetchOnMount: 'always',
  })
  async function control(action: 'start' | 'renew' | 'stop') {
    setPending(true)
    setProblem('')
    try {
      const result = await load('sharing/' + action, 'POST')
      await client.cancelQueries({ queryKey: ['sharing'] })
      client.setQueryData(['sharing'], result)
    } catch (e: any) {
      setProblem(e.message)
    } finally {
      setPending(false)
    }
  }
  const message = problem || error?.message
  return (
    <section className="card padded secondPC">
      <h2>
        <Monitor />
        Play on this PC, track on another
      </h2>
      <p>
        Open the same journal in a second browser on your home network. Both PCs
        can update your characters, quests and notes. Keep Atlas running on this
        PC.
      </p>
      {state?.active ? (
        <>
          <div className="connectSteps">
            <div>
              <h3>Address for the second PC</h3>
              <strong>{state.url}</strong>
            </div>
            <div>
              {state.connected ? (
                <>
                  <h3>Connection</h3>
                  <strong>
                    <ShieldCheck /> Paired
                  </strong>
                </>
              ) : (
                <>
                  <h3>One-time code</h3>
                  <strong className="pairingCode">
                    {state.code || 'Expired'}
                  </strong>
                </>
              )}
            </div>
          </div>
          <p>
            {state.connected
              ? 'One browser is paired. A new code disconnects it. Sessions last up to 12 hours.'
              : state.code
                ? 'Type the address into the other PC’s browser, then enter the eight digits. The code expires in ' +
                  Math.ceil(state.remaining / 60) +
                  ' min.'
                : 'Get a new code to connect another browser.'}
          </p>
          <div className="line wrap">
            <button
              className="primary"
              disabled={pending}
              onClick={() => control('renew')}
            >
              {state.connected ? 'Disconnect and get new code' : 'New code'}
            </button>
            <button
              className="soft"
              disabled={pending}
              onClick={() => control('stop')}
            >
              Stop sharing
            </button>
          </div>
          <details>
            <summary>Can’t reach this PC?</summary>
            <p>
              Use the same home network, outside guest Wi-Fi. Check that Windows
              marks it as Private. If Windows Firewall blocks the page,
              right-click <b>Allow Atlas on private network.cmd</b> from the
              Atlas folder on this PC and choose Run as administrator. Keep the
              firewall on.
            </p>
          </details>
        </>
      ) : (
        <button
          className="primary"
          disabled={!state || pending}
          onClick={() => control('start')}
        >
          <Wifi /> {pending ? 'Checking network…' : 'Start sharing'}
        </button>
      )}
      {message && <p role="alert">{message}</p>}
      <p>
        <small>
          Use only on trusted home networks. HTTP traffic is unencrypted.
          Sharing ends when Atlas stops. Backups, file imports and wallpaper
          uploads stay on this PC.
        </small>
      </p>
    </section>
  )
}
