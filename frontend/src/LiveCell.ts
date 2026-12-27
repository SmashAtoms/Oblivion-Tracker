import { useQuery } from '@tanstack/react-query'
import type { Row } from './data'
export function usePosition(enabled=true){
  return useQuery({
    queryKey:['oate-position'],
    queryFn:async()=>{
      const response=await fetch('/api/v1/oate/position')
      if(!response.ok) throw Error('No player position')
      return response.json()
    },
    enabled,refetchInterval:500,retry:false
  })
}
export function currentPlayer(live?:Row){
  const p=live?.player, v=live?.validation
  if(live?.connection?.status!=='connected' || !v?.context_valid || !v.position_valid || v.stale ||
    !v.executable_verified || !p?.cell || !p.position ||
    ![p.position.x,p.position.y,p.position.z].every(Number.isFinite) ||
    (Number.isFinite(live.snapshot_age) ? live.snapshot_age>2 :
      !Number.isFinite(live.timestamp) || Math.abs(Date.now()/1000-live.timestamp)>3)) return null
  return p
}
export function matchingZone(player:Row|null,entry?:Row,detail?:Row){
  if(!player?.interior || !entry || !detail || entry.mapHash!==detail.mapHash) return null
  const id=player.cell
  const hash=entry.zoneHashes?.[id]
  if(!hash || detail.zoneHashes?.[id]!==hash) return null
  return detail.zones.find((z:Row)=>z.id===id) ?? null
}
