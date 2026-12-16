"""Factual index transcribed from the linked UESP revisions.
Hashes cover the browser's UTF-8 #mw-content-text innerText at review time.
"""

import re

SOURCES = {
    "Places": (
        3329591,
        "35a9a6183363be013da39b4dbec9bbd008f8f0e3cfd1513bdda310c6a6ee0249",
    ),
    "Roads": (
        3363274,
        "2f7dc2149ad06e5f71001c70993bc7533e6695f442b7b37ae74caab7ae807444",
    ),
    "Amelion_Tomb": (
        3411822,
        "f52fc62d69c4e28d1c6045a11463ddbea2afece782239a0774a1327ab904fdd9",
    ),
}


def key(s):
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    return {
        "amelionstomb": "ameliontomb",
        "imperialprisonsewertutorial": "imperialprisonsewer",
    }.get(s, s)


GROUPS = """-Q:Aleswell|Bleaker's Way|Border Watch|Brindle Home|Cropsford|Hackdirt|Harlun's Watch|Pell's Gate|Water's Edge|Weye|Applewatch|Drakelowe|Gweden Farm|Harm's Folly|Lord Drad's Estate|Lord Rugdumph's Estate|Odiil Farm|Shardrock|Shetcombe Farm|Weatherleah|Whitmond Farm|Cloud Ruler Temple|Knights of the Thorn Headquarters|Temple of the Ancestor Moths|Weynon Priory|White Stallion Lodge|Greyland|Roland Jenseric's Cabin|Aerin's Camp|Bawnwatch Camp|Bogwater|Crestbridge Camp|Fisherman's Rock|Troll Candle Camp|Cloud Top|Dive Rock|Dragonclaw Rock|Gnoll Mountain|Harcane Grove|Hero Hill|Mouth of the Panther|Old Bridge|Shadeleaf Copse|The Sentinel
-:Blankenmarch|Gottlesfont Priory|Priory of the Nine|Deepscorn Hollow|Frostcrag Spire|Isolated House|Atrene Camp|Walker Camp|Azura's Shrine|Boethia's Shrine|Clavicus Vile's Shrine|Hermaeus Mora's Shrine|Hircine's Shrine|Malacath's Shrine|Mephala's Shrine|Meridia's Shrine|Molag Bal's Shrine|Namira's Shrine|Nocturnal Shrine|Peryite's Shrine|Sheogorath's Shrine|Shrine of Sanguine|Vaermina's Shrine|Imperial Sewers - South-East Exit
M:Dunbarrow Cove|Anutwyll|Garlas Malatar|Nonungalo|The Beast's Maw|Breakneck Cave|Fyrelight Cave|Grayrock Cave|Greenmead Cave|Newt Cave|Quickwater Cave|Red Ruby Cave|Reedstand Cave|Serpent Hollow Cave|Shadow's Rest Cavern|Shattered Scales Cave|Sideways Cave|Unmarked Cave|Wind Cave|Fort Empire|Fort Grief|Fort Horunn|Fort Nomore
-n:Cadlew Chapel
-bQ:Black Dog Camp|Bodean Camp|Brotch Camp|Camp Ales|Dagny's Camp|Varus Camp
-b:Carbo's Camp|Collarbone Camp|Fat Ramp Camp|Garnet Camp|Gnoll's Meeting Camp|Gro-Bak Camp|Hidden Camp|Last Chance Camp|Marsh-Punk Camp|Mortal Camp|Nayon Camp|Ra'sava Camp|Seran Camp|Sercen Camp|Sweetwater Camp|Trossan Camp|Valley View Camp|Wind Range Camp
SQ:Anga|Boreal Stone Cave|Glademist Cave|Fort Coldcorn|Fort Sutch|Bleak Mine|Flooded Mine
SaQ:Arpenia|Vindasel|Bruma Caverns|Muck Valley Cavern|Serpent's Trail
LbQ:Atatar
Mu:Bawn|Kemen|Nagastani|Niryastare|Ondo|Piukanda|Rielle|Vanua|Smoke Hole Cave|Toadstool Hollow|Fort Facian
Mc:Belda|Ceyatatar|Sardavar Leed|Fieldhouse Cave|Sage Glen Hollow|Yellow Tick Cave|Fort Bulwark|Fort Entius|Fort Rayles|Fort Roebeck|Fort Sejanus
Muc:Beldaburo
SuQ:Culotte|Bleak Flats Cave|Fallen Rock Cave|Fort Dirich|Fort Farragut
Sn:Elenglynn|Garlas Agea|Bloodrun Cave|Pothole Caverns
SvQ:Fanacas|Ninendava|Bloodcrust Cavern|Memorial Cave|Redwater Slough|Fort Carmala|Fort Vlastarus|Gutted Mine
Su:Fanacasecul|Trumbe|Fort Chalman|Fort Virtue
Mn:Hame|Kindred Cave|Fort Cuptor|Fort Doublecross|Fort Istirus|Fort Linchal|Fort Variela
Mb:Hrotanda Vale|Talwinque|Black Rock Caverns|Capstone Cave|Charcoal Cave|Dzonot Cave|Felgageldt Cave|Horn Cave|Imperial Sewers - North Exit|Onyx Caverns|Outlaw Endre's Cave|Sinkhole Cave|Abandoned Mine|Belletor's Folly|Collapsed Mine|Cursed Mine|Deserted Mine|Rickety Mine|Shattered Mine
MuQ:Lindai|Nenalata|Vahtacen|Welke|Wendir|Wenyandawik|Amelion Tomb|Leafrot Cave|Fort Magia
Mv:Lipsand Tarn|Nornalhorst|Fort Hastrel|Fort Redman|Fort Redwater
MnQ:Mackamentain|Nenyond Twyll|Silorn|Dark Fissure|Echo Cave|Howling Cave|Fort Ontus
MuaQ:Malada
MugQ:Miscarcand
S:Morahame|Narfinsel|Crypt of the Night Mother|Mongrel's Tooth Cave|Nisin Cave|Smuggler's Cave
MQ:Moranda|Bramblepoint Cave|Nonwyll Cavern|Sandstone Cavern
LumQ:Nornal
LuQ:The Old Way|Sancre Tor
SoQ:Sedor|Redguard Valley Cave
Sb:Sercen|Broken Promises Cave|Crumbling Mine|Doomed Mine|Echo Mine
SbQ:Telepe|Hrota Cave
Mcd:Varondo
Lt:Veyond
LubQ:Vilverin
LnQ:Wendelbek|Lost Boy Cavern
Ma:Arrowshaft Cavern|Haynote Cave
Suv:Barren Cave
Sa:Bedrock Break|Frostfire Glade
MbQ:Bloodmayne Cave|Undertow Cavern|Squandered Mine
MdQ:Brittlerock Cave
SgQ:Cracked Wood Cave|Timberscar Hollow|Fort Irony|Desolate Mine
L:Crayfish Cave|Imperial Prison Sewer (Tutorial)|Kingscrest Cavern|Veyond Cave
SdQ:Darkfathom Cave
Mg:Fatback Cave|Goblin Jim's Cave|Shinbone Cave|Silver Tooth Cave|Fort Ash|Derelict Mine|Empty Mine|Haunted Mine|Pillaged Mine|Plundered Mine
Lun:Fingerbowl Cave
LQ:Lake Arrius Caverns|Temple of the Ancestor Moths
Sy:Mingo Cave
SunQ:Moss Rock Cavern
SiQ:Robber's Glen Cave
Sg:Rock Bottom Caverns|Wenderbek Cave|Fort Flecia|Fort Gold-Throat|Barren Mine
MbmQ:Rockmilk Cave
MtQ:Swampy Cave|Forsaken Mine
StQ:Tidewater Cave
Lu:Underpall Cave
SnQ:Wellspring Cave
LdQ:Arkved's Tower
MvQ:Crowhaven
Mum:Dasek Moor
McdQ:Fathis Aren's Tower
Mm:Fort Alessia|Fort Cedrian|Fort Homestead|Fort Wooden Hand|Infested Mine
ScQ:Fort Aurus|Fort Caractacus
Sc:Fort Black Boot
MmQ:Fort Blueblood|Fort Strand
Sv:Fort Naso
Sbm:Fort Nikel
MumQ:Fort Scinia
MndQ:Fort Teleman
Mmg:Fort Urasek
Sm:Fort Wariel
Lv:Sundercliff Watch
MgQ:Exhausted Mine"""
TAGS = dict(
    u="Undead",
    b="Bandits",
    m="Marauders",
    c="Conjurers",
    n="Necromancers",
    g="Goblins",
    v="Vampires",
    d="Daedra",
    a="Animals",
    t="Trolls",
    o="Ogres",
    i="Imps",
    y="Mythic Dawn",
    Q="Quest site",
)
PLACES = {}
for line in GROUPS.splitlines():
    flags, names = line.split(":")
    for name in names.split("|"):
        PLACES[key(name)] = dict(
            name=name, tags=[TAGS[c] for c in flags[1:]], size=flags[0]
        )

