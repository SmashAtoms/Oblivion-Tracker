"""Short location profiles tied to a UESP revision and to narrow Prima passages.

The shared terms are an index for review. They do not certify whole paragraphs.
The summaries adapt facts from UESP contributors (CC BY-SA 2.5) and the
player's local guide. Neither source text nor personal notes ship here.
"""

import html
import re

from atlas.config import digest
from atlas.fieldbook import text_hash
from atlas.wiki import key

# Use the relevant article even where a map label points at a disambiguation
# page, a quest, a building with another name or a broader location.
ARTICLES = {
    "Weynon Priory": "Weynon Priory (settlement)",
    "Nocturnal Shrine": "Nocturnal's Shrine",
    "gro-Bak Camp": "Gro-Bak Camp",
    "Imperial City Waterfront": "Waterfront District",
    "Imperial Sewer - South East Exit": "Imperial Sewers - South-East Exit",
    "Imperial City Sewers - North Exit": "The North Tunnel",
    "Temple of the Ancestor Moths": "Temple of the Ancestor Moths (dungeon)",
    "Anvil Dock Gate": "Anvil",
    "Anvil Main Gate": "Anvil",
    "Anvil Lighthouse": "Ulfgar Fog-Eye's House",
    "Castle Anvil": "Anvil Castle",
    "Chapel of Kynareth": "Shrine of Kynareth",
    "Grove of Trials and Kynareth's Grotto": "Kynareth's Grotto",
    "Imperial City—Arcane University": "Arcane University",
    "Imperial City—Arena": "Arena (building)",
    "Imperial City—Market District": "Market District",
    "The Barricades": "Breaking the Siege of Kvatch",
    "Xaselm Secret Entrance": "Xaselm",
    "Knights of the Thorn Lodge": "Knights of the Thorn Headquarters",
}
# Numbered entries with no map note, or specific references in the walkthrough.
# Never infer a match from e.g. "isolated house" in the Drakelowe description.
PASSAGES = {
    "Imperial Sewer - South East Exit": {510: "Imperial City Sewers—Southeast Exit"},
    "Imperial Prison Sewer": {510: "Imperial Prison Sewers Exit"},
    "Imperial City Sewers - North Exit": {510: "Imperial City Sewers—North Exit"},
    "Imperial City Waterfront": {
        510: "Imperial City—Waterfront",
        188: "Imperial City Waterfront",
    },
    "Harcane Grove": {212: "Harcane Grove"},
    "Old Bridge": {196: "Old Bridge"},
    "A Strange Door": {338: "A Strange Door"},
    "Gottshaw Inn": {229: "Gottshaw Inn"},
    "Crypt of the Night Mother": {276: "Crypt of the Night Mother"},
    "Smuggler's Cave": {310: "Smuggler's Cave"},
    "The Old Way": {182: "the Old Way", 183: "the Old Way"},
    "The Sentinel": {240: "the Sentinel statue"},
    "Amelion Tomb": {141: "Amelion marks the tomb"},
}
# Authored leads for the places where the generic summary hides the story.
LEADS = {
    "Corpserot Passage": "Dementia uses this Grummite cave south of the Fringe as a prison. Its counterpart in Mania is Aichan.",
    "Aichan": "The authorities of Mania send prisoners to this ruin on the Laughing Coast. Dementia uses Corpserot Passage instead.",
    "Roland Jenseric's Cabin": "Roland hides in this remote cabin east of the Imperial City. Hearing his side of the story matters during Order of the Virtuous Blood.",
    "Gottshaw Inn": "Foroch offers travelers a room on the Gold Road west of Kvatch. He also teaches basic Mercantile skills.",
    "Old Bridge": "The Red Ring Road crosses the river south of the Imperial City here. The Dark Brotherhood uses the bridge for a dead drop.",
    "Dive Rock": "A camp high above Cheydinhal marks the trail of a hunter and his wife. Look for a journal about the Uderfrykte Matron.",
    "Smuggler's Cave": "This cave runs beneath Anvil Castle. The Thieves Den expansion opens a route from here into the pirate hideout at Dunbarrow Cove.",
    "Crypt of the Night Mother": "A concealed entrance under Bravil’s Lucky Old Lady statue leads to this crypt. It opens late in the Dark Brotherhood story.",
    "Bawnwatch Camp": "The ghost known as the Forlorn Watchman appears near this camp southeast of Bravil. Follow his evening walk along the shore.",
    "Hero Hill": "A hollow rock on the hill southeast of Cheydinhal hides a Dark Brotherhood dead drop. Look here for Affairs of a Wizard.",
    "White Stallion Lodge": "The count of Leyawiin rewards the new Knights of the White Stallion with access to this lodge north of the city.",
    "Gweden Farm": "The Sirens use this farmhouse southeast of Anvil as a hideout. A trail of robbed men in town leads to their door.",
    "Shadeleaf Copse": "Nirnroot grows around the pond northeast of Skingrad. Sinderion recommends the spot to help begin your collection.",
    "Odiil Farm": "Goblins threaten the Odiil family’s crops southeast of Chorrol. The brothers gather near Weynon Priory before returning to defend the farm.",
    "Knights of the Thorn Lodge": "Farwil Indarys and his companions meet in this lodge just west of Cheydinhal. Their expedition through an Oblivion Gate starts The Wayward Knight.",
    "Cloud Top": "A ruined fort high above Chorrol marks the site of a magical experiment. Look for a charred body near the ruins.",
    "Fellmoor": "The Khajiit working this farm off Pinnacle Road want help dealing with the landowner’s obsession with order.",
    "Hale": "Pyke, a Knight of the Thorn, lives in this village southeast of the Isle of Flame. He wants help recovering his stolen medallion from Fetid Grove.",
    "Highcross": "Mirili Ulven is cataloging the plants and creatures of the Isles. She takes specimens at this village in Mania.",
    "Gardens of Flesh and Bone": "Relmyna’s experiments left these gardens full of undead. She sends you back inside to gather ingredients for a new Gatekeeper.",
    "Fort Redwater": "Vampires occupy both levels of the fort on the Panther River. Watch for dart traps on the way down to the boss coffin.",
    "Ebrocca": "Clanfather Malifant’s undead family occupies this sprawling tomb north of New Sheoth. Search for curios for the Museum of Oddities.",
    "The Howling Halls": "The Apostles have made a sanctuary in the ruins near Deepwallow. The path to the Staff of Sheogorath leads to their leader, Ciirta.",
    "Azura's Shrine": "Bring glow dust to the shrine north of Cheydinhal at dawn or dusk. Azura seeks peace for five followers trapped in Gutted Mine.",
    "Boethia's Shrine": "An offering of a Daedra heart opens the way to Boethia’s tournament at this mountain shrine southeast of Cheydinhal.",
    "Clavicus Vile's Shrine": "Offer 500 gold at the shrine southwest of the Imperial City. Clavicus Vile wants Umbra, but his companion Barbas has other ideas.",
    "Hermaeus Mora's Shrine": "This remote shrine in the mountains west of Bruma is the final stop after the other Daedric Princes’ quests.",
    "Hircine's Shrine": "Bring a wolf or bear pelt to the hunters’ shrine south of the Imperial City. Hircine’s hunt leads to the unicorn of Harcane Grove.",
    "Molag Bal's Shrine": "A lion pelt is the offering at this shrine west of the Imperial City. Olyn Seran also offers master training in Conjuration here.",
    "Malacath's Shrine": "Malacath’s followers gather north of Anvil. Bring troll fat to hear about Lord Drad’s captive ogres.",
    "Mephala's Shrine": "Bring nightshade between midnight and dawn to this shrine northeast of the Imperial City. Mephala has plans for the families of Bleaker’s Way.",
    "Meridia's Shrine": "The Prince who despises the undead accepts bonemeal, ectoplasm or mort flesh at this shrine west of Skingrad.",
    "Namira's Shrine": "Worshippers east of Bruma turn away anyone too attractive. Namira’s followers in Anga need help preserving their darkness.",
    "Nocturnal Shrine": "Nocturnal’s followers gather north of Leyawiin. The search for the stolen Eye of Nocturnal begins here.",
    "Peryite's Shrine": "The worshippers east of Bravil stand frozen in place. Peryite needs someone to bring their wayward souls back from Oblivion.",
    "Sheogorath's Shrine": "Bring lettuce, yarn and a lesser soul gem to the Madgod’s shrine north of Leyawiin. His prank takes you to Border Watch.",
    "Vaermina's Shrine": "Offer a black soul gem southwest of Cheydinhal. The trail of Vaermina’s stolen orb leads into the nightmares of Arkved’s Tower.",
    "Shrine of Sanguine": "Sanguine’s followers gather north of Skingrad. Offer Cyrodilic brandy to begin a prank at a royal dinner party.",
    "Faregyl Inn": "A stolen shipment of jumbo potatoes troubles the cook at this roadside inn south of the Imperial City. Ask S’jirra about the theft.",
    "Bleaker's Way": "Nords and Dark Elves live side by side in this village south of Bruma. Mephala wants to break the peace between the families.",
    "Inn of Ill Omen": "Rufio rents a room in the basement of this roadside inn. Lucien Lachance sends prospective Dark Brotherhood members here.",
    "Brindle Home": "The retired knight Melus Petilius lives in this hamlet north of Skingrad. Molag Bal wants to test the widower’s vow of peace.",
    "Border Watch": "This Khajiit village north of Leyawiin lives in fear of a prophecy. Ask the shaman about the signs of the end times.",
    "Harm's Folly": "Goblins have raided Corrick Northwode’s farm in the Jerall foothills. He wants his wife’s stolen amulet back.",
    "Greyland": "A skooma operation runs out of the house west of Leyawiin. A guard near the city gate is looking for help shutting it down.",
    "Applewatch": "Perennia Draconis lives on this farm west of Bruma. She keeps a list of her children that interests the Dark Brotherhood.",
    "Shardrock": "Bears threaten Thorley Aethelred’s flock on the farm between Kvatch and Skingrad. He offers a reward for help protecting it.",
    "Harlun's Watch": "Villagers south of Cheydinhal have vanished after investigating strange lights near Swampy Cave. The Fighters Guild has taken the case.",
    "Lord Rugdumph's Estate": "An Orc nobleman lives on this estate north of Cheydinhal. He turns to the Fighters Guild when his daughter disappears.",
    "The Drunken Dragon Inn": "Andreas Draconis runs this inn northeast of Leyawiin. His family ties draw the attention of the Dark Brotherhood.",
    "Imperial Bridge Inn": "A scholar at this inn east of Bravil has lost a valuable book in Bramblepoint Cave. Ask about No Stone Unturned.",
    "Shetcombe Farm": "The missing farmer left clues about a being called the Sunken One. Search his farmhouse northeast of Kvatch for the start of his account.",
    "Pell's Gate": "A villager here remembers Umbra before she took that name. Ask about her past before visiting the nearby ruins of Vindasel.",
    "Brina Cross Inn": "Travelers vanish on the Gold Road near Anvil. The Mages Guild uses the inn as a meeting point for its investigation.",
    "Whitmond Farm": "Maeva the Buxom lives alone on the farm north of Anvil. She wants the family heirloom her husband took to Fort Strand.",
    "Drakelowe": "A woman named Melisande lives on this remote farm south of Cheydinhal. She may know how to cure vampirism.",
    "Lord Drad's Estate": "Lord Drad and his wife live north of Anvil. Ask about the laborers in nearby Bleak Mine during Malacath’s quest.",
    "Roxey Inn": "The innkeeper fears a necromancer working out of Moss Rock Cavern. Speak with her northeast of the Imperial City to start The Gravefinder’s Repose.",
    "Weye": "A fisherman in this village across the bridge from the Imperial City needs help collecting slaughterfish scales from Lake Rumare.",
    "Wawnet Inn": "Nerussa runs this inn in Weye. She collects rare Shadowbanish Wine found in the cellars and vaults of ruined forts.",
    "Tidewater Cave": "The thieves who stole the Eye of Nocturnal hid it in this coastal cave. Be prepared to search underwater.",
    "Dark Fissure": "Necromancers gather at the altar outside this cave. The Mages Guild sends you to investigate how they make black soul gems.",
    "Rockmilk Cave": "Black Bow Bandits and marauders fight for control of the tunnels. The count in Leyawiin pays for recovered black bows during his campaign against the gang.",
    "Fort Redman": "Vampires occupy the ruins above the Niben. The fort also serves as a dead drop for the Dark Brotherhood.",
    "Bruma Caverns": "A concealed route through the caverns lets Mythic Dawn spies enter Bruma without passing through the city gates.",
    "Gutted Mine": "Five of Azura’s followers sealed themselves inside after contracting vampirism. The Prince wants to end their suffering.",
    "Frostfire Glade": "A magical frost has trapped Garridan and his foe in the ice. His frozen tears are the reason to search the glade.",
    "Mouth of the Panther": "The wreck of the Emma May lies in this inlet southeast of Bravil. The crew’s ghosts hold the key to the Forlorn Watchman’s fate.",
    "Amelion Tomb": "Biene Amelion hopes her grandfather’s sword and cuirass can settle a family debt. Undead guard the crypt, with a cave-in on the way to the Sarcophagus Chamber.",
    "Vilverin": "Bandits camp in the ruins across from the prison sewer exit. Their notes hint at the undead and the necromancer below, where an Ayleid statue awaits collectors.",
    "Sancre Tor": "The Blades once guarded Tiber Septim’s tomb here. Their ghosts still linger in the ruined fortress, bound to a curse that blocks the way to his armor.",
    "Cloud Ruler Temple": "This mountain stronghold above Bruma shelters the Blades. It becomes Martin’s refuge and the headquarters for the search for the Amulet of Kings.",
    "Weynon Priory": "The quiet monastery outside Chorrol hides the Grandmaster of the Blades. Bring the Amulet of Kings to Jauffre in Weynon House.",
    "Miscarcand": "The last king still watches over his ruined Ayleid city. Martin needs its Great Welkynd Stone to open the way to Paradise.",
    "Lake Arrius Caverns": "The Mythic Dawn holds its ceremonies beneath the hills north of Cheydinhal. The search for the stolen Amulet of Kings leads here during Dagon Shrine.",
    "Kvatch": "Daedra have overrun the city. Survivors shelter in the Chapel of Akatosh, a rallying point for the effort to retake the castle.",
    "The Barricades": "Savlian Matius and the surviving guards hold the road below Kvatch. Speak to him about closing the gate and breaking the siege.",
    "Battlehorn Castle": "Marauders besiege this stronghold west of Chorrol. Help the defenders and you can inherit the castle and restore its facilities.",
    "Frostcrag Spire": "A wizard’s legacy in the mountains east of Bruma, this tower can become a home with its own enchanting and spellmaking altars.",
    "Dunbarrow Cove": "A pirate ship lies hidden beneath Anvil Castle. Clear out the undead crew to turn the old hideout into a base for thieves.",
    "Deepscorn Hollow": "A submerged entrance southeast of Leyawiin conceals a lair for outlaws. Its Font of Renewal offers a way to cure vampirism.",
    "Sundercliff Watch": "A Drothmeri expedition occupies the fort and the tunnels far below. Its excavation leads to an Ayleid city and Mehrunes’ Razor.",
    "Priory of the Nine": "The former home of the Knights of the Nine holds the Crusader’s cuirass. The order can gather here again as you recover the relics.",
    "Temple of the Ancestor Moths": "Blind Moth Priests retire to the catacombs beneath this mountain settlement. The Gray Fox has a particular interest in the stone they guard.",
    "Vanua": "A submerged entrance leads into an Ayleid tomb. The remains of Sir Amiel and the Helm of the Crusader lie within.",
    "Fort Bulwark": "The Knights of the Nine devised a series of trials to protect the Shield of the Crusader. Conjurers have begun searching the fort for it.",
    "Garlas Malatar": "Umaril’s Aurorans occupy this coastal ruin. The Knights of the Nine gather here for their final assault.",
    "Imperial City—Arcane University": "The Mages Guild runs its university here. Earn recommendations from the local guild halls for access to spellmaking and enchanting.",
    "Imperial City—Arena": "Spectators wager on gladiator bouts in this open-air stadium. Visit the Bloodworks to join the Blue Team.",
    "Imperial City—Market District": "Merchants line the capital’s shopping streets. Their shops sell everything from books and potions to magical equipment.",
    "Imperial City Waterfront": "The port serves merchants and the Thieves Guild alike. The Marie Elena lies at anchor among the docks.",
    "Imperial Prison Sewer": "The Emperor’s escape route leads through these tunnels to Lake Rumare. A later Dark Brotherhood assignment brings you back in the opposite direction.",
    "Imperial City Sewers - North Exit": "Bandits occupy the North Tunnel, an entrance to the capital’s sewers on the north side of the City Isle.",
    "Imperial Sewer - South East Exit": "An outfall on the southeastern shore of the City Isle offers a way into the Imperial City’s sewer network.",
    "The Old Way": "The Gray Fox’s plan for the Ultimate Heist relies on this forgotten escape route beneath the Imperial City. Its Ayleid defenses still work.",
    "Anvil Dock Gate": "This waterfront approach takes you straight to the harbor, outside the walls that enclose Anvil’s shops and homes.",
    "Anvil Main Gate": "The Gold Road ends at Anvil’s walled district. Enter here to reach the guild halls and Chapel of Dibella.",
    "Anvil Lighthouse": "Ulfgar Fog-Eye tends the harbor light from the adjoining house. A Dark Brotherhood investigation turns on what lies in the cellar.",
    "Castle Anvil": "Countess Millona Umbranox rules Anvil from this island castle across the harbor from the walled city.",
    "Chapel of Kynareth": "Avita Vesnia tends this open-air shrine in the Great Forest. She explains the test that guards the Boots of the Crusader.",
    "Grove of Trials and Kynareth's Grotto": "Kynareth tests a pilgrim’s restraint in the grove. Survive the bear’s attack without striking back to reach the Boots of the Crusader.",
    "Fisherman's Rock": "Mazoga seeks the bandit Mogens Wind-Shifter at this camp north of Leyawiin to settle a debt to an old friend.",
    "Crestbridge Camp": "The would-be settlers of Cropsford wait here for a war between two goblin tribes to end.",
    "Cropsford": "Two goblin tribes have driven off the settlers. Resolve their feud and the families at Crestbridge Camp can build a village here.",
    "Anga": "Namira’s followers live in darkness in these Ayleid ruins. Priests of Arkay have come to bring them light against their wishes.",
    "Veyond Cave": "Argonian tribesmen, shamans and chieftains occupy this cave north of Bravil. Some passages run underwater.",
    "Vindasel": "The warrior known as Umbra has taken refuge in this Ayleid ruin southwest of the Imperial City. Clavicus Vile wants her sword.",
    "Bleak Mine": "Lord Drad’s silver mine depends on captive ogres. Malacath wants them freed from the guards who keep watch here.",
    "Flooded Mine": "Shaleez hides in the flooded workings north of Bravil. The Dark Brotherhood contract Final Justice leads here.",
    "Fort Grief": "The island fort conceals a hunting ground beneath its walls. A missing husband’s trail leads here during Caught in the Hunt.",
    "Sideways Cave": "A natural cave hides the remains of an Ayleid settlement. Follow the scattered notes to piece together what happened to its inhabitants.",
    "Forsaken Mine": "A Fighters Guild expedition went silent here. The bodies on the upper level point to the trolls that still occupy the lower tunnels.",
    "Water's Edge": "Biene Amelion lives in this riverside village north of Leyawiin. The Fighters Guild sends you here over a family debt.",
    "Hackdirt": "A missing merchant’s daughter draws you to this isolated village south of Chorrol. Its residents share a secret below the houses.",
    "Aleswell": "An experiment at nearby Fort Caractacus has left the villagers invisible. The innkeeper needs help undoing the spell.",
    "Weatherleah": "Ogres have taken over the Jemane family estate. The long-separated brothers hope to reclaim their childhood home.",
    "Harcane Grove": "Minotaurs protect a unicorn in the grove north of Bravil. Its horn is the prize Hircine wants.",
    "Wellspring Cave": "A passage through the cave leads to the Mages Guild’s island grove, where apprentices collect wood for their first staff.",
    "Echo Cave": "Mannimarco’s necromancers occupy the caverns west of Bruma. The Mages Guild’s struggle with the King of Worms ends here.",
    "Dragonclaw Rock": "An Akaviri messenger’s directions point to this unusual formation as the first landmark on the route to Pale Pass.",
    "The Sentinel": "This ancient statue marks a turn on the lost route to Pale Pass. Head north from it to reach the Serpent’s Trail.",
    "Isolated House": "This unmarked house between Bravil and Skingrad is easy to miss. Look in the West Weald, just above the final letter of “West” on the world map.",
    "A Strange Door": "A mysterious island has appeared in Niben Bay east of Bravil. The door on it leads to Sheogorath’s realm.",
    "Passwall": "Travelers stranded outside the Gates of Madness gather in this Fringe settlement, looking for a way past the Gatekeeper.",
    "Door to Cyrodiil": "This portal in the Fringe is the way back to the island in Niben Bay where the strange door first appeared.",
    "Vitharn": "The town’s ghosts relive the siege that destroyed their home. Changing the fate of its defenders offers a chance to break the cycle.",
    "Split": "A mage’s experiment divided each villager into a Manic and a Demented double. Both groups now claim this border village.",
    "New Sheoth Graveyard": "The graveyard outside New Sheoth changes as its residents die. Look for personal epitaphs on the new headstones.",
    "Hill of Suicides": "Restless spirits walk the hill above the lake. Returning their skulls from dungeons across the Isles can release them.",
    "Xedilian": "Sheogorath built this elaborate dungeon to test unwelcome adventurers. Grummites have disrupted the machinery that powers its trials.",
    "Cylarne": "Golden Saints and Dark Seducers compete for control of the ruins. The Cold Flame of Agnon depends on the outcome of their battle.",
    "Xaselm": "Relmyna Verenim experiments on flesh in these halls east of the Gates of Madness. You need her help to rebuild the Gatekeeper.",
    "Xaselm Secret Entrance": "A second entrance connects to Relmyna Verenim’s laboratory in Xaselm. It offers another route through the ruins.",
    "Dunroot Burrow": "Elytra thrive among the roots near Highcross. Their Felldew is the price of entry when Thadon sends you after his Chalice of Reversal.",
    "Milchar": "A sacred grove lies deep within this sprawling ruin near Hale. Its Tree of Shades provides a branch for the Staff of Sheogorath.",
    "Knifepoint Hollow": "Behind a sealed door in this cave waits Dyus, keeper of the knowledge needed to restore the Staff of Sheogorath.",
    "Brellach": "The Golden Saints defend their Wellspring here. Their stronghold opens during their version of The Helpless Army.",
    "Pinnacle Rock": "The Dark Seducers guard their Wellspring at this coastal stronghold. Access depends on taking their side of The Helpless Army.",
}

