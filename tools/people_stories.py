"""Create short, locally attributed character notes and per-source evidence."""

import html
import re

from atlas.config import digest

# Short editorial descriptions. Exact names keep shared titles and variants distinct.
STORIES = {
    "Arctus": "Dementia’s high priest serves at the Sacellum Arden-Sul. Ask Arctus how to succeed Syl or why his side should receive the Flame of Agnon.",
    "Athrelor": "Athrelor escaped the burning city of Kvatch from his basement and spent the night hiding in the woods.",
    "Baeralorn": "Anvil’s castle mage prefers his own research to guild meetings. His private quarters hold an Athletics skill book.",
    "Big Head": "This collector searches Bliss for forks every day. The one he most wants back is the Fork of Horripilation.",
    "Boldon": "Driven from Kvatch, Boldon now lives among the survivors camped along the road up to the city.",
    "Bothiel": "The Arcane University’s astronomer helps you trace the Necromancer’s Moon. With the Orrery add-on, she also needs help repairing her observatory.",
    "Caenlin": "Baenlin’s nephew takes over his uncle’s house in Bruma after a suspicious accident involving a mounted minotaur head.",
    "Dervenin": "Mania’s high priest wants the Flame of Agnon lit for his congregation. Ask him about Thadon’s succession at the Sacellum Arden-Sul.",
    "Errandil": "Arkay’s Living Saint serves as a cleric in Cheydinhal. His chapel is one of the sites attacked during Knights of the Nine.",
    "Gloorolros": "A stick seller who wanders Crucible, Gloorolros is one of the locals who can point you toward Uungor.",
    "Gundlar": "Gundlar cooks for Duke Thadon. The kitchen staff’s evening routine matters if you choose to undertake the Ritual of Mania.",
    "Hirtel": "This survivor rushes up as you approach the refugee camp. His warning is your first account of the attack on Kvatch.",
    "Iver": "Iver joins Thalfin and Merete outside Silorn, where the battlemages plan to intercept a black soul gem.",
    "Jorundr": "Imprisoned in Bruma for robbery, Jorundr has his own account of what happened to Arnora Auria and their stolen gold.",
    "Kithlan": "Syl’s steward knows the politics of the House of Dementia. Question him about the plot against the Duchess.",
    "Ma'zaddha": "A member of Crucible’s secret dueling society, Ma’zaddha is a lead in Syl’s investigation of a plot against her.",
    "Marcel Amelion": "This farmer’s gambling debts put his family at risk. His daughter Biene Amelion turns to the Fighters Guild for help.",
    "Orinthal": "Orinthal spends his days counting and measuring the world around him. Listen to him share his calculations on the streets of Bliss.",
    "Pyke": "A Knight of the Thorn stranded in the Isles, Pyke lost his medallion to Grummites. Look for him at Zoe Malene’s house in Hale.",
    "Ra'kheran": "This dissident Apostle wants to overthrow Ciirta. His allies in the Howling Halls can help you during Symbols of Office.",
    "Schlera Sestius": "This hunter makes her home in Pell’s Gate. Look for her walking around the settlement during the day.",
    "Thaedil": "A street performer in Bliss, Thaedil entertains passersby with acrobatics and juggling.",
    "Thalfin": "Thalfin commands the battlemages waiting outside Silorn. Speak to her to position the team before Falcar emerges.",
    "Voranil": "The owner of Riverview hosts Cheydinhal’s most exclusive weekend parties. His staff have a less flattering view of their employer.",
    "Weedum-Ja": "After losing her home in Kvatch, this pilgrim found shelter in a tent on the southwest side of the refugee camp.",
    "Aenvir": "A former employee of Norbert Lelles, Aenvir returns to the Anvil shop after dark with Dranas Lerano and Storn the Burly.",
    "Agarmir": "Agarmir supplies Thoronir’s shop with unusually cheap merchandise. Follow him to his Talos Plaza home to investigate the source.",
    "Alonzo": "One of the Black Bow leaders, Alonzo is among the bandits you encounter while helping Mazoga near Leyawiin.",
    "Amkaos": "A Dremora in Orthe’s service, Amkaos helps punish the cultists who question Mankar Camoran in Paradise.",
    "Amminus Gregori": "The Cheydinhal watch sends Gregori to monitor the gate outside the city. Ask him about the missing Knights of the Thorn.",
    "Antus Odiil": "Valus Odiil’s younger son joins his brother Rallus to defend the family farm near Chorrol against goblins.",
    "Arielle Jurard": "This undercover battlemage is investigating deaths on the Gold Road. Meet her at the Brina Cross Inn for your Anvil recommendation.",
    "Bhisha": "Bhisha loves dogs. His attempts to befriend the one in Crucible alarm its owner, Ushnar gro-Shadborgob, who fears cats.",
    "Caminalda": "A regular at the Brina Cross Inn, Caminalda takes an interest in your travels during the investigation of the Gold Road murders.",
    "Ciirta": "Ciirta leads the Apostles of the Light in the Howling Halls. Her followers are divided over her opposition to Sheogorath.",
    "Countess Alessia Caro": "Leyawiin’s countess wears the ring that Ahdarji wants back. Pay attention to her travel schedule and evening routine.",
    "Drarana Thelis": "When villagers begin disappearing from Harlun’s Watch, Drarana asks the Fighters Guild to investigate lights near the swamp.",
    "Dredhwen": "One of Passwall’s first settlers, Dredhwen now rents rooms at the Wastrel’s Purse in the Fringe.",
    "Dubok gro-Shagk": "Out of work in Leyawiin, Dubok joins Rellian and Vantus Prelius in causing trouble at the Five Claws Lodge.",
    "Earil": "Earil runs the spell shop in Crucible. He wants someone to deal with Brithaur, a thief who keeps troubling local merchants.",
    "Erthor": "After a summoning accident, the Skingrad guild sent Erthor to practice in Bleak Flats Cave. His colleagues haven’t heard from him since.",
    "Fithragaer": "The last survivor of a battlemage expedition into Nenyond Twyll, Fithragaer has news of the missing informant Mucianus Allias.",
    "Gaston Surilie": "Gaston and his brother Davide produce Surilie wine in Skingrad. Both can tell you about Glarthir’s behavior.",
    "Glenroy": "One of the Blades escorting the Emperor through the prison passages, Glenroy is wary of the prisoner who joins them.",
    "Gogan": "Gogan’s account of a meeting at the Flowing Bowl sends you looking for a gang targeting married men in Anvil.",
    "Grakedrig Ulfri": "The Dark Seducer commander at Cylarne wants to retake the Altar of Rapture from the Golden Saints.",
    "Grey-Throat": "A member of the Order of the Virtuous Blood, Grey-Throat spends his evenings at the group’s headquarters beneath Seridur’s house.",
    "Gunder": "Visit Gunder at Colovian Traders for general goods and furnishings for Rosethorn Hall in Skingrad.",
    "Herdir": "The court interrogator serves the House of Dementia. Syl places him at your disposal while you investigate the conspiracy against her.",
    "Irroke the Wide": "Irroke once trained the woman now known as Umbra. Ask him at Pell’s Gate where his former apprentice went.",
    "J'bari": "Leyawiin’s master of Light Armor shares a home with Tsrava. Bring an elven cuirass to earn his instruction.",
    "Jearl": "Ruma Camoran sent Jearl and Saveri Faram to monitor Cloud Ruler Temple. Their orders reveal the threat to Bruma.",
    "Kirsten": "A member of the Ulfgar family, Kirsten runs the inn in Bleaker’s Way. Ask her about the two families who share the village.",
    "Lord Lovidicus": "The Gray Prince’s search for proof of his ancestry leads to Lord Lovidicus and his abandoned stronghold at Crowhaven.",
    "Luronk gro-Glurzog": "A corrupt Watch captain harassed Luronk and his friend Ruslan in the Imperial City. Their testimony can help expose him.",
    "Maeva the Buxom": "Maeva’s husband left their farm near Anvil with a precious family heirloom. She wants the Fighters Guild to bring it back.",
    "Marana Rian": "The Imperial City’s master Sneak trainer asks you to demonstrate your skill by taking a particular coin from her pocket.",
    "Merete": "Merete is one of the battlemages stationed at Silorn. Speak to Thalfin about deploying the team for the ambush.",
    "Mirili Ulven": "This naturalist in Highcross is cataloging the Isles. Help her collect specimens and bring back live creatures for study.",
    "Nilawen": "Nilawen runs A Fair Deal in Bravil. She sells general goods and everything you need to furnish a new home in town.",
    "Nordinor": "A skooma dealer in Bravil, Nordinor is one of the people Faelian mentions when asking for help finding a supply.",
    "Ormellius Goldwine": "The Count of Kvatch is missing after the Daedric attack. Savlian Matius needs someone to search the castle for him.",
    "Orthe": "Orthe oversees the punishment of Ascended Immortals who lost faith in Mankar Camoran. You encounter him in the Forbidden Grotto.",
    "Pranal": "The retired warrior at the Roxey Inn offers master Heavy Armor training. First he needs help choosing a gift for the innkeeper.",
    "Rallus Odiil": "Rallus and his younger brother Antus are determined to reclaim their father’s farm from the goblins outside Chorrol.",
    "Rellian": "Rellian is one of three idle Fighters Guild members disrupting the Five Claws Lodge. Finding them work could restore the peace.",
    "Ri'Bassa": "The shaman of Border Watch knows the three signs of the K’Sharra prophecy. Ask him about them during Sheogorath’s quest.",
    "Rienna": "Rienna is waiting with two guildmates at Desolate Mine. Speak to her about the goblins before distributing their supplies.",
    "Roliand Hanus": "Roliand works undercover with Arielle Jurard at the Brina Cross Inn, investigating the attacks on travelers along the Gold Road.",
    "Ruslan": "Ruslan and his friend Luronk gro-Glurzog were shaken down by an Imperial Watch captain. Both can testify about the incident.",
    "Saveri Faram": "This Mythic Dawn spy works with Jearl to watch Cloud Ruler Temple. Their movements are a clue to the cult’s plans for Bruma.",
    "Seridur": "Seridur leads the Order of the Virtuous Blood. The vampire hunters meet in the basement of his Temple District home.",
    "Servatius Quintilius": "A captain of the Imperial Watch, Quintilius takes over Hieronymus Lex’s duties if Lex is transferred to Anvil.",
    "Shagol gro-Bumph": "Like the other villagers of Aleswell, Shagol disappeared from sight after a magical experiment at Fort Caractacus.",
    "Shum gro-Yarug": "Skingrad’s castle butler handles the sale of Rosethorn Hall. He can also arrange work in the castle during Lost Histories.",
    "Signy Home-Wrecker": "A member of Anvil’s Sirens, Signy works with Faustina Cartia to lure targets away from the Flowing Bowl.",
    "Suurootan": "This Bruma merchant stocks general goods, furnishings for the local house and a unique pair of trousers called Monkeypants.",
    "Torbern": "Torbern offers master Acrobatics training at Aerin’s Camp, high in the Jerall Mountains.",
    "Tove the Unrestful": "Tove dreams of building a skyboat in Bliss. Bring him calipers and tongs to help finish his invention.",
    "Tyrellius Logellus": "Bruma’s jailor is unusually interested in Jorundr’s stolen gold. His motives become clear during Two Sides of the Coin.",
    "Ulrich Leland": "Cheydinhal’s guard captain imposes punishing fines on the townspeople. Investigate their complaints during Corruption and Conscience.",
    "Ushnar gro-Shadborgob": "Ushnar’s fear of cats extends to the Khajiit. He wants Bhisha to stop visiting his dog in Crucible.",
    "Vantus Prelius": "Vantus and two fellow guild members have taken over the Five Claws Lodge. Ask around Leyawiin for someone willing to hire them.",
    "Varulae": "The owner of the Serpent’s Wake needs a family crystal ball recovered from her haunted ship in Anvil harbor.",
    "Weebam-Na": "This Leyawiin hunter shares his house with Bejeen. Mazoga wants to question him, and Nocturnal suspects the pair of theft.",
    "Dovesi Dran": "One of the guests at Summitmist Manor, Dovesi came to Skingrad for a treasure hunt. She takes a particular interest in Primo Antonius.",
    "Matilde Petit": "Matilde is one of five guests invited to Summitmist Manor. She hopes to find the gold before the other contestants do.",
    "Nels the Naughty": "This guest at Summitmist Manor is competing for a chest of gold. He takes a fatherly interest in Dovesi Dran.",
    "Primo Antonius": "Primo is one of five treasure hunters locked inside Summitmist Manor. His feelings for Dovesi can influence how the guests react.",
    "S'fara": "S’fara’s return from the Strange Door offers an early warning of what may await you on the other side.",
    "Vika": "A Dark Seducer stationed at Cylarne, Vika guards the entrance during the struggle over the Flame of Agnon.",
    "Staada": "This Golden Saint commander needs rescuing during The Helpless Army if you became ruler of Dementia.",
    "M'dirr": "M’dirr shares his home in Border Watch with Tsramla. Like his neighbors, he fears the omens of the K’Sharra prophecy.",
    "Tsramla": "Tsramla shares M’dirr’s home in Border Watch, the Khajiit village at the center of Sheogorath’s prophecy.",
    "J'riska": "J’riska is one of the villagers in Border Watch who believe that three omens will herald the end of the world.",
    "M'dasha": "A resident of Border Watch, M’dasha fears the end of the world foretold by the K’Sharra prophecy.",
    "Tsalajma": "Tsalajma lives in Border Watch, the village where Sheogorath asks you to bring a local prophecy to life.",
    "Torbal the Sufficient": "A hunter from Brindle Home, Torbal can tell you where to find Melus Petilius during Molag Bal’s quest.",
    "Agata": "Agata keeps the Leyawiin Mages Guild running while visions trouble Dagail. Ask her about the missing amulet for the Leyawiin Recommendation.",
    "Dagail": "The head of Leyawiin’s Mages Guild relies on a seer’s stone to quiet her visions. Dagail is also the master trainer in Mysticism.",
    "Alves Uvenim": "This alchemist sells spells at the Leyawiin Mages Guild. Her suspicions about Kalthar help explain the disappearance of Dagail’s amulet.",
    "Carahil": "Carahil leads the Anvil Mages Guild. To earn her recommendation, investigate the deaths of travelers on the Gold Road.",
    "Falcar": "Cheydinhal’s guild leader sends applicants diving for a dangerously heavy ring. Ask Deetsan about the well before you go.",
    "Kud-Ei": "Kud-Ei runs the Bravil Mages Guild. She needs help recovering Ardaline’s staff and has a personal stake in Henantier’s strange sleep.",
    "Henantier": "A magical experiment has trapped this Bravil scholar in his own dream. Kud-Ei knows how to follow him inside.",
    "J'skar": "This Bruma guild mage appears to have vanished. Volanaro knows the trick behind his disappearance.",
    "Jeanne Frasoric": "Bruma’s guild leader wants proof you can find a missing mage. Ask the other members what happened to J’skar.",
    "Teekeeus": "The Chorrol guild leader and Earana disagree over a dangerous book. Your choice of whom to trust shapes the recommendation quest.",
    "Raminus Polus": "Raminus handles admissions at the Arcane University. Bring him the recommendations from all seven city guild halls.",
    "Hannibal Traven": "As Arch-Mage, Traven banned necromancy from the Mages Guild. His decision puts the guild at odds with Mannimarco and his followers.",
    "Mannimarco": "The King of Worms commands the necromancers opposing Hannibal Traven. The Mages Guild investigation eventually leads to Echo Cave.",
    "Tar-Meena": "This Arcane University scholar studies Daedric cults. She can help decipher the clues hidden in Mankar Camoran’s Commentaries.",
    "Azzan": "Azzan runs the Anvil chapter of the Fighters Guild. Ask him for a contract to meet Arvena Thelas and investigate the trouble in her cellar.",
    "Arvena Thelas": "Arvena keeps pet rats in her Anvil cellar. The Fighters Guild sends you to find out what’s killing them.",
    "Pinarus Inventius": "Anvil’s resident hunter helps track the mountain lions threatening Arvena Thelas’s rats.",
    "Modryn Oreyn": "Based in Chorrol, this veteran of the Fighters Guild investigates the rival Blackwood Company. He entrusts you with the guild’s more sensitive assignments.",
    "Burz gro-Khash": "Burz hands out Fighters Guild contracts in Cheydinhal. One early job sends you to the guild members stranded in Desolate Mine.",
    "Vilena Donton": "The Fighters Guild master leads from Chorrol. Her sons’ service makes the rivalry with the Blackwood Company deeply personal.",
    "Maglir": "Maglir’s reluctance to finish a Fighters Guild contract sends you to Skingrad. His loyalty becomes a recurring concern for Modryn Oreyn.",
    "Mazoga the Orc": "Mazoga insists she’s a knight. The count of Leyawiin asks you to find out why she’s waiting in his castle.",
    "Biene Amelion": "Biene hopes her grandfather’s armor will cover a family debt. The Fighters Guild sends you to her home in Water’s Edge.",
    "The Gray Fox": "The masked leader of the Thieves Guild works through trusted intermediaries. His highest-ranking thieves receive personal assignments leading to the Ultimate Heist.",
    "Armand Christophe": "A Thieves Guild doyen, Armand tests recruits at midnight in the Garden of Dareloth on the Imperial City Waterfront.",
    "S'Krivva": "This Bravil doyen takes over the assignment of Thieves Guild jobs once you’ve risen through Armand’s ranks.",
    "Amusei": "Amusei competes with you for a place in the Thieves Guild. His repeated run-ins with the law bring your paths together again.",
    "Methredhel": "A rival in the Thieves Guild initiation, Methredhel knows the Waterfront well. Later she organizes a diversion against Hieronymus Lex.",
    "Hieronymus Lex": "This Imperial Watch captain is determined to catch the Gray Fox. His raids on the Waterfront put him in direct conflict with the Thieves Guild.",
    "Ahdarji": "A retired thief in Leyawiin wants a stolen ring returned. S’Krivva sends you to hear her side of the story.",
    "Orrin": "The blacksmith at Anvil Castle also works as a fence for trusted members of the Thieves Guild.",
    "Fathis Ules": "A well-connected fence for the Thieves Guild, Fathis also takes an interest in the Jemane family’s past.",
    "Lucien Lachance": "A Speaker for the Dark Brotherhood, Lucien visits prospective recruits in their sleep. His first contract sends you to the Inn of Ill Omen.",
    "Vicente Valtieri": "This vampire gives new Dark Brotherhood recruits their first contracts inside the Cheydinhal sanctuary.",
    "Ocheeva": "Ocheeva leads the Cheydinhal sanctuary. She assigns Dark Brotherhood contracts after you finish Vicente Valtieri’s jobs.",
    "The Night Mother": "The Dark Brotherhood receives its contracts through the Night Mother. Only the Listener hears her instructions directly.",
    "Adamus Phillida": "This Imperial Legion officer has spent his career pursuing the Dark Brotherhood. Retirement brings him to Leyawiin.",
    "Ungolim": "Ungolim visits the Lucky Old Lady in Bravil at night. His ritual matters to the Dark Brotherhood.",
    "Emperor Uriel Septim": "The Emperor recognizes you from his dreams during his escape through the prison. He entrusts you with the Amulet of Kings.",
    "Brother Martin": "A priest tending to survivors in Kvatch, Martin is the Emperor’s last heir. Jauffre sends you to bring him to safety.",
    "Jauffre": "The grandmaster of the Blades lives quietly at Weynon Priory. Bring him the Amulet of Kings to learn where to find the Emperor’s heir.",
    "Baurus": "One of the Emperor’s bodyguards, Baurus survives the escape through the prison. Meet him in the Imperial City to investigate the Mythic Dawn.",
    "Prior Maborel": "The prior welcomes travelers to Weynon Priory. After speaking to Jauffre, ask Maborel for help to borrow his paint horse.",
    "Brother Piner": "This monk trained with the Blades before settling at Weynon Priory. Ask him for help to receive a book on Block.",
    "Savlian Matius": "The captain of the Kvatch guard holds the barricade outside the ruined city. He needs the nearby Oblivion Gate closed before he can advance.",
    "High Chancellor Ocato": "Ocato oversees the Empire during the succession crisis. The defense of the provinces leaves him few troops to spare for Bruma.",
    "Burd": "Bruma’s guard captain needs to learn how to close an Oblivion Gate. He accompanies you through the gate outside the city.",
    "Mankar Camoran": "Founder of the Mythic Dawn, Mankar wrote the four Commentaries that conceal the route to his shrine. Ruma Camoran and Raven Camoran are his children.",
    "Ruma Camoran": "Mankar Camoran’s daughter oversees the initiation ritual at the Mythic Dawn shrine in Lake Arrius Caverns.",
    "Raven Camoran": "Mankar Camoran’s son meets prospective Mythic Dawn members in the Imperial City sewers. He has the fourth volume of the Commentaries.",
    "Gwinas": "This visiting scholar has reserved a rare volume of the Mythic Dawn Commentaries at First Edition. Find him there during The Path of Dawn.",
    "Phintias": "The bookseller at First Edition has a rare copy of Mankar Camoran’s third volume. Gwinas has already placed an order for it.",
    "Owyn": "The Blademaster runs the Blue Team from the Arena Bloodworks. Talk to him to join up and arrange your next match.",
    "Agronak gro-Malog": "The Arena’s Grand Champion fights under the name Gray Prince. He wants proof of his father’s identity and sends you to Crowhaven.",
    "Adoring Fan": "An enthusiastic spectator follows the Arena’s new Grand Champion. You can ask him to travel with you or wait behind.",
    "Umbacano": "An Imperial City collector pays for ancient Ayleid statues. Selling your first statue can bring an invitation to his manor.",
    "Herminia Cinna": "A collector of Ayleid antiquities in the Imperial City, Herminia questions what Umbacano plans to do with the Crown of Nenalata.",
    "Thoronir": "The owner of the Copious Coinpurse undercuts the other Market District merchants. They want to know where he gets his stock.",
    "Glarthir": "Glarthir believes his neighbors in Skingrad are watching him. He arranges a midnight meeting behind the chapel to hire you as a spy.",
    "Sinderion": "This alchemist works beneath the West Weald Inn in Skingrad. Bring him Nirnroot to help develop the Elixir of Exploration.",
    "Janus Hassildor": "The reclusive count of Skingrad keeps unusual hours. The Mages Guild values his knowledge of vampires and necromancers.",
    "Aldos Othran": "After losing his wife and home, Aldos is caught up in Cheydinhal’s dispute over the city guard’s excessive fines.",
    "Guilbert Jemane": "Separated from his twin Reynald as a child, Guilbert lives in Cheydinhal. Their resemblance explains the strange sightings reported in Chorrol.",
    "Velwyn Benirus": "Velwyn offers his grandfather’s Anvil manor at a suspiciously low price. His family history explains why the house is hard to sell.",
    "Varel Morvayn": "Varel runs Morvayn’s Peacemakers in Anvil. Visit the smith’s shop to trade equipment or have damaged gear repaired.",
    "Maenlorn": "Maenlorn runs the Flowing Bowl with his twin Caenlorn. Look for the brother in brown when you want to trade.",
    "Caenlorn": "One of the twins behind the Flowing Bowl in Anvil, Caenlorn wears blue. His brother Maenlorn handles the trading.",
    "Puny Ancus": "This Waterfront beggar is a source of local news. Ask about the Gray Fox when looking for a way into the Thieves Guild.",
    "Sheogorath": "The Prince of Madness rules the Shivering Isles from New Sheoth. He summons a mortal champion to help avert the Greymarch.",
    "Haskill": "Sheogorath’s chamberlain greets newcomers to the Shivering Isles. Once you enter the court, you can summon him for advice.",
    "Relmyna Verenim": "Relmyna’s experiments with flesh produced the Gatekeeper. Her attachment to her creation offers a clue to getting past it.",
    "Thadon": "The Duke of Mania presides over his court in New Sheoth. He wants you to recover a missing chalice from Dunroot Burrow.",
    "Syl": "The Duchess of Dementia suspects a plot against her. She grants you the authority to question the residents of Crucible.",
    "Sickly Bernice": "The proprietor of a tavern in Crucible believes she’s gravely ill. She asks you to bring back water from a hidden spring.",
    "Ahjazda": "This shopkeeper in Crucible is preparing for disaster. She needs help gathering three unusual items for her collection.",
    "Cutter": "A smith in Crucible, Cutter crafts Madness equipment from ore found around the Shivering Isles.",
    "Brithaur": "This compulsive thief has become a nuisance to the merchants of Crucible. Earil wants a solution to the thefts.",
    "Amiable Fanriene": "A fear of falling walls keeps this resident of Bliss awake. He wants to trade his bed indoors for a place under the stars.",
    "Lathon": "Formerly Sir Roderic’s squire, Lathon brings word of the missing Crusader relics to the Priory of the Nine.",
    "Sir Amiel": "The first commander of the Knights of the Nine left a record of his final expedition. His journal points the way to the old priory.",
    "Sir Thedret": "A captive in Fort Bulwark, Sir Thedret can help you understand the trials guarding the Shield of the Crusader.",
    "The Prophet": "A preacher outside the ruined chapel in Anvil calls for a champion. Speak to him to begin the pilgrimage of the Nine Divines.",
    "A Stranger": "This secretive Thieves Guild contact works out of Anvil’s Abandoned House. Seek him out when arranging Hieronymus Lex’s transfer.",
    "Adosi Serethi": "Adosi tends horses in Aleswell. Her brother Diram runs the village inn, where the family has fallen victim to Ancotar’s experiment.",
    "Adrian Decanius": "A resident of the Imperial City’s Elven Gardens, Adrian spends much of his time at home.",
    "Adventurer": "This member of an Orc captain’s expedition tries to force a way past the Gatekeeper at the Gates of Madness.",
    "Afflicted Brethren": "These five followers of Azura contracted vampirism while hunting a vampire. They sealed themselves inside Gutted Mine.",
    "Aleron Loche": "Aleron’s gambling debts have taken him from Bravil to Fort Grief, where Kurdan plans to use him as bait.",
    "Alga": "A bard and basic Speechcraft trainer, Alga shares a home with Honmund in Bruma.",
    "Andragil": "Bravil’s master Block trainer puts prospective students through a practical test. Bring a referral from an advanced trainer.",
    "Apostle": "Ciirta founded this order of light seekers after losing faith in Sheogorath. The Apostles gather in the Howling Halls.",
    "Arena Mouth": "The voice of the Imperial City Arena announces the matches. You hear this commentator but never meet him in person.",
    "Argonian Chieftain": "The tribe’s leader waits deep inside Veyond Cave in the chamber called the Veyond Sea of Darkness.",
    "Argonian Shaman": "These shamans serve the tribe in Veyond Cave. Look for them in Black Waters and the Sea of Darkness.",
    "Argonian Tribesman": "Members of this isolated tribe live throughout the four chambers of Veyond Cave.",
    "Aron Verethi": "This priest can take over for Avrus Adas at Leyawiin’s Chapel of Zenithar after Knights of the Nine.",
    "Ascended Immortal": "These Mythic Dawn followers died in Mankar Camoran’s service. He rewarded them with eternal life in his Paradise.",
    "Ayleid Guardian": "Two ancient guardians stand watch in the Hall of Epochs. Opening the way to the Imperial Palace can awaken them.",
    "Azani Blackheart": "The Fighters Guild is looking for this Redguard nightblade. His hideout in Atatar holds a collection of rare books about the Ayleids.",
    "Bazur gro-Gharz": "This Cheydinhal thief belongs to the Orum gang, a local smuggling ring with ties to the Camonna Tong.",
    "Beirir": "A scholar of the Ulfgar clan, Beirir lives alongside the rival Dalvilu family in Bleaker’s Way.",
    "Belmyne Dreleth": "This battlemage ventured through the Strange Door in Niben Bay. His return offers a warning about the Shivering Isles.",
    "Black Rock Captain": "The ghost of a ship’s captain haunts the hidden wreck in Black Rock Caverns alongside his crew.",
    "Black Rock Pirate": "Five dead sailors still follow their captain around the wreck hidden in Black Rock Caverns.",
    "Blackwood Company Guard": "These mercenaries protect the Blackwood Company’s interests in Leyawiin and at Glademist Cave.",
    "Blackwood Company Member": "This mercenary died during the Blackwood Company’s expedition to Forsaken Mine. The body offers a clue to what happened there.",
    "Blanche Mastien": "Blanche worships Namira alongside Degil and Hjolfrodi the Harrier at the Daedric Prince’s shrine.",
    "Blue Team Combatant": "This fighter represents the Blue Team in the Imperial City Arena.",
    "Boethia's Chosen": "Boethia selects champions from different races to compete against you in the Tournament of the Ten Bloods.",
    "Bogrum Gro-Galash": "Bogrum serves food and rents beds at the Lonely Suitor Lodge in Bravil.",
    "Bosmer Thief": "The theft of Rythe Lythandas’s Brush of Truepaint left this thief stranded inside a painting.",
    "Bradon Lirrian": "Vampire hunter Raynil Dralas killed Bradon in Bruma. His widow Erline disputes the accusations against him.",
    "Bremman Senyan": "One of the surviving Knights of the Thorn, Bremman is wounded and sheltering inside the Cheydinhal Oblivion Gate.",
    "Bruccius the Orphan": "This Cheydinhal beggar sleeps behind the March Rider near the guild well. Ask him about the chapel during The Elven Maiden.",
    "Camilla Lollia": "This necromancer joins the attack on the Bruma Mages Guild. Look for her inside the ruined hall during A Plot Revealed.",
    "Camonna Tong Thug": "Two members of this Morrowind crime syndicate work with Dulfish gro-Orum’s skooma ring from Walker Camp.",
    "Captain Baszone Patneim": "This pirate commands the Sea Tub Clarabella, a ship docked in Anvil with an unusual cargo of sheep.",
    "Caranya": "A Master-Wizard on the Council of Mages, Caranya takes the Necromancer’s Amulet to Fort Ontus for safekeeping.",
    "Cartrus Gavinius": "This healer joined the Fighters Guild expedition to Forsaken Mine. Modryn Oreyn wants to know why no one has returned.",
    "Casta Scribonia": "A popular author in Chorrol, Casta lives near the Chapel of Stendarr. Her books are mentioned in conversation but unavailable to read.",
    "Chapel Guard": "This sentry patrols the undercroft of Cheydinhal’s Chapel of Arkay during The Elven Maiden.",
    "Cingor": "Cingor belongs to the Leyawiin Fighters Guild but rarely visits the hall. His secret allegiance is to the Mythic Dawn.",
    "Count Andel Indarys": "A former member of House Hlaalu, Andel rules Cheydinhal. His son Farwil leads the Knights of the Thorn.",
    "Count Marius Caro": "Leyawiin’s ruler asks you to investigate Mazoga’s claim to knighthood. He can also sell you a home in the city.",
    "Count Regulus Terentius": "The ruler of Bravil receives visitors at the castle. Speak to him about buying property or sending troops to Bruma.",
    "Countess Arriana Valga": "The widowed ruler of Chorrol needs help finding a missing portrait of her late husband. Speak to her to begin Canvas the Castle.",
    "Countess Millona Umbranox": "Millona governs Anvil while her husband Corvus remains missing. His disappearance matters to the Thieves Guild.",
    "Countess Narina Carvain": "Bruma’s ruler collects Akaviri artifacts. Her search for the Draconian Madstone leads into the mountains during Lifting the Vale.",
    "Court Healer": "After The Prince of Madness, this healer takes a post near Haskill in the throne room and can restore your health on request.",
    "Cyronin Sintav": "One of Iniel Sintav’s four nephews, Cyronin shares a home with his wife Carmana in the Elven Gardens District.",
    "Damian Magius": "Damian watches over the Imperial Trading Company’s warehouse on the Imperial City Waterfront.",
    "Dancer": "This performer joins Sheogorath’s court in the New Sheoth throne room after The Prince of Madness.",
    "Dark Brotherhood Murderer": "New recruits arrive at the Cheydinhal sanctuary after Honor Thy Mother. You can ask one to accompany you.",
    "Dark Minion": "A vampire who moves into Deepscorn Hollow once you buy the Dark Minion upgrade from Rowley Eardwulf.",
    "Dead Argonian Agent": "The Argonian court sent this agent after the fugitive Shadowscale Scar-Tail. The trail ends in Bogwater.",
    "Dead Captain": "The captain of the Serpent’s Wake died alongside his crew in Anvil. His ghost still haunts the ship.",
    "Dead Captive": "These remains mark prisoners who died in captivity. You can encounter them in several caves and ruins around Cyrodiil.",
    "Dead Courier": "A letter on this courier’s body in Ebrocca sheds light on the Malifant family’s correspondence.",
    "Dead Crewmember": "The crew of the Serpent’s Wake died shortly after docking at Anvil. Their ghosts keep Varulae from retrieving her crystal ball.",
    "Dead Scholar": "This researcher died investigating the lost Ayleid settlement of Abagarlas inside Sideways Cave.",
    "Dead Traveler": "The traps in Ebrocca claimed this traveler before a love letter from Highcross could reach its destination.",
    "Dead Treasure Hunter": "An adventurer who died exploring Cyrodiil’s ruins. The equipment left behind varies with the location.",
    "Dead Volunteer": "This Heretic volunteered for a sacrifice in the pit of Fain in hopes of hastening Gyub’s rebirth.",
    "Dead Wood Elf": "This messenger carried sealed correspondence out of Ebrocca for the Malifant family but never escaped the ruins.",
    "Deepscorn Prisoner": "A captive monk in the cloister beneath Deepscorn Hollow. Vampires can visit him to feed.",
    "Doorkeeper": "The first Mythic Dawn contact inside Lake Arrius Caverns screens visitors seeking admission to the shrine.",
    "Dovyn Aren": "A retired Thieves Guild member, Dovyn lives in the Elven Gardens District and offers basic Alteration training.",
    "Dremora Feydnaz": "A Dremora associated with the towers of Oblivion, including the World Breaker.",
    "Drothmeri Commander": "The commander oversees Frathen Drothan’s troops from a private residence in Sundercliff Commune.",
    "Drothmeri Steward": "Vaske keeps track of Drothmeri personnel and supplies at Sundercliff Watch.",
    "Elante of Alinor": "A scholar of Daedric shrines, Elante needs an escort through Brittlerock Cave to study the shrine inside.",
    "Eris Senim": "This priest can replace Uravasa Othrelas at the Great Chapel of Mara in Bravil after Knights of the Nine.",
    "Erline Lirrian": "Erline believes her husband Bradon was wrongly accused of vampirism. Ask her about the hunter who killed him in Bruma.",
    "Eugal Belette": "Eugal claims to be a newcomer to Chorrol. He secretly serves the Mythic Dawn as a sleeper agent.",
    "Eyja": "Eyja works at Colovian Traders in Skingrad. Once you own Rosethorn Hall, she may offer to become your housekeeper.",
    "Fallen Knight of the Thorn": "This knight joined Farwil Indarys’s expedition through the Oblivion Gate outside Cheydinhal and never returned.",
    "Felas Sarandas": "This Passwall resident goes to great lengths to avoid dirt and disease. He shares Nanette Don’s house.",
    "Felldew Addict": "Two addicts keep Joofy the Brown company in Dunroot Burrow’s Sanctum of Decadence during Addiction.",
    "Forgotten One": "These followers of Namira live in darkness inside Anga. Priests of Arkay have arrived to bring them light.",
    "Foul Fagus": "A beggar in Skingrad, Fagus can point you toward the missing thief during Lost Histories.",
    "Fralav the Faker": "Fralav begs for coins in the Elven Gardens District. He can supply local information to members of the Thieves Guild.",
    "Gaius Prentus": "This Imperial guards the Strange Door in Niben Bay. Speak to him before entering the Shivering Isles.",
    "Ghost": "An unused spirit originally linked to the Hill of Suicides. Other ghosts fill that role in the released game.",
    "Hackdirt Brethren": "Members of this secretive group occupy the tunnels beneath Hackdirt. They guard the caverns during A Shadow Over Hackdirt.",
    "Hasathil": "Hasathil lives in Anvil with Heinrich Oaken-Hull, captain of the Serpent’s Wake.",
    "Hides-His-Heart": "An enforcer sent to collect François Motierre’s debt, he must witness the staged death during The Assassinated Man.",
    "Hil the Tall": "Hil serves the Nine as a priest and healer at Cheydinhal’s Chapel of Arkay.",
    "Hillod the Outlaw": "A fugitive thief, Hillod hides in the Abandoned Shack on the Imperial City Waterfront.",
    "Homraz gra Morgrump": "An unused thief originally intended for an encounter in Chorrol. She never appears in normal play.",
    "Honmund": "A Bruma prospector who lives with Alga, Honmund searches the countryside for clouded funnel cap mushrooms.",
    "Hrol Ulfgar": "Hrol leads the Ulfgar family in Bleaker’s Way. Mephala wants to turn his clan against the neighboring Dalvilus.",
    "Ilend Vonius": "Ilend survived the first attempt to close the Kvatch gate. He can explain what became of the other guards sent through it.",
    "Imperial Legion Battlemage": "These spellcasting Legion soldiers guard the Arcane University in the Imperial City.",
    "Irene Metrick": "A master Blunt trainer, Irene lives in the northwestern part of the Imperial City’s Elven Gardens District.",
    "J'Ghasta": "A boxer in Bruma with ties to the Black Hand, J’Ghasta appears during the Dark Brotherhood contract Broken Vows.",
    "Jak Silver": "The Supplier upgrade brings Jak to Dunbarrow Cove. Look for him below deck aboard the Black Flag.",
    "Jee-Tah": "This Blackwood Company member spends his days trading gossip at the Lonely Suitor Lodge in Bravil.",
    "Jensine": "This Market District pawnbroker wants to know how Thoronir keeps his prices so low. Ask her about Unfriendly Competition.",
    "Jiv Hiriel": "Jiv doubts the methods of Hackdirt’s cult. His willingness to talk can help you find Dar-Ma.",
    "Jorck the Outcast": "Jorck begs in Bruma and sleeps behind Arnora’s house. Ask him about the Thieves Guild.",
    "Juggler": "An unused court performer in the Shivering Isles. You won’t encounter her in normal play.",
    "Kastus Sintav": "One of Iniel Sintav’s four nephews, Kastus has a home in the Imperial City’s Elven Gardens District.",
    "Khafiz": "Buy the Fence upgrade for Dunbarrow Cove to trade stolen goods with Khafiz near the Black Flag.",
    "Knight of Order": "These crystalline soldiers serve Jyggalag. They appear near active Obelisks of Order during the Greymarch.",
    "Knight of the Nine": "An unnamed recruit can take the place of a fallen knight at the priory after the order’s final quest.",
    "Kovan Kren": "The Spymaster upgrade brings Kovan to the northeastern corner of Dunbarrow Cove’s main cavern.",
    "Larthjar the Laggard": "A beggar jailed in Castle Skingrad, Larthjar knows what happened to the missing thief Theranis.",
    "Lazy Kaslowyn": "A Chorrol beggar and Thieves Guild contact, Kaslowyn sleeps southeast of Modryn Oreyn’s house.",
    "Lithnilian": "A scholar staying at the Imperial Bridge Inn, Lithnilian wants his research notes recovered from Bramblepoint Cave.",
    "Llevana Nedaren": "This Cheydinhal farmer speaks out against the city guard’s excessive fines. Her concern for Aldos Othran draws you into the dispute.",
    "Luckless Lucina": "A Cheydinhal beggar who sleeps behind Willow Bank, Lucina can tell guild thieves about the local chapel.",
    "Lum gro-Baroth": "Lum offers advanced Block training at the Chorrol Fighters Guild. Only his brother Kurz is a member.",
    "Lurio Maenius": "An unused Imperial resident recorded in the game data. He does not appear during normal play.",
    "Lyra Rosentia": "A resident of Bruma, Lyra keeps an unusual collection of Akaviri artifacts in her house.",
    "Mage": "These mages accompany Caranya to Fort Ontus when she takes custody of the Necromancer’s Amulet.",
    "Mage Apprentice": "These students study at the Arcane University. After Confront the King, the new Arch-Mage can recruit an apprentice as a follower.",
    "Mage Scholar": "These members of the Mages Guild pursue their studies on the grounds of the Arcane University.",
    "Mahei": "Mahei lives in Leyawiin and teaches the basics of Athletics.",
    "Mariette Rielle": "This necromancer occupies the Ayleid ruin of Nenyond Twyll during Liberation or Apprehension?",
    "Melliwin": "The Fletcher upgrade brings Melliwin to Dunbarrow Cove. Look near the archery targets for advanced Marksman training.",
    "Mercator Hosidus": "Mercator arranges audiences with Count Janus Hassildor in Skingrad. The meeting he sets up during Ulterior Motives deserves caution.",
    "Mercenary": "These hired fighters occupy Fort Sutch before the Dark Brotherhood contract Bad Medicine begins.",
    "Miner": "Three miners died when goblins overran Desolate Mine. The Fighters Guild sends a team to clear the tunnels.",
    "Morag Tong Assassin": "This imprisoned assassin awaits discovery in the jail at Sundercliff Village during the search for Mehrunes’ Razor.",
    "Murdered Beggar": "The body in Bradon Lirrian’s cellar is a key piece of evidence in Bruma’s vampire investigation.",
    "Mythic Dawn Leader": "A Mythic Dawn agent involved in the attack on Weynon Priory.",
    "Nermus the Mooch": "A beggar in Chorrol, Nermus sleeps among the rocks behind the Chapel of Stendarr. Ask him about the Thieves Guild.",
    "Night Child": "An unused spirit intended to haunt the Night Mother’s crypt. It does not appear in normal play.",
    "Nigidius the Needy": "This Skingrad beggar can help members of the Thieves Guild trace a missing thief during Lost Histories.",
    "Noveni Othran": "This necromancer appears at Wellspring Grove when the Mages Guild sends you to collect wood for a staff.",
    "Orc Adventurer Captain": "The captain leads an expedition against the Gatekeeper to force passage into the Shivering Isles.",
    "Ormil": "Ormil runs the Bloated Float, a floating inn on the Imperial City Waterfront. Renting a bed there starts An Unexpected Voyage.",
    "Pale Lady": "A vampire hiding beneath Castle Skingrad, the Pale Lady visits the dungeon through a secret passage.",
    "Palonirya": "The owner of Divine Elegance in the Imperial City’s Market District also offers master training in Mercantile.",
    "Philip Franc": "A hunter by trade, Philip lives in the settlement of Blankenmarch.",
    "Pirate": "These sailors crew the Marie Elena on the Imperial City Waterfront. They guard the ship during A Watery Grave.",
    "Pista Marillin": "Pista waits tables at the King and Queen Tavern in the Elven Gardens when gambling doesn’t distract him.",
    "Priest of Arkay": "Four priests venture into Anga to bring light to Namira’s followers. Their mission prompts the Daedric Prince to intervene.",
    "Priest of Order": "These servants of Jyggalag tend the Obelisks that bring Knights of Order into the Shivering Isles.",
    "Prisoner": "Herdir keeps these prisoners in the cells beneath the House of Dementia in New Sheoth.",
    "R'vanni": "A Khajiit pauper struggling with addiction, R’vanni stays in the skooma den in southeastern Bravil.",
    "Ra'Jahirr": "This Khajiit enforcer has a house in Leyawiin.",
    "Ra'Jhan": "Ra’Jhan takes great pride in his new home in the Imperial City’s expensive Elven Gardens District.",
    "Rancid Ra'dirsha": "This Leyawiin beggar sleeps in the southwest corner of town and can help locate Ahdarji during the search for her ring.",
    "Refugee": "These displaced residents shelter in Xeddefen during the invasion of the Fringe.",
    "Rendil Drarara": "A self-proclaimed master chef in Bliss, Rendil devotes his days to cooking.",
    "Reynald Jemane": "Reynald frequents the Grey Mare in Chorrol. Reports of his double in Cheydinhal lead to a long-lost brother.",
    "Ri'Zakar": "Ri’Zakar commands the Blackwood Company from its hall in Leyawiin. The Fighters Guild investigation leads to his headquarters.",
    "Rigmor": "A mercenary staying at the Roxey Inn, Rigmor travels with Brucetus Festinius and S'razirr in search of Ayleid treasures.",
    "Rufio": "A contract from Claudius Arcadia has made this pilgrim the target of your first Dark Brotherhood assignment. He stays downstairs at the Inn of Ill Omen.",
    "Sakeepa": "A herder in Aleswell, Sakeepa is rarely without his dog. Ancotar’s spell has affected the whole village.",
    "Salmo": "Skingrad’s baker supplies both the Two Sisters Lodge and the West Weald Inn.",
    "Samuel Bantien": "A retired locksmith, Samuel lives with his wife in the Imperial City’s Talos Plaza District.",
    "Shelden": "Shelden claims to have been Passwall’s first resident. That distinction led him to appoint himself mayor.",
    "Sir Roderic": "This veteran knight searches for the Crusader’s relics with his squire Lathon. Their travels take them to Underpall Cave.",
    "Tahm Blackwell": "Hire Tahm through Dunbarrow Cove’s Security Expert upgrade to bring a new specialist to the hideout.",
    "Tamika": "One of Skingrad’s two major winemakers, Tamika works the vineyards outside the city.",
    "Test Subject": "These are the remains of victims of Relmyna Verenim’s experiments in Xaselm.",
    "The Forgemaster": "The smith supplying the Drothmeri Army holds one of the enchanted bezoars needed to enter Varsa Baalim.",
    "Theranis": "A missing thief last seen in Castle Skingrad, Theranis was looking for a book on the lost histories of Tamriel.",
    "Toutius Sextius": "Glarthir suspects this Skingrad resident of spying on him. You can follow Toutius to investigate during Paranoia.",
    "Trayvond the Redguard": "An Evoker in the Cheydinhal Mages Guild, Trayvond sells spells at the guild hall.",
    "Trevaia": "This priestess sells potions and spells at Anvil’s Chapel of Dibella before the events of Knights of the Nine.",
    "Ulrika Ulfgar": "Ulrika is a healer in the Ulfgar family at Bleaker’s Way, where Mephala wants to provoke a feud.",
    "Urnsi Serethi": "This huntress is the sister of Diram, the innkeeper at Aleswell. Ancotar’s experiment has made the village invisible.",
    "Ursanne Loche": "Her husband Aleron went missing after running up gambling debts. Speak to Ursanne in Bravil to start the search.",
    "Uzul gro-Grulam": "This warrior shares Myvryna Arano’s shack on the Imperial City Waterfront.",
    "Varon Vamori": "A bard and advanced Speechcraft trainer, Varon knows where Ardaline’s missing staff went. Ask him in Bravil.",
    "Victim": "Relmyna Verenim keeps five captives in Xaselm for her experiments.",
    "Vidkun": "Falcar sent this young recruit to recover a heavy ring from the well behind the Cheydinhal Mages Guild.",
    "Worm Anchorite": "During Necromancer’s Moon, watch this necromancer at Dark Fissure for a clue to the purpose of the altar.",
    "Wrath": "This thief uses a code name as a member of the Blackwater Brigands, the gang behind the hijacking of the Bloated Float.",
    "Yellow Team Combatant": "This fighter represents the Yellow Team when you watch a match at the Imperial City Arena.",
    "Ysabel Andronicus": "The Arena’s Battle Matron trains and manages the Grand Champion. Speak to her in the Bloodworks once you earn that title.",
    "Areldur": "A priest in Chorrol’s Chapel of Stendarr, Areldur knows the history of the curse afflicting Kellen.",
    "Aurelinwae": "This enchanter sells upgrades for Frostcrag Spire at the Mystic Emporium in the Imperial City.",
    "Avita Vesnia": "Meet Avita at Kynareth’s shrine to learn what you must do to earn the Boots of the Crusader.",
    "Brellin": "After The Sword of the Crusader, Brellin comes to the priory hoping to join the Knights of the Nine.",
    "Carodus Oholin": "A crusader at the Chapel of Zenithar in Leyawiin, Carodus can help you seek the Mace of the Crusader.",
    "Frathen Drothan": "This renegade Telvanni wizard leads the Drothmeri Army into Varsa Baalim in search of Mehrunes’ Razor.",
    "Geimund": "Geimund arrives with his brother Gukimir to seek admission to the revived Knights of the Nine.",
    "Gukimir": "Gukimir and his brother Geimund come to the priory to join the Knights of the Nine.",
    "Jesper": "Jesper is a priest at the Shrine of Kynareth in the Great Forest, north of Haynote Cave.",
    "Kellen": "A descendant of Sir Casimir, Kellen suffers from an inherited curse. Look for him at the Chapel of Stendarr in Chorrol.",
    "Msirae Faythung": "Once Mehrunes Dagon’s champion, Msirae paid dearly for failing his master. He guards the Razor in the Nefarivigum.",
    "Nilphas Omellian": "This trader sells upgrades for Battlehorn Castle. Find him at the Merchants Inn in the Imperial City.",
    "Pelinal Whitestrake": "The Divine Crusader fought the Ayleids with gifts from the gods. His lost relics are central to Knights of the Nine.",
    "Selene Duronia": "Selene takes over spell sales at the Chapel of Dibella in Anvil after Trevaia’s death.",
    "Sergius Turrianus": "After Wisdom of the Ages, this smith offers repairs around the clock at the Priory of the Nine.",
    "Sir Berich": "This former Knight of the Nine haunts Underpall Cave as Lord Berich Vlindrel. The search for the Sword of the Crusader leads there.",
    "Sir Gregory": "One of the original Knights of the Nine, Sir Gregory now stands watch with his fellow spirits beneath the priory.",
    "Stanet": "A priest of Kynareth, Stanet serves at her shrine in the Great Forest north of Haynote Cave.",
    "Dark Seducer Grakedrig": "A mage of the Dark Seducers, the Daedric guards of Dementia in the Shivering Isles.",
    "Golden Saint Auredel": "A member of the Golden Saints, the Daedric guards of Mania in the Shivering Isles.",
    "Rona Benanius": "Rona serves at Battlehorn Castle. Once you purchase the relevant upgrades, she can bring food and wine from the stores.",
    "Sister Angrond": "This priestess grows Lady’s Mantle with Sister Phebe Jeanard in the gardens of Gottlesfont Priory.",
    "Sontaire": "Sontaire runs Books of Bliss, the only bookstore in the Shivering Isles.",
    "Tooth-in-the-Sea": "The master Alteration trainer spends his days underwater. At night, look for his camp on the shore north of Bravil.",
}


