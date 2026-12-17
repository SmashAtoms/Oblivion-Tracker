"""Editorial overrides for independent journals and decisions shared between articles."""

HALL_CITIES = (
    "Anvil",
    "Bravil",
    "Bruma",
    "Cheydinhal",
    "Chorrol",
    "Leyawiin",
    "Skingrad",
)
DIRECTIONS = {
    "Fighters Guild": (
        "In the center of town, between the Mages Guild and Heinrich Oaken-Hull’s house.",
        "On the main island’s east side, between the castle bridge and the general store.",
        "In northern Bruma, beside the Mages Guild and Honmund’s house.",
        "In the southwest quarter, between the Mages Guild and Magrum gra-Orum’s house.",
        "On the north side of town, between the Mages Guild and Rimalus Bruiant’s house.",
        "Head west to the row of buildings by Southern Books and the Blackwood Company Hall.",
        "In the northern district, beside the Mages Guild and opposite the West Weald Inn.",
    ),
    "Mages Guild": (
        "From the main gate, cross the courtyard toward the Fighters Guild and the Abandoned House.",
        "On the west side of town, near the north end of the southernmost bridge.",
        "At the north end of town, facing the row of houses near the Fighters Guild.",
        "On the west side of the city, right beside the Fighters Guild.",
        "Look between Arborwatch and the Fighters Guild in the northern quarter.",
        "On the west side of town, near Southern Books and the Blackwood Company Hall.",
        "In northern Skingrad, across from Colovian Traders and next to the Fighters Guild.",
    ),
}
# Chapter references for the route shown in the journal. Some pages cover two contracts.
RANGES = {
    "FGC07Heirloom": (141, 141),
    "DarkVamp": (191, 191),
    "Dark03AccidentsFIN": (188, 189),
    "Dark04ExecutionFIN": (189, 190),
}
# Quick step numbers are one-based. Journal keys are the original Classic stage numbers.
ROUTES = {
    "MQ04": ([[10], [10], [10, 20], [20, 25], [30, 50]], [1, 1, 2, 3, 4]),
    "FGC02Protect": ([[10], [20], [20], [30], [100]], [1, 1, 2, 2, 3]),
}
FEATURES = {
    "MQ04": dict(
        objective="Bring Martin back from Kvatch, protect the priory and find a safe home for the Emperor’s heir.",
        giver="Begins after Find the Heir with Brother Martin",
        reward="Blades membership and an Akaviri Katana if you accept Jauffre’s offer",
        parts=[
            (
                "The attack outside Weynon Priory",
                "Bring Martin directly to Weynon Priory. Let Eronor reach you and explain the attack before you intervene. Acting too early can count as assault. Three Mythic Dawn agents are outside. Help Brother Piner and keep Martin safe.",
            ),
            (
                "Jauffre in the chapel",
                "Go straight into the chapel after the courtyard is clear. Jauffre is facing two more agents inside. Help him finish the fight, then speak with him before leaving the chapel.",
            ),
            (
                "The missing amulet",
                "Follow Jauffre into Weynon House and check the hidden room. The Amulet of Kings is gone. Speak with him about protecting Martin so that both men are ready to leave with you.",
            ),
            (
                "Cloud Ruler Temple",
                "Escort both men to the fortress northwest of Bruma. Follow Martin through the gate and wait for the Blades to welcome him. After his address, talk to Martin about the amulet and speak to Jauffre to begin The Path of Dawn.",
            ),
            (
                "Joining the Blades · Optional",
                "Jauffre offers you a place in the order. Accept for an Akaviri Katana and access to the temple’s beds, books and equipment. You can continue the main quest either way.",
            ),
        ],
        notes=[
            "Membership also opens up the quarters at Weynon Priory.",
            "You can ask to join later if Jauffre is alive and his disposition is at least 40. Decide before Defense of Bruma if you want to avoid losing the opportunity.",
        ],
        cues=[
            "Martin",
            "Eronor",
            "Jauffre",
            "Cloud Ruler Temple",
            "Blades",
            "Akaviri Katana",
            "chapel",
        ],
    ),
    "FGC02Protect": dict(
        objective="Guard an Anvil merchant’s shop overnight and put an end to a series of break-ins.",
        giver="Azzan at the Anvil Fighters Guild",
        loc="Lelles' Quality Merchandise, Anvil harbor · The Flowing Bowl",
        reward="Level-dependent gold from Norbert Lelles and a possible promotion to Journeyman",
        parts=[
            (
                "The contract and the docks",
                "Ask Azzan for work at the Anvil Fighters Guild. Leave the city walls through the dock gate and visit Lelles’ Quality Merchandise. Ask Norbert Lelles about the break-ins. He gives you permission to stay and spends the night at The Flowing Bowl next door.",
            ),
            (
                "The night watch",
                "Stay inside the shop and watch the front entrance from about 11 p.m. Aenvir, Dranas Lerano and Storn the Burly arrive together. Use the stairs to keep them from surrounding you, or draw the fight into the street where guards can help.",
            ),
            (
                "Payment at The Flowing Bowl",
                "Once all three are defeated, report to Norbert Lelles at the inn. He recognizes his former employees and pays you. If you waited until morning, check the shop for him first.",
            ),
            (
                "What comes next",
                "If The Desolate Mine is outstanding, see Burz gro-Khash at the Cheydinhal Fighters Guild. If both assignments are finished, ask Azzan for advancement. Your next duty is Unfinished Business with Vilena Donton and Modryn Oreyn in Chorrol.",
            ),
        ],
        notes=[
            "Boots of the Eel are behind the door in the second bedroom from the right on the top floor. Check ownership before taking them.",
            "Taking the former employees’ keys does not stop the break-in.",
            "UESP puts the usual arrival before 1 a.m. Prima allows until 4 a.m. Stay in the shop if nobody arrives at midnight.",
        ],
        cues=["Lelles", "Anvil", "Azzan", "Flowing Bowl", "stairs", "Burz gro-Khash"],
    ),
}