# Terms must occur in both the actual UESP article and the location's own
# numbered map note or a selected passage. Match whole words, allow plurals.
TERMS = (
    "Brusef Amelion",
    "Sarcophagus Chamber",
    "cave-in",
    "Ayleid statue",
    "Varla Stone",
    "Welkynd Stone",
    "Nirnroot",
    "Shadowbanish Wine",
    "Madness Ore",
    "amber",
    "silver vein",
    "poison gas",
    "dart trap",
    "pressure plate",
    "secret door",
    "hidden door",
    "spike pit",
    "falling rocks",
    "tripwire",
    "swinging mace",
    "boss chest",
    "boss coffin",
    "boss urn",
    "lich",
    "vampire",
    "necromancer",
    "conjurer",
    "bandit",
    "marauder",
    "undead",
    "ghost",
    "wraith",
    "troll",
    "ogre",
    "goblin",
    "minotaur",
    "unicorn",
    "rat",
    "imp",
    "Grummite",
    "Heretic",
    "Zealot",
    "Golden Saint",
    "Dark Seducer",
    "Daedra",
    "Elytra",
    "Felldew",
    "Baliwog",
    "Hunger",
    "Mythic Dawn",
    "Blades",
    "Mages Guild",
    "Fighters Guild",
    "Dark Brotherhood",
    "Thieves Guild",
    "Knights of the Nine",
    "Pilgrimage",
    "Ayleid ruin",
    "white horse",
    "black horse",
    "paint horse",
    "bay horse",
    "chestnut horse",
    "Bravil",
    "Bruma",
    "Leyawiin",
    "Kvatch",
    "Anvil",
    "Chorrol",
    "Imperial City",
    "Skingrad",
    "Cheydinhal",
    "Jauffre",
    "Ulfgar Fog-Eye",
    "Savlian Matius",
    "Foroch",
    "Avita Vesnia",
    "Ayleid",
    "Argonian",
    "Khajiit",
    "shaman",
    "prison",
    "chapel",
    "graveyard",
    "Daedric shrine",
    "innkeeper",
    "altar",
    "relic",
    "necropolis",
    "underground",
)
REWARDS = {
    "Ayleid statue": "An Ayleid statue here is one of the ten sought by Umbacano.",
    "Welkynd Stone": "Look for Welkynd Stones to replenish Magicka.",
    "Varla Stone": "Watch for a Varla Stone to recharge enchanted weapons.",
    "Shadowbanish Wine": "Watch for Shadowbanish Wine for the innkeeper at the Wawnet Inn.",
    "Nirnroot": "Look for Nirnroot if you’re collecting samples for Sinderion.",
    "Madness Ore": "Look for Madness Ore for the smith in Crucible.",
    "boss chest": "Look for a boss chest as you explore.",
    "boss coffin": "Check the boss coffin for leveled loot.",
    "boss urn": "Check the boss urn for leveled loot.",
    "dart trap": "Watch for dart traps as you explore.",
    "poison gas": "Be ready to cross pockets of poison gas.",
    "spike pit": "Watch your footing near the spike pits.",
    "tripwire": "Watch for a tripwire near the floor.",
    "pressure plate": "Check the floor for pressure plates.",
}