def plain(value):
    value = re.sub(r"[\u200b-\u200f]", "", value)
    value = re.sub(r"<!--.*?-->|<ref[^>]*?/>|<ref.*?</ref>", "", value, flags=re.S)
    value = re.sub(r"\[\[(?:File|Category|Image):.*?\]\]", "", value)
    value = re.sub(
        r"\[\[([^]|]+)(?:\|([^]]*))?\]\]",
        lambda m: m[2] or m[1].split(":")[-1].split("#")[0],
        value,
    )
    value = re.sub(r"\{\{[^{}]*\}\}|__\w+__|</?[^>]+>", "", value)
    value = html.unescape(value).replace("'''", "").replace("''", "").replace("_", " ")
    return " ".join(value.split()).replace(" ,", ",").replace(" .", ".")


def word(value):
    return re.compile(
        r"(?<![\w-])" + re.escape(value.replace("’", "'")) + r"(?![\w-])", re.I
    )


def sentences(texts):
    # Keep numbered map entries separate, even where the PDF omits punctuation.
    return {
        page: [
            s.strip()
            for s in re.split(
                r"(?<=[.!?])\s+(?=[A-Z0-9“])|\s+(?=\d{1,2}\. [A-Z])",
                " ".join(text.replace("\u00ad", "").replace("’", "'").split()),
            )
            if s.strip()
        ]
        for page, text in texts.items()
    }