# A separate short journal can point into a longer UESP article. Keep its own reward and finish.
def route(objective, giver, loc, reward, steps, tip):
    return dict(
        objective=objective,
        giver=giver,
        loc=loc,
        reward=reward,
        fame="",
        quick=steps.split("|"),
        notes=[tip],
    )


AUX = {
    "FGC03Flagon": route(
        "Recover Newheim’s family keepsake during Den of Thieves.",
        "Newheim the Portly",
        "Anvil · Hrota Cave",
        "Three bottles of Newheim's Special Brew",
        "Ask Newheim the Portly about the thefts.|Accept his extra request for the flagon.|Find Newheim’s Heirloom on a table in the eastern part of Hrota Cave.|Bring it back to Newheim in Anvil.",
        "Pick up the flagon while you are in Hrota Cave with Maglir. Azzan handles the guild payment separately.",
    ),
    "FGD00JoinFG": route(
        "Join the Fighters Guild and gain access to contracts.",
        "Azzan, Burz gro-Khash or Vilena Donton",
        "Anvil Fighters Guild · Cheydinhal Fighters Guild · Chorrol Fighters Guild",
        "Membership at Associate rank",
        "Visit a recruiting hall in Anvil, Cheydinhal or Chorrol.|Ask the local leader about joining the Fighters Guild.|Accept the charter and ask about contracts.",
        "Azzan offers A Rat Problem. Burz gro-Khash offers The Desolate Mine. Both contracts count toward advancement.",
    ),
    "FG00Expulsion": route(
        "Regain your place after breaking guild rules.",
        "Automatic after a guild offense",
        "Chorrol Fighters Guild",
        "Membership restored for the first two offenses",
        "Speak with Vilena Donton in Chorrol.|For a first offense collect 20 Bear Pelts. For a second collect 20 Minotaur Horns.|Bring the requested goods back to Vilena Donton.",
        "A third expulsion is permanent. Buying the supplies is an alternative to collecting them yourself.",
    ),
    "TGDirections": route(
        "Locate the fences who buy stolen goods for the Thieves Guild.",
        "Beggars in guild cities",
        "Bruma · Leyawiin · Bravil · Anvil · Imperial City",
        "Directions to available fences",
        "Ask a beggar where to find a fence.|Check the journal for the contact and city you were given.|Visit a fence available at your current rank.",
        "These entries are alternative directions. You do not have to visit every fence for one sale.",
    ),
    "TGStolenGoods": route(
        "Sell stolen goods to unlock the next special job.",
        "Armand Christophe",
        "Guild fences across Cyrodiil",
        "Access to additional Thieves Guild contracts",
        "Complete May the Best Thief Win.|Sell stolen goods to a guild fence such as Ongar in Bruma.|Check the cumulative total in your journal.|Return to your doyen when you reach each target.|Continue until the final job opens at 1,000 gold fenced.",
        "Only the price actually paid by a fence counts. Selling extra early carries over to later targets.",
    ),
    "TG04BloodPrice": route(
        "Settle the penalty for a death during a guild assignment.",
        "Triggered by a breach of contract",
        "Armand Christophe in the Imperial City or S'krivva in Bravil",
        "Permission to continue guild work",
        "Check the current contract for a blood price.|Speak with a doyen about the penalty.|Pay the amount requested and resume your assignment.",
        "This fine is separate from a city bounty. Check the terms of each contract before starting.",
    ),
    "ArenaDialogue": route(
        "Rise through the Blue Team ranks to challenge the Grand Champion.",
        "Owyn in the Arena Bloodworks",
        "Imperial City Arena",
        "Gold per match, rank promotions and the Raiment of Valor",
        "Ask Owyn to join the Blue Team.|Choose a raiment and wear it for ranked bouts.|Ask Owyn for a match during opening hours and enter the arena.|Win, return for payment and repeat through Champion rank.|Speak to Ysabel Andronicus to challenge Agronak gro-Malog.|Win the championship, take the champion’s raiment and return to Ysabel Andronicus.",
        "Complete Origin of the Gray Prince before the final fight if you want Agronak’s training. Later exhibition matches are optional.",
    ),
    "SE11a": route(
        "Help the dissident Apostles in the Howling Halls while searching for Ciirta’s eye.",
        "Ra'kheran during Symbols of Office",
        "The Howling Halls",
        "Ciirta's Eye for the staff",
        "Enter the Howling Halls wearing Apostle robes.|Speak with Ra'kheran and hear his proposal.|Supply the three Apostle Daggers if siding with him, or confront Ciirta directly.|Take Ciirta’s eye and continue Symbols of Office.",
        "The branch at Milchar belongs to the parent quest. This journal covers the Howling Halls portion.",
    ),
    "MG05A": route(
        "Follow Earana’s instructions to learn the spell hidden at Cloud Top.",
        "Earana in Chorrol",
        "Chorrol · Cloud Top",
        "Finger of the Mountain spell",
        "Let Earana study Fingers of the Mountain.|Wait a day and collect her notes.|Bring a Welkynd Stone and a shock spell to Cloud Top.|Cast shock at the pillar and survive the discharge.",
        "Save before touching the pillar. The return shock can be fatal. This spell is optional for the guild recommendation.",
    ),
    "TG00FindThievesGuild": route(
        "Learn where the Thieves Guild holds its initiation.",
        "A friendly beggar or a guild invitation",
        "Garden of Dareloth, Imperial City Waterfront",
        "A chance to join the guild",
        "Read a Gray Fox wanted poster and ask a friendly beggar about him, or receive an invitation.|Go to the Garden of Dareloth on the Waterfront at midnight.|Speak to Armand Christophe to enter the contest.",
        "The invitation gets you to the meeting. May the Best Thief Win decides membership.",
    ),
}