def _article(name, wiki, world):
    name = ARTICLES.get(name, name)
    if name.startswith("Wayshrine of "):
        name = "Wayshrines"
    if world in ("Shivering Isles", "The Fringe") or name == "A Strange Door":
        prefix = "Shivering:"
    else:
        prefix = "Oblivion:"
    title = prefix + name
    if title + " (place)" in wiki:
        title += " (place)"
    if title not in wiki:
        # Differences in punctuation or spelling require explicit review.
        return "", 0, ""
    rev, body = wiki[title]
    return title, rev, body


def _isles(texts):
    rows = {}
    for n in range(434, 438):
        page = texts.get(n, "").split("\nShivering Isles\nWorld Map")[0]
        parts = re.split(r"(?m)^[ \t]*\d{1,2}\.\s+", page)
        for part in parts[1:]:
            title, colon, note = " ".join(part.split()).partition(":")
            if colon and len(title) < 62:
                rows[key(title)] = (n, note)
    return rows


def _passages(row, texts, isles):
    name = row["name"]
    found = {}
    note = row.get("prima")
    if note:
        first = note["page"]
        last = note.get("end", first)
        if first in texts and last in texts:
            found[first] = note["text"]
            if first != last:
                found[last] = ""
    alias = {
        "Aichan": "Aichan Prison",
        "The Howling Halls": "Howling Halls",
        "Gardens of Flesh and Bone": "The Gardens of Flesh and Bone",
    }
    if row.get("world") in ("The Fringe", "Shivering Isles"):
        item = isles.get(key(alias.get(name, name)))
        if item:
            n, text = item
            found[n] = text
    for n, anchor in PASSAGES.get(name, {}).items():
        page = " ".join(texts.get(n, "").split())
        if anchor.casefold() in page.casefold():
            # A map label alone is not a passage about the entries on either side.
            found[n] = (
                ""
                if n == 510
                else next(
                    s
                    for s in re.split(r"(?<=[.?!]) ", page)
                    if anchor.casefold() in s.casefold()
                )
            )
    return found