def evidence(row, body, guide, candidates):
    """Compare named references in the same sentence, never across a whole page."""
    if not body or not row["mentions"]:
        return []
    # The UI also indexes shortened forms. Only unique source aliases may
    # count as a guide match when rebuilding a previously generated row.
    subjects = [word(s) for s in row["links"] if s in row["aliases"]]
    raw = plain(body).replace("’", "'")
    patterns = []
    for kind, value in candidates:
        if (
            not value
            or len(value) < 4
            or value.casefold()
            in {"other", "unknown", "quest-dependent", "varies", "main quest"}
        ):
            continue
        rx = word(value)
        if rx.search(raw) and not rx.search(row["name"]):
            patterns.append((kind, value, rx))
    hits = {}
    for n, _ in row["mentions"]:
        for sentence in guide[n]:
            names = [i.span() for rx in subjects for i in rx.finditer(sentence)]
            if not names:
                continue
            for kind, value, rx in patterns:
                for hit in rx.finditer(sentence):
                    # Reject hits embedded in the subject's name or far down a table.
                    if any(
                        0 <= max(hit.start() - b, a - hit.end()) <= 112
                        for a, b in names
                    ):
                        hits.setdefault(value, dict(kind=kind, value=value, page=n))
                        break
    order = {"Quest": 0, "Training": 1, "Place": 2, "Group": 3, "Person": 4, "City": 5}
    return sorted(hits.values(), key=lambda v: (order[v["kind"]], v["page"]))[:5]


