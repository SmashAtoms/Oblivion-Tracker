export type PlayerMotion = {
  x: number
  y: number
  bearing: number | null
}

// Compass bearing in degrees clockwise from map north. Keep an anchor until
// enough movement has accumulated to avoid rotating on position noise.
export function playerMotion(
  previous: PlayerMotion | null,
  point: { x: number; y: number },
): PlayerMotion {
  if (!previous) return { ...point, bearing: null }
  const dx = point.x - previous.x
  const dy = point.y - previous.y
  const distance = Math.hypot(dx, dy)
  if (distance < 24) return previous
  // A jump this large is probably fast travel, loading, or a world change.
  if (distance > 16384) return { ...point, bearing: null }
  return {
    ...point,
    bearing: (Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360,
  }
}
