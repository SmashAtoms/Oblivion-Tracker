import L from 'leaflet'

// UESP Cyrodiil worldspace bounds from its public gamemap world record.
// The raster itself includes roads, ruins, trees, and building footprints.
export const UESP_CYRODIIL = {
  west: -262144,
  east: 262144,
  north: 245750,
  south: -278400,
  maxTileZoom: 7,
} as const

export function uespTileBounds(z: number, x: number, y: number): L.LatLngBounds {
  const { west, east, north, south } = UESP_CYRODIIL
  const n = 2 ** z
  const tileWidth = (east - west) / n
  const tileHeight = (north - south) / n
  return L.latLngBounds(
    [north - (y + 1) * tileHeight, west + x * tileWidth],
    [north - y * tileHeight, west + (x + 1) * tileWidth],
  )
}

export function uespTileUrl(z: number, x: number, y: number): string {
  return `https://maps.uesp.net/obmap/oblivion/leaflet/default/zoom${z}/oblivion-${x}-${y}.jpg`
}

// Only request imagery visible in the viewport. Leaflet's simple CRS uses
// game X as longitude and game Y as latitude, matching UESP worldspace.
export function uespDetailLayer(map: L.Map, failed: () => void): () => void {
  let active = true
  const group = L.layerGroup().addTo(map)
  const visible = new Map<string, L.ImageOverlay>()
  const draw = () => {
    const { west, east, north, south, maxTileZoom } = UESP_CYRODIIL
    const z = Math.max(0, Math.min(maxTileZoom, Math.round(map.getZoom() + 11)))
    const n = 2 ** z
    const width = (east - west) / n
    const height = (north - south) / n
    const bounds = map.getBounds()
    const x0 = Math.max(0, Math.floor((bounds.getWest() - west) / width))
    const x1 = Math.min(n - 1, Math.floor((bounds.getEast() - west) / width))
    const y0 = Math.max(0, Math.floor((north - bounds.getNorth()) / height))
    const y1 = Math.min(n - 1, Math.floor((north - bounds.getSouth()) / height))
    const needed = new Set<string>()
    for (let y = y0; y <= y1; y++)
      for (let x = x0; x <= x1; x++) {
        const key = `${z}/${x}/${y}`
        needed.add(key)
        if (visible.has(key)) continue
        const tile = L.imageOverlay(uespTileUrl(z, x, y), uespTileBounds(z, x, y), {
          interactive: false,
          pane: 'geographyPane',
          className: 'uespDetailTile',
          alt: 'Detailed Cyrodiil terrain from UESP',
        })
          .on('error', () => { if (active) failed() })
          .addTo(group)
        visible.set(key, tile)
      }
    for (const [key, tile] of visible) if (!needed.has(key)) {
      group.removeLayer(tile)
      visible.delete(key)
    }
  }
  draw()
  map.on('moveend zoomend', draw)
  return () => {
    active = false
    map.off('moveend zoomend', draw)
    group.remove()
    visible.clear()
  }
}