def role_sentence(row, body):
    """Condense a short, attributed identifying clause from the matching UESP entry."""
    name = row["name"]
    if not body:
        return ""
    lead = re.search(r"(?m)^(?:The |A |An )?'''" + re.escape(name) + r"'''[^\n]*", body)
    if not lead:
        return ""
    text = plain(lead[0])
    if not text.startswith(name + " ") and not text.startswith(name + ","):
        return ""
    fact = re.split(r"(?<=[.!?])\s+", text)[0].rstrip(".")
    fact = fact[len(name) :].strip()
    fact = re.sub(
        r"^, (?:an?|the) [^,]{1,50}, (is |was |works |owns |runs |lives )", r"\1", fact
    )
    if not re.match(
        r"^(?:is|was|owns|works|lives|sells|runs|serves|can be found)\b", fact
    ):
        return ""
    # Prefer the character's occupation or tie to the community over race/class.
    race = re.escape(row["race"])
    fact = re.sub(
        r"^(is|was) (?:an?|the) "
        + race
        + r" [\w -]{1,22} (?:who |and )(owns|runs|lives|works|serves|sells|is|was) ",
        r"\2 ",
        fact,
        flags=re.I,
    )
    fact = re.sub(
        r"^(is|was) (?:an?|the) " + race + r" [\w -]{1,22} (?:and |who is )(an?|the) ",
        r"\1 \2 ",
        fact,
        flags=re.I,
    )
    fact = re.sub(
        r"^(is|was) (?:an?|the) "
        + race
        + r" ([\w -]{1,22}) (?:residing|living) (in|at) ",
        r"lives \3 ",
        fact,
        flags=re.I,
    )
    fact = fact.replace("can usually be found", "is usually").replace(
        "can be found at", "is at"
    )
    if len(fact.split()) > 19:
        for split in (
            ", ",
            " who ",
            " where ",
            " which ",
            " and ",
            " as well as ",
            " located ",
        ):
            brief = fact.partition(split)[0]
            if 5 <= len(brief.split()) <= 19 and brief[-1] not in ":(-":
                fact = brief
                break
    if (
        not 4 <= len(fact.split()) <= 19
        or len(fact) > 142
        or re.search(
            r"[\[\]{}|;:<>!?=]|\. |\"| / |[()]| [Aa]s [Aa]$|(?:,|\bthe|\bfrom|\bof|\bat|\ba|\bin)$",
            fact,
        )
    ):
        return ""
    if fact.lower().endswith((row["race"] + " " + row["job"]).lower()):
        return ""
    return f"{name} {fact}."