def _plain(raw):
    clean = html.unescape(raw).replace("_", " ").replace("’", "'")
    clean = re.sub(
        r"\[\[([^]|]+)(?:\|([^]]+))?\]\]", lambda m: m[2] or m[1].split(":")[-1], clean
    )
    return clean.replace("''", "").replace("}}", "").strip()


def _words(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", s.casefold()).strip() + " "


def _shared(name, body, notes):
    if not body or not notes:
        return [], []
    uesp = _words(body)
    guide = _words(" ".join(notes.values()))
    quests = [
        s.removeprefix("quest=").removesuffix(" (quest)")
        for s in re.findall(r"\{\{Quest Link\|([^|}\n]+)", body, re.I)
    ]
    result = []
    for term in [*quests, *TERMS]:
        token = _words(term).strip()
        if term not in quests and _words(term) in _words(name):
            continue
        if term == "Blades" and not (
            "the Blades" in " ".join(notes.values()) and "Blades|" in body
        ):
            continue
        if all(
            any(f" {token}{s} " in source for s in ("", "s", "es"))
            for source in (uesp, guide)
        ):
            if term not in result:
                result.append(term)
    return result, [s for s in quests if s in result]


def _blurb(row, body, notes, matched, quests):
    name = row["name"]
    if name in LEADS and body:
        return LEADS[name]
    if name.startswith("Wayshrine of ") and body:
        blessing = re.search(r"Blessing:\s*([^.\n]+)", " ".join(notes.values()))
        if blessing and _words(blessing[1]) in _words(body):
            matched.insert(0, blessing[1])
            return f"Pray here for {blessing[1]}. This is one stop on the pilgrimage to the Nine Divines."
        return f"Pray at this outdoor shrine to {name.removeprefix('Wayshrine of ')} during the pilgrimage to the Nine Divines."
    m = re.search(
        r"(?mi)^\|\s*description\s*=\s*([^\n]+)", body.split("{{Place Summary")[-1]
    )
    if m:
        lead = re.sub(
            r"\s*\((?:quest|download)[^)]*\)", "", _plain(m[1]), flags=re.I
        ).rstrip(". ")
        lead = re.sub(r"^(?:A |An )", lambda m: m[0].lower(), lead)
        if not re.search(r"[\[\]{}|<>]", lead) and len(lead) < 185:
            lead = lead.replace("daedra", "Daedra").replace("dremora", "Dremora")
            where, _, who = lead.partition(" containing ")
            if who:
                first = who[:1].upper() + who[1:]
                where = re.sub("^an? ", "this ", where).rstrip(",")
                base = f"{first} occupy {where}."
                if who.startswith(("a ", "an ")):
                    base = f"{first} occupies {where}."
                if who.startswith("undead"):
                    base = "The " + base[0].lower() + base[1:]
            elif lead.startswith("a stable "):
                base = f"These stables lie {lead[9:]}."
            else:
                base = f"{name} is {lead}."
            if quests and quests[0] == "The Collector" and "Ayleid statue" in matched:
                return f"{base} {REWARDS['Ayleid statue']}"
            if (
                quests
                and quests[0] == "A Venerable Vintage"
                and name.startswith("Fort ")
            ):
                return f"{base} {REWARDS['Shadowbanish Wine']}"
            if quests and quests[0] == "Repairing the Orrery":
                return f"{base} During Repairing the Orrery, search the camp for a stolen Dwarven artifact."
            if quests:
                return f"{base} This site features in “{quests[0]}”."
            horse = next((s for s in matched if s.endswith(" horse")), None)
            if horse:
                return f"{base} You can buy a {horse} here."
            for term in matched:
                if term in REWARDS and _words(term) not in _words(lead):
                    return f"{base} {REWARDS[term]}"
            return base
    zones = row.get("zones", [])
    if zones:
        return (
            f"Explore {name} using the room maps below. Start with {zones[0]['name']}."
        )
    return f"Look for {name} in {row['world']}."


def place_facts(places, wiki_all, texts):
    """Build a deterministic, checksum-bound story and source index per place."""
    isles = _isles(texts)
    page_hashes = {n: text_hash(text) for n, text in texts.items()}
    result = {}
    for place_id, row in places.items():
        name = row["name"]
        title, rev, body = _article(name, wiki_all, row["world"])
        passages = _passages(row, texts, isles)
        matched, quests = _shared(name, body, passages)
        blurb = _blurb(row, body, passages, matched, quests)
        entry = dict(
            id=place_id,
            name=name,
            title=title,
            rev=rev,
            wikiHash=text_hash(body) if body else "",
            blurb=blurb,
            matched=matched,
            pages=list(passages),
            prima=bool(passages),
            pageHashes={str(n): page_hashes[n] for n in passages},
        )
        entry["checksum"] = digest(entry)
        result[place_id] = entry
    return result
