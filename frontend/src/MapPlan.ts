import { useState } from 'react'
export type Point = [number, number]
export type PickSide = 'from' | 'to'
export type Plan = {road:string; from:string; to:string; fromPin?:Point; toPin?:Point}
export const emptyPlan: Plan = {road:'', from:'', to:''}
export const PLAYER='__player__', PIN='__pin__'
export const routeKey = (cid:string,world:string) => 'atlas:route:v1:'+JSON.stringify([cid,world])
export const validPoint = (p:unknown):p is Point => Array.isArray(p) && p.length===2 &&
  p.every(n=>Number.isFinite(n) && Math.abs(n)<1e6)
export function readPlan(key:string, roads:string[]):Plan {
  try {
    const p=JSON.parse(localStorage.getItem(key) || 'null')
    if (!p || !['Custom',...roads].includes(p.road)) return emptyPlan
    for(const side of ['from','to']){
      if(typeof p[side]!=='string' || (p[side]===PIN && !validPoint(p[side+'Pin']))) return emptyPlan
    }
    return p
  } catch {return emptyPlan}
}
export function setStop(plan:Plan, side:PickSide, value:string, point?:Point):Plan {
  return {...plan,road:'Custom',[side]:value,[side+'Pin']:value===PIN ? point : undefined}
}
export function routeTo(plan:Plan, point:Point, live:boolean):Plan {
  const start=plan.road==='Custom' && plan.from ? plan : {...emptyPlan,from:live?PLAYER:''}
  return setStop(start,'to',PIN,point)
}
export function usePreference<T extends string|boolean>(key:string, fallback:T, allowed?:readonly string[]){
  const [value,set]=useState<T>(()=>{
    try {
      const v=JSON.parse(sessionStorage.getItem(key)||'null')
      if(typeof v===typeof fallback && (!allowed || allowed.includes(v))) return v
    } catch { /* Private browsing may disable storage. */ }
    return fallback
  })
  return [value,(v:T)=>{
    set(v)
    try { sessionStorage.setItem(key,JSON.stringify(v)) } catch { /* Use component state. */ }
  }] as const
}
// A figure on a stepped altar with a star above it, distinct from a portal.
export const shrineSymbol='data:image/svg+xml,'+encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="#382043">'+
  '<path d="M16 0l1.6 4.4L22 6l-4.4 1.6L16 12l-1.6-4.4L10 6l4.4-1.6Z" fill="#874599"/>'+
  '<path d="M3 8l8 6h10l8-6-3 8-5 2 2 5H9l2-5-5-2zM7 24h18v3H7zM3 28h26v3H3z"/>'+
  '<path d="M16 15l2 3-2 3-2-3z" fill="#ffdda0"/></svg>')