def variant(row):
    """Treat quest doubles, collective pages and shared display names explicitly."""
    title, name = row["title"], row["name"]
    if title == "Shivering:Syl (double)":
        return "This decoy lies in the Duchess’s quarters during Ritual of Dementia. Kithlan can explain what happened to the real Syl."
    if title == "Shivering:Count Cirion":
        return "The last ruler of Vitharn fell during the assault on the city. His remains lie in the mausoleum beside the countess."
    if title == "Shivering:Countess Cirion":
        return "The countess died alongside her husband in the fall of Vitharn. They share a tomb in the city’s mausoleum."
    if title.endswith((" (Mania)", " (Dementia)")):
        side = title.rsplit("(", 1)[1][:-1]
        return f"This is the {side} version of {name}. Both halves live in Split, where their rivalry drives The Great Divide."
    if title == "Oblivion:Jailor":
        jail = row["site"].strip("'")
        return f"This guard controls access to the cells at {jail}. Speak to the jailor to visit a prisoner."
    if title == "Oblivion:Bruma Allies":
        city = name.split()[0]
        if city == "Bruma":
            return "Part of the local force defending Bruma against the Daedric invasion outside the east gate."
        return f"This soldier can join the defense of Bruma if you secure reinforcements from {city} during Allies for Bruma."
    if title == "Oblivion:Bodyguard":
        charge = {
            "Cheydinhal": "Count Andel Indarys",
            "Chorrol": "Countess Arriana Valga",
            "Anvil": "Countess Millona Umbranox",
            "Leyawiin": "Adamus Phillida",
        }.get(row["city"], "a local official")
        return f"A guard from the local watch assigned to protect {charge} in {row['city']}."
    if title == "Oblivion:Laborers":
        return "The Drothmeri Army forces these workers to mine iron ore at Sundercliff Watch for its forge."
    if title == "Oblivion:Drothmeri Army":
        return f"A {name.split()[-1].lower()} in Frathen Drothan’s army, stationed at Sundercliff Watch during the search for Mehrunes’ Razor."
    if title == "Oblivion:Battlehorn Castle Men-At-Arms":
        return "A member of Battlehorn Castle’s garrison. Once the castle is yours, you can ask its defenders to accompany you."
    if name.startswith("Ghost of ") and row["site"] == "Sancre Tor":
        return f"{name[9:]} was one of four Blades trapped in Sancre Tor. Free their spirits to reach Tiber Septim’s armor."
    if title.startswith("Shivering:") and (
        "Vitharn" in row["site"] or name.startswith("Vitharn ")
    ):
        if name == "Vitharn Soldier":
            return "A test version of the soldiers who once defended Vitharn. The ruined settlement is now haunted by their ghosts."
        if name.startswith("Vitharn "):
            return "One of the spirits condemned to relive the fall of Vitharn. Watch the attack to learn how the city’s defenses failed."
        original = name.split("'")[0]
        return f"{original} died in the fall of Vitharn. A curse forces the city’s ghosts to repeat the last day of the siege."
    if name.startswith("Kurdan's "):
        return "One of three hunters who paid Kurdan to hunt people inside Fort Grief. The search for Aleron Loche leads to their hunting grounds."
    if name.startswith("Bleak Mine Guard"):
        return "Lord Drad employs these guards to keep the enslaved ogres at work in Bleak Mine and turn away intruders."
    if name.startswith("Blind Moth "):
        return "These monks gradually lose their sight from reading the Elder Scrolls. Their order guards the secrets of the Ancestor Moth temple."
    if name in ("Armor Apprentice", "Weapons Apprentice"):
        return f"One of two assistants to the Forgemaster, this apprentice makes {name.split()[0].lower()} for the Drothmeri Army in Sundercliff Watch."
    relic = {
        "Sir Caius": "Cuirass",
        "Sir Casimir": "Gauntlets",
        "Sir Juncan": "Boots",
        "Sir Henrik": "Shield",
        "Sir Ralvas": "Mace",
        "Sir Torolf": "Cuirass",
    }.get(name)
    if relic:
        return f"{name} once sought the {relic} of the Crusader. His spirit now waits beneath the Priory of the Nine."
    replacement = {
        "Amragor": "Laralthir",
        "Beem-Kiurz": "Marz",
        "Inius Colus": "Gruiand Garrana",
        "Kinther": "Ohtesse",
    }.get(name)
    if replacement:
        return f"{name} can replace {replacement} at the {row['site'].removeprefix('The ')} after the events of Knights of the Nine."
    return STORIES.get(name)