AUX["HouseBruma"] = route(
    "Buy the house in eastern Bruma and arrange its furnishings.",
    "Countess Narina Carvain",
    "Castle Bruma · Novaroma",
    "Bruma house and key",
    "Ask Countess Narina Carvain about property.|Pay 10,000 gold and visit your house near the main gate.|Buy furnishings from Suurootan at Novaroma to complete the upgrades.",
    "Plan for nine upgrades in addition to the initial purchase.",
)
AUX["HouseChorrol"] = route(
    "Purchase and furnish Arborwatch in Chorrol.",
    "Countess Arriana Valga",
    "Castle Chorrol · Arborwatch",
    "Arborwatch and its key",
    "Reach 12 Fame and raise Countess Arriana Valga’s disposition to 70.|Buy Arborwatch for 20,000 gold.|Visit the house near the Great Oak.|Buy furnishings from Seed-Neeus at Northern Goods and Trade.",
    "Budget separately for the eleven furnishing packages.",
)
for i, ed in enumerate(("DarkExile", "DarkExile2", "DarkExile3"), 1):
    AUX[ed] = route(
        "Face the consequences of breaking the Five Tenets.",
        "Automatic after a Brotherhood offense",
        "Your next sleeping place",
        "Readmission" if i < 3 else "Permanent expulsion",
        "Check your journal after breaking a tenet.|Sleep to face the Wrath of Sithis.|Defeat the spirit and check your membership status.",
        [
            "This encounter happens in your sleep. Rest when you are ready for it.",
            "The second encounter is harder. One more offense ends your membership.",
            "This is the third offense. Defeating the spirit will not restore membership.",
        ][i - 1],
    )


