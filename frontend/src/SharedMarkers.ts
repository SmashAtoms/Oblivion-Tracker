// Only merge known identities. Adjacent entrances can belong to different buildings.
export const sharedIds: Record<string,string> = {
  "AnvilStablesMapMarker": "place:anvil:horsewhispererstables",
  "BravilStablesMapMarker": "place:bravil:bayroanstables",
  "BrumaStablesMapMarker": "place:bruma:wildeyestables",
  "CheydinhalStablesMapMarker": "place:cheydinhal:blackwatersidestables",
  "ChorrolStablesMapMarker": "place:chorrol:northcountrystables",
  "ICPalaceMapMarker": "place:imperialcity:imperialpalace",
  "ICStablesMapMarker": "place:imperialcity:chestnuthandystables",
  "LeyawiinStablesMapMarker": "place:leyawiin:fiveridersstables",
  "SkingradCastleMapMarker": "place:skingrad:castleskingrad",
  "SkingradStablesMapMarker": "place:skingrad:gratefulpassstables",
  "classic:oblivion.esm:05402D": "place:anvil:anvillighthouse",
  "classic:oblivion.esm:0C431B": "place:cheydinhal:knightsofthethornheadquarters",
  "classic:oblivion.esm:0CA3F5": "place:bruma:brumacaverns"
}

const badge=(path:string)=>'data:image/svg+xml,'+encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="12" fill="#3d2114"/><path fill="#ffedbd" fill-rule="evenodd" d="'+path+'"/></svg>')
const stable=badge('M4 5h6v3H9c-2 6 0 10 3 10s5-4 3-10h-1V5h6v3h-1c3 10-2 13-7 13S2 18 5 8H4Z M6 10v2h1v-2Z M17 10v2h1v-2Z')
const castle=badge('M4 5h2v2h2V5h2v5h4V5h2v2h2V5h2v6h-1v8h-5v-4a2 2 0 0 0-4 0v4H5v-8H4Z')
const lighthouse=badge('M12 2l5 4H7Z M9 7h6v4H9Z M7 12h10v2h-2l1 6H8l1-6H7Z M3 7l5 2-5 2Z M21 7l-5 2 5 2Z')
export function markerIcon(id:string) {
  if (!sharedIds[id]) return
  if (id.endsWith('StablesMapMarker')) return stable
  if (id==='SkingradCastleMapMarker'||id==='ICPalaceMapMarker') return castle
  if (id==='classic:oblivion.esm:05402D') return lighthouse
  // Bruma Caverns and the Knights lodge already use Cave and Settlement.
}