def short_role(row):
    name, job = row["name"], row["job"]
    where = row["site"].split(" · ")[0] or row["city"]
    if re.search(r"(?:\btest|Test|^zClothesTest)", where):
        return f"{name} is a development character associated with a test area."
    if name.startswith("Soul of "):
        return f"Peryite asks you to recover the soul of {name[8:]}, one of his followers stranded in Oblivion."
    if where and len(where) < 77 and where.lower() not in ("quest-dependent", "varies"):
        if where.casefold().startswith(
            (name.casefold() + "'s ", name.casefold() + "' ")
        ):
            where = row["city"] or where
        if "Merchant" in row["services"]:
            return f"{name} trades at {where}."
        if where.lower().startswith(("at ", "in ", "near ", "outside ", "on ")):
            return f"Look for {name} {where[0].lower() + where[1:]}."
        if (
            job
            and job not in ("Commoner", "Blade Class")
            and job.casefold() not in name.casefold()
            and len(job) < 24
        ):
            article = "an" if job[0].lower() in "aeiou" else "a"
            return f"{name} is {article} {job.lower()} in {where}."
        return f"Look for {name} in {where}."
    if row["quests"]:
        return f"{name} appears in “{row['quests'][0]['name']}”."
    return f"{name} appears in the Classic records as a {job.lower()}. No regular meeting place is listed."