def handoff(ed, title):
    order = int(ed[4:6])
    if order == 10:
        return route(
            "Collect your first orders as a Silencer.",
            "Lucien Lachance",
            "Hero Hill",
            "Access to Affairs of a Wizard",
            "Go to Hero Hill.|Find the hollow rock and collect your orders.|Read the orders to start Affairs of a Wizard.",
            "Future assignments and payments come from dead drops. Read each note for the next location.",
        )
    npc = "Vicente Valtieri" if order < 5 else "Ocheeva"
    next_name = title.split(":")[1]
    return route(
        f"Report to {npc} to receive your next assignment.",
        npc,
        "Dark Brotherhood Sanctuary, Cheydinhal",
        next_name,
        f"Return to the Dark Brotherhood Sanctuary in Cheydinhal.|Speak to {npc} and "
        + (
            "read Lucien Lachance’s sealed orders."
            if order == 9
            else "ask for the next contract."
        ),
        f"This entry ends at the handoff. Follow {next_name} for the assignment and its rewards.",
    )


def special(ed, title):
    if ed == "Dark05AssassinatedFIN":
        return route(
            "Change contacts after completing The Assassinated Man.",
            "Vicente Valtieri",
            "Cheydinhal Sanctuary",
            "Assignments from Ocheeva",
            "Return to the sanctuary after The Assassinated Man.|Speak with Vicente Valtieri about your advancement.|Ask Ocheeva for your next assignment.",
            "Your journal may still name Vicente. Ocheeva gives you The Lonely Wanderer.",
        )
    if ed == "MQ11":
        return dict(
            fame="Usually +1 per city gate closed and +1 for securing troops. Kvatch has its own conditions."
        )
    if ed == "SE14":
        return dict(
            reward="Sheogorath’s regalia, Manipulate Weather and Sheogorath’s Protection"
        )
    if ed.endswith("FIN"):
        return handoff(ed, title)
    return AUX.get(ed, FEATURES.get(ed, {}))


