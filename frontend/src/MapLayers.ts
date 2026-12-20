import L from 'leaflet'

// One ordered pane stack per Leaflet instance. Overlay owners remove only their
// own layers; the panes live for the lifetime of the map.
export const MAP_PANES = [
  ['baseMapPane', 200, false],
  ['terrainPane', 250, false],
  ['geographyPane', 350, false],
  ['explorationPane', 380, false],
  ['roadsPane', 400, false],
  ['activeRoutesPane', 450, false],
  ['locationMarkersPane', 500, true],
  ['clustersPane', 525, true],
  ['labelsPane', 550, false],
  ['playerPane', 575, true],
  ['selectionPane', 600, true],
  ['popupsPane', 650, true],
] as const

export function installMapPanes(map: L.Map) {
  for (const [name, zIndex, interactive] of MAP_PANES) {
    const pane = map.getPane(name) ?? map.createPane(name)
    pane.style.zIndex = String(zIndex)
    pane.style.pointerEvents = interactive ? 'auto' : 'none'
  }
  const popup = map.getPane('popupPane')
  if (popup) popup.style.zIndex = '700'
}
