import { ReactNode, useState } from 'react'
import { api, query } from './data'
export const sceneTitles: Record<string, string> = {
  vista: 'Imperial City',
  chapel: 'At dusk',
  woodland: 'The Great Forest',
  ruins: 'Ayleid ruins',
  glade: 'Autumn glade',
  study: 'Scholar’s desk',
  town: 'Town square',
  inn: 'At the inn',
  hall: 'Hall of stone',
}
export function Skin({
  name,
  className = '',
  fallback = null,
}: {
  name: string
  className?: string
  fallback?: ReactNode
}) {
  const [failed, error] = useState(false)
  return failed ? (
    <>{fallback}</>
  ) : (
    <img
      className={'skin ' + className}
      alt=""
      src={api + 'art/skin/' + name}
      onError={() => error(true)}
    />
  )
}
export function Scene({
  name,
  className = '',
  fallback = null,
}: {
  name: string
  className?: string
  fallback?: ReactNode
}) {
  const { data } = query('art/scenes')
  if (!data?.includes(name)) return <>{fallback}</>
  return (
    <img
      className={'scene ' + className}
      src={api + 'art/scenes/' + name}
      alt=""
    />
  )
}