# Practical side objectives, choices and timing to keep separate from completion.
TIPS = {
    "DABoethia": "Leave room in your pack before you enter the tournament. Collect what you want from the opponents before you leave the arena.",
    "DLC06ThievesDen": "Use the entrance to Smuggler’s Cave below Anvil Castle. The upgrades come after you have cleared the cove.",
    "DLCBattlehornCastle": "Keep the purchase list for Nilphas Omellian handy. Lifting the siege gives you the castle, while furnishing it takes more gold.",
    "DLCDeepscorn": "Buy the seven furnishings from Rowley Eardwulf at the Wawnet Inn. Check which upgrades you already have before making another trip.",
    "DLCFrostcragSpire": "Budget for Magetallow Candles if you plan to use the altars. Visit the Mystic Emporium in the Imperial City.",
    "DLCHorseArmor": "If you arrive without a horse, Snak gra-Bura can give you the Old Nag with steel barding. Decide before turning in your voucher.",
    "DLCOrrery": "Keep the note from Camp Ales. It points to the other shipments. Return to the Orrery after repairs to claim a power.",
    "Dark13Justice": "Prepare for the underwater passages in the Flooded Mine. The next orders are outside Fort Redman.",
    "Dark15Coldest": "Look for the wolf as well as the man on the mountain. Check the orders for your next drop before heading back down.",
    "Dark16Kiss": "Stay in Bravil after dealing with Ungolim. The next conversation changes how you should handle the dead drops.",
    "FGC01Rats": "Keep Arvena Thelas’s rats alive. Your decision about Quill-Weave at the end determines which skill you can raise.",
    "FGC03Thieves": "Ask Newheim the Portly about his heirloom before visiting Hrota Cave. Return the flagon to him for a separate payment.",
    "FGC04Scholar": "Stay with Elante of Alinor until she reaches the shrine. Her copy of 2920, Morning Star (v1) raises Blade. Collect your contract pay separately from Azzan.",
    "FGC05Stone": "Cirroc gives you three Strong Potions of Healing. Return to Azzan afterwards for the guild payment.",
    "FGC07Heirloom": "Pay Biene Amelion 1,000 gold to settle the debt yourself if you want to keep the heirlooms from Amelion Tomb.",
    "FGD02DandD": "Bring five portions of Ectoplasm to Margarte. Gathering them in advance saves a trip out of Leyawiin.",
    "FGD04Defector": "Bring ten portions of Imp Gall to Aryarie. Check in with both Aryarie and Modryn Oreyn for separate rewards.",
    "FGD07Kidnap": "Ajum-Kajin must reach Modryn Oreyn alive. Check your target carefully in Glademist Cave.",
    "HouseServant": "Buy the servants’ quarters for Rosethorn Hall first. Keep another 150 gold for Eyja at Colovian Traders.",
    "MG02Alter": "The Ring of Burden is exceptionally heavy. Check your carrying capacity and get the Buoyancy spell from Deetsan before entering the well.",
    "MG04Restore": "Ask Carahil about the rogue mage before leaving for Brina Cross Inn. Her frost protection can help on the Gold Road.",
    "MG05Fingers": "You can pursue Fingers of the Mountain, Part II separately. Bring a Welkynd Stone to Cloud Top if you want the spell.",
    "MG10Vahtacen": "Check the scroll chest before leaving the ruins for supplies. Save before testing the sequence at the pillar.",
    "MG19Alchemy": "Put a single compatible ingredient in the enchanted chest. Collect the copies a day later. The service is available once a week.",
    "ND06": "Kellen’s curse is the reason you cannot lift the gauntlets. Speak to both Kellen and Areldur before returning to the chapel altar.",
    "ND07": "Collect the Greaves of the Crusader from Lathon. Reaching Underpall Cave ends this entry. Recovering the sword continues in the next quest.",
    "SE03": "Count the three Focus Crystals as you go. Speak with Kiliban Nyrandil after activating the Resonator of Judgment.",
    "SE40": "Look for both men in Bliss. Once Uungor agrees to trade beds, return to Amiable Fanriene to finish the quest.",
    "SE42": "Save Calipers and Tongs as you travel. Bring fifty of each to Tove the Unrestful in Bliss and speak to him again after the last delivery.",
    "SQ04": "Search the third level of Bramblepoint Cave for the notes. Lithnilian gives you a selection of potions at the Imperial Bridge Inn.",
    "SQ05": "Check the far end of Moss Rock Cavern for Raelynn. Report to Malene at the inn to collect your gold.",
}
for ed in ("MGExpulsion01", "MGExpulsion02"):
    TIPS[ed] = (
        "For theft, bring 20 Dragon’s Tongues and 20 Redwort Flowers. For murder, bring 20 Daedra Hearts and 20 portions of Vampire Dust. Return them to Raminus Polus."
    )