def story(row, body, guide, by_title, page_hashes):
    candidates = [("Quest", q["name"]) for q in row["quests"]]
    training = next(
        (s[7:].split(" · ")[0] for s in row["services"] if s.startswith("Trains ")), ""
    )
    candidates.append(("Training", training))
    candidates.extend(("Place", s) for s in row["site"].split(" · "))
    candidates.extend(("Group", s.split(" · ")[0]) for s in row["affiliations"])
    lead = body.split("\n==")[0]
    for ns, link in re.findall(r"\[\[(Oblivion|Shivering|OB|SI):([^]|#]+)", lead):
        person = by_title.get(
            ("Oblivion:" if ns in ("Oblivion", "OB") else "Shivering:")
            + link.replace("_", " ")
        )
        if person and person != row["name"] and len(person) > 5:
            candidates.append(("Person", person))
    candidates.append(("City", row["city"].partition(",")[0]))
    cross = evidence(row, body, guide, candidates)
    base = variant(row)
    if not base:
        base = role_sentence(row, body) or short_role(row)
        # Related quests already appear directly below the biography. Use a
        # shared location or service here only when it adds something new.
        place = next(
            (
                h["value"]
                for h in cross
                if h["kind"] in ("City", "Place")
                and h["value"].casefold() not in base.casefold()
            ),
            "",
        )
        if (
            training
            and training.casefold() not in base.casefold()
            and "see Bugs" not in str(row["services"])
        ):
            base += f" Ask about training in {training}."
        elif "Sells spells" in row["services"] and "spell" not in base.lower():
            base += " You can buy spells here."
        elif "Repairs" in row["services"] and "repair" not in base.lower():
            base += " Bring damaged equipment here for repairs."
        elif "Rooms" in row["services"] and "rent" not in base.lower():
            base += " You can rent a bed here."
        elif (
            place
            and len(base) < 85
            and len(place) < 50
            and "was " not in base
            and not re.search(r"[,;()!?]|\bor\b", place)
        ):
            if place == row["city"].partition(",")[0]:
                base += f" Look for {row['name']} in {place}."
            elif "Merchant" in row["services"]:
                base += f" Visit {place} to trade."
    info = dict(
        id=row["id"],
        blurb=base,
        title=row["title"],
        rev=row["rev"],
        wikiHash=row["wikiHash"],
        matched=cross,
        prima=bool(row["mentions"]),
        pageHashes={str(n): page_hashes[str(n)] for n, _ in row["mentions"]},
    )
    info["checksum"] = digest(info)
    return info
