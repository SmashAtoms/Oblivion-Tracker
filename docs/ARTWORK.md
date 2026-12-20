# Local artwork

Artifact cards use the high-resolution Oblivion item artwork from UESP's
`Special:FilePath/OB-item-*.jpg` files and fall back to the local game icon if
an artwork file is unavailable. Creature cards use the recorded UESP/Prima
photo filename when present. Creature photos are served through the local
`/api/v1/art/creature/{filename}` proxy, so localhost and the paired HTTP page
use the same image path and CSP policy; the filename is restricted to the
catalog's OB/SI creature-photo pattern. Cards remain lazy-loaded and use
centered `contain` framing so subjects are not cropped.