# Short readings pairing the Classic objective with practical details from the indicated chapter.
FIELD = {
    "FGC01Rats": "Arvena Thelas wants her rats protected. Clear the cellar, hunt with Pinarus Inventius and come back to check for a second attack. Watch the back of the house in the evening. Tell Arvena about Quill-Weave for Speechcraft, or keep the secret and visit Quill-Weave for Acrobatics.",
    "FGC03Thieves": "Take Maglir to see Newheim the Portly. He can point you to Hrota Cave and add a request of his own. Check the pit in the last large room before leaving. Return to Azzan for the contract and Newheim for the family keepsake.",
    "FGC04Scholar": "Meet Elante of Alinor in Brittlerock Cave. Move ahead of her when you can to clear the path, then wait for her to reach the shrine. Speak to her there before returning to Azzan.",
    "FGC05Stone": "Start with Cirroc at the chapel in Bruma. Follow the trail east and talk to the surviving thief. The search leads to Sedor. Take the stone back to the chapel, then finish the guild contract in Anvil.",
    "FGC06Courier": "Meet Rienna just inside Desolate Mine and make the three deliveries. Stay close to the group as it moves through the mine. Your pay depends on who makes it out, so check the survivors before reporting to Burz gro-Khash.",
    "FGC07Heirloom": "Meet Biene Amelion at Water’s Edge before heading for Amelion Tomb. The 1,000 gold payment lets you bypass the tomb or search it later. If you choose the recovery route, look for both pieces in the Sarcophagus Chamber. Report to Burz gro-Khash after settling the debt.",
    "FGC08Prison": "In Bravil, ask about the fugitives to mark Bloodmayne Cave northwest of the city. Check the passages beyond the first chamber and wait for the journal to confirm the last fugitive before returning to Cheydinhal.",
    "FGC09Ogres": "Ask Lord Rugdumph about his daughter at the estate. Search east of the house, clear the area around Lady Rogbut and speak to her so she follows you home. Collect her father’s reward before reporting to the guild.",
    "FGC10Swamp": "Speak to Drarana Thelis at Harlun’s Watch. Investigate the lights near Swampy Cave and go inside to look for the missing villagers. Find evidence of their fate as well as clearing the trolls, then return to the settlement before the guild hall.",
    "FGD01Default": "Find Maglir at the West Weald Inn in Skingrad. Recover Brenus Astis’s journal from Fallen Rock Cave. Decide who should get credit before reporting back to Modryn Oreyn. Maglir will remember your answer.",
    "FGD02DandD": "At Five Claws Lodge, hear both the publican and the guild members out. Find Margarte in Leyawiin and bring her five portions of Ectoplasm. Tell the men about their new work, then report to Chorrol.",
    "FGD03Viranus": "Pick up Viranus Donton in Chorrol and travel to Nonwyll Cavern. Locate Galtus Previa and check the nearby evidence. Speak with Modryn Oreyn about what you found on your return.",
    "FGD04Defector": "Find Maglir in Bravil. If he refuses to explain the contract, check back with Modryn Oreyn. Visit Aryarie at the Mages Guild and deliver the Imp Gall directly to her before returning to Chorrol.",
    "FGD05Oreyn": "Meet Modryn Oreyn in Leyawiin. Search Arpenia together and let him lead you on to Atatar. Take Azani Blackheart’s ring as evidence and hand it to Modryn. Check for Sinweaver before leaving.",
    "FGD06DeadViranus": "Search Forsaken Mine for the missing party. Keep going until you find Viranus Donton and collect his journal. Give it to Modryn Oreyn in Chorrol, then pick up the outstanding branch contracts.",
    "FGD07Kidnap": "Meet Modryn Oreyn at his house in Chorrol. Go to Glademist Cave, take Ajum-Kajin back to the house and ask him to sit. Get the answers you can and speak to Modryn again after the questioning ends.",
    "FGD08Infiltration": "Join the Blackwood Company in Leyawiin and attend the briefing. After the expedition, visit Water’s Edge in person. Speak with Marcel Amelion to learn what happened before going back to Modryn Oreyn.",
    "FGD09Hist": "Follow the keys through the Blackwood Company Hall to the basement. Find both Loose Pipes near the furnace and activate each sap pump. Report the outcome to Modryn Oreyn, then see Vilena Donton and return to Modryn.",
    "MG00Join": "Start at any of the seven city halls. Ask each chapter head about a recommendation, including the one where you joined. Visit Raminus Polus at the Arcane University once all seven are in.",
    "MG01Destruct": "Ask the Skingrad guild members where Erthor went. At Bleak Flats Cave, clear every Deranged Zombie before speaking with him. Confirm his return with Adrienne Berene for the recommendation.",
    "MG02Alter": "Speak with Deetsan when Falcar is out of earshot. Get the well key and Buoyancy, then collect the ring from Vidkun. Return to Deetsan and search Falcar’s quarters for evidence before speaking to her again.",
    "MG03Illusion": "Persuade Varon Vamori to explain what happened to Ardaline’s staff. Update Kud-Ei and travel to the buyer’s home in the Imperial City. You can buy the staff back or ask his wife for help. Return the staff to Kud-Ei.",
    "MG04Restore": "Ask Carahil about the rogue mage, then talk to Arielle Jurard at Brina Cross Inn. Rent a room as a traveling merchant and wait there for the private briefing. Leave on foot along the Gold Road and return to Carahil after the ambush.",
    "MG05Fingers": "Hear both Teekeeus and Earana out before visiting Cloud Top. Take the book from the charred body. Giving it to Teekeeus secures the recommendation directly. If Earana gets it first, recover it for Teekeeus after she has read it.",
    "MG06Bruma": "Ask about J’skar at the guild hall. Help Volanaro with his prank and meet him in the living quarters at 10 p.m., or reveal J’skar yourself with Dispel. Tell Jeanne Frasoric you found him.",
    "MG07Leyawiin": "Speak to Dagail and Agata, then question the guild members about the missing amulet. Follow the lead to Fort Blueblood and check the tomb for a replacement. Resolve the confrontation on the way out and ask Dagail about the Seer’s Stone.",
    "MG08MagesStaff": "Enter Wellspring Cave and follow the passage to the island. Retrieve the wood and report back to Raminus Polus. Tell Delmar which effect you want. Return a day later to collect your staff and request advancement.",
    "MG09Motives": "Ask for Count Hassildor at Castle Skingrad. Follow Mercator Hosidus’s instructions for the meeting outside town and stay to hear the Count’s explanation. Go back to Raminus Polus with the news.",
    "MG10Vahtacen": "Read the four inscriptions and consult Denel. The pillar requires Fire Damage, Frost Damage, Damage Magicka and Fortify Magicka in that order. Check the nearby scrolls before buying supplies. Bring the Ancient Elven Helm back to Irlav Jarol.",
    "MG11NecroMoon": "Consult Tar-Meena and follow the university leads to Dark Fissure. Watch the altar at night for the column of light. Observe the ritual or investigate the altar yourself, then report to Raminus Polus.",
    "MG12Gate": "Find Fithragaer inside Nenyond Twyll and press on through the ruins. Locate Mucianus Allias to confirm his fate. Report to Hannibal Traven and speak to Raminus Polus about advancement.",
    "MG13Information": "Count Hassildor wants the vampires and the hunters out of Skingrad. If you clear Bloodcrust Cavern yourself, save some Vampire Dust as evidence for Eridor. If you send the hunters in, check for survivors. Collect the Count’s information before returning to Traven.",
    "MG14Plot": "Search the ruined Bruma Mages Guild and continue upstairs. Wait for J’skar to appear and listen to his account. Report to Traven, then see Raminus Polus for your promotion and Wizard’s Fury.",
    "MG15Helm": "Find Irlav Jarol in Fort Teleman and recover the Bloodworm Helm. Return the helm to Traven. The Necromancer’s Amulet is a separate assignment and both recoveries count toward advancement.",
    "MG16Amulet": "Follow the passage through Fort Ontus to Caranya. Resolve the confrontation and collect the amulet. Expect the return trip to be hostile. Deliver the amulet to Traven and check whether the Bloodworm Helm is still outstanding.",
    "MG17Ambush": "Join the battlemages outside Silorn and agree on positions. Watch for Falcar as the necromancers emerge. If he escapes, follow him into the ruins. Take the Colossal Black Soul Gem back to Traven.",
    "MG18KingofWorms": "Pick up the filled Colossal Black Soul Gem after Traven’s sacrifice and keep it with you. Enter Echo Cave and find Mannimarco in the final chamber. Look for the Staff of Worms before returning to the university.",
    "MG19Alchemy": "After Confront the King, ask Julienne Fanis about the enchanted chest in the Arch-Mage’s quarters. Place one ingredient inside, wait a day and return for the additional portions. Avoid leaving other possessions in the chest.",
    "DarkVamp": "Speak to Vicente Valtieri about the Dark Gift and sleep once to contract the disease. Cure it during the following three days if you change your mind. Otherwise sleep after that period to complete the transformation.",
}
TIPS["FGC03Flagon"] = (
    "Both sources point to the pit in the last large room. UESP describes a table. Prima places the flagon on a barrel at the northeast edge. Check both before leaving Hrota Cave."
)
TIPS["MG19Alchemy"] = (
    "Collect the copies promptly. The chest resets and can take the original ingredient with it. You can use the service once a week."
)