TOMB = "classic:oblivion.esm:0158BC"
# Two halves of a door have distinct placed references.
TIPS = {
    "0178CE": (
        "Out",
        "Entrance in the graveyard. Check the riverbank outside for Nirnroot.",
    ),
    "07B7A1": ("g", "West of the fork, beside the cave-in."),
    "016E4F": ("T", "Watch the ceiling in the western passage."),
    "07B7A0": ("b", "Check behind the locked coffin on the southwest branch."),
    "016E48": ("•", "Pull the rope near the central junction to move the rocks."),
    "016E46": ("E", "The rope opens this passage."),
    "07B7A4": ("s", "Look behind the broken crate at the southeastern end."),
    "016E41": ("D", "Descend to the Sarcophagus Chamber."),
    "016E3D": ("D", "Stairs back to the first zone."),
    "090CC6": ("A", "Undead guardian in the chamber."),
    "016C3B": ("Q", "Check the lit platform for both quest items."),
    "016C3C": ("Q", "On the lit platform beside the sword."),
    "090CC0": ("B", "Open the boss coffin before leaving."),
    "07B7A2": ("g", "Search the floor on the northeast side."),
    "016C62": ("C", "Return to the upper ledge for the helmet."),
    "016E5C": ("C", "Check the ledge before you drop down."),
    "07B7A3": ("h", "Hidden among the wisp stalks near the return door."),
}