# Per-step reading pointers, including alternatives. A missing stage means the
# objective has no individual log. These pointers never write completion state.
STAGES = {
    "MQ01": [10, None, None, 84],
    "MQ02": [[20, 40], 50],
    "MQ03": [[10, 20], 30, 40, 45, 50],
    "MQ05": [10, 20, 35, 40, [45, 50], [75, 90], [91, 93]],
    "MQ06": [[10, 20], [50, 60], 70],
    "MQ07": [[20, 25], [30, 31], 80, 90],
    "MQ08": [10, 15, 20, 30],
    "MQ09": [[10, 20], [30, 50], [51, 53], None, [80, 90]],
    "MQ10": [10, 20, 30, 35, [38, 50], 55, 60],
    "MQ11": [10, 10, None, 95],
    "MQ12": [10, 20, 30, 30, 40],
    "MQ13": [10, 20, 30, 39, 40],
    "MQ14": [10, 20, 30, 50, 60],
    "MQ15": [[15, 20], [40, 45], [54, 70], 80, 90, 95],
    "MQ16": [10, 20, 30, 40, 80],
    "MQDragonArmor": [10, 20, 20, 30],
    "FGC01Rats": [10, 20, 30, [50, 55], [60, 65], [70, 80], [100, 105]],
    "FGC03Thieves": [10, 10, 24, 30, 100],
    "FGC03Flagon": [22, 22, 33, 95],
    "FGC04Scholar": [10, 20, [30, 40], 100],
    "FGC05Stone": [10, 20, 30, 30, 40, 50, 100],
    "FGC06Courier": [10, 10, 20, 30, 40, [100, 110]],
    "FGC07Heirloom": [10, 20, [40, 50], 100],
    "FGC08Prison": [10, [20, 30], 90, 100],
    "FGC09Ogres": [10, 20, 30, 40, 100],
    "FGC10Swamp": [10, 20, 30, [35, 40], 50, 100],
    "FGD01Default": [[10, 20], 40, 50, 60, [100, 105]],
    "FGD02DandD": [10, [30, 50], 70, 75, 80, 100],
    "FGD03Viranus": [10, 30, 70, 100],
    "FGD04Defector": [10, 30, 50, [60, 100]],
    "FGD05Oreyn": [10, [20, 40], 50, 100],
    "FGD06DeadViranus": [10, 10, 20, 30, 100],
    "FGD07Kidnap": [10, 10, 20, 30, 40, [60, 80], 100],
    "FGD08Infiltration": [10, 20, [40, 50], 80, 100],
    "FGD09Hist": [10, None, None, [20, 25], 40, 50, 90, 100],
    "MG00Join": [50, 90, 100],
    "MG01Destruct": [10, 15, 70, 100],
    "MG02Alter": [10, 20, 30, [80, 90], 100],
    "MG03Illusion": [10, 20, 30, 40, [60, 90], 100],
    "MG04Restore": [10, [20, 35], 50, 100],
    "MG05Fingers": [5, 15, 20, 30, 30, 100, 200, [100, 200], None],
    "MG05A": [5, 40, 40, 100],
    "MG06Bruma": [10, [40, 50], 100],
    "MG07Leyawiin": [10, 20, 30, 40, [50, 60], 100],
    "MG08MagesStaff": [10, 20, 22, 25, [30, 40], 50, 100, 100],
    "MG09Motives": [10, 20, 30, 30, 40, 100],
    "MG10Vahtacen": [[10, 20], [30, 40], 50, [60, 100]],
    "MG11NecroMoon": [10, 20, 30, 40, 45, 50, 50, 60, 60, 60, 100],
    "MG12Gate": [20, 30, 50, 100, 100],
    "MG13Information": [
        10,
        10,
        20,
        None,
        30,
        40,
        None,
        20,
        None,
        30,
        None,
        30,
        40,
        None,
        20,
        40,
        30,
        60,
        100,
    ],
    "MG14Plot": [10, 20, [30, 50], 60, 100],
    "MG15Helm": [10, [20, 30], 100],
    "MG16Amulet": [10, [20, 30], 100],
    "MG17Ambush": [10, 20, 20, None, 90, 100],
    "MG18KingofWorms": [10, 20, 20, 30, 100],
    "MG19Alchemy": [10, 100, 100],
    "MGExpulsion01": [[10, 30], 100],
    "MGExpulsion02": [[10, 30], 100],
}
# Section numbers for authored readings, in UESP checklist order.
CHAPTERS = {
    "MQ01": [1, 1, 2, 2],
    "MQ02": [1, 2],
    "MQ03": [1, 1, 1, 2, 2],
    "MQ05": [1, 1, 1, 1, 1, 2, 2],
    "MQ06": [1, 2, 2],
    "MQ07": [1, 1, 2, 2],
    "MQ08": [1, 1, 1, 2],
    "MQ09": [1, 1, 1, 1, 2],
    "MQ10": [1, 1, 1, 1, 2, 2, 2],
    "MQ11": [1, 1, 1, 2],
    "MQ12": [1, 1, 1, 2, 2],
    "MQ13": [1, 1, 1, 2, 2],
    "MQ14": [1, 1, 2, 2, 2],
    "MQ15": [1, 1, 2, 2, 2, 2],
    "MQ16": [1, 1, 2, 2, 2],
    "MQDragonArmor": [1, 1, 2, 2],
    "MG05Fingers": [1, 2, 2, 2, 2, 3, 4, 5, 6],
}
