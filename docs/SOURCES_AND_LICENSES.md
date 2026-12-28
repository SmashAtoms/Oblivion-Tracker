# Sources and local use

## RC Windows distribution

The owner-requested 3.3.0-rc.1 Windows download bundles the curated community
guide supplements and selected public screenshots. The earlier local-only
artwork notes below describe their provenance; the current release contents
and setup requirements are in RC1_DOWNLOAD.md. Individual wiki/article
references and checksums remain in each guide. ARTWORK_MANIFEST.json lists
every bundled starter image and its SHA-256. Game imagery remains copyrighted
by its respective owners. Source credit does not transfer ownership or grant
rights beyond the applicable source terms. The app is unofficial and is not
endorsed by Bethesda, UESP, Steam, or the Elder Scrolls Wiki.

Game archives, extracted catalog databases, private PDF caches, journal data,
saves, custom user imagery and credentials remain excluded from distribution.

This is an unofficial local companion. The Elder Scrolls IV: Oblivion and its game content belong to their respective rights holders. Your installed classic Steam files are the source for local records and stage text. Never distribute the private database, game text, parity exports, screenshots containing private notes, game files or user imagery with the source.

The format review used [TES4 definitions in xEdit](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsTES4.pas). The independent reader uses [Mutagen](https://github.com/Mutagen-Modding/Mutagen) Oblivion 0.55.0 through NuGet. [Remastered path information](https://github.com/Nexus-Mods/game-oblivionremastered) informs detection only. No xEdit executable was run.

Reference links include [UESP Quests](https://en.uesp.net/wiki/Oblivion:Quests), [People](https://en.uesp.net/wiki/Oblivion:People), [Weapons](https://en.uesp.net/wiki/Oblivion:Weapons), [Armor](https://en.uesp.net/wiki/Oblivion:Armor), [Maps](https://en.uesp.net/wiki/Oblivion:Maps) and [Wallpapers](https://en.uesp.net/wiki/General:Wallpapers#Oblivion). Atlas opens these links in the browser. This source tree excludes game files, PDF extracts and third-party images.

## Field guide references

The field guide uses selected facts reviewed on [UESP Places](https://en.uesp.net/w/index.php?title=Oblivion:Places&oldid=3329591), [Roads](https://en.uesp.net/w/index.php?title=Oblivion:Roads&oldid=3363274) and [Amelion Tomb](https://en.uesp.net/w/index.php?title=Oblivion:Amelion_Tomb&oldid=3411822). Credit goes to UESP contributors. The adapted reference index and cues are available under [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). See [UESP ownership](https://en.uesp.net/wiki/UESPWiki:Copyright_and_Ownership) for game and image rights. The entries in wiki.py group selected place names by size, encounter types and quest associations. The tomb hints are condensed and paired with local placed references. The road presets approximate named routes using the local network. [The UESP interactive map](https://gamemap.uesp.net/ob/) informed navigation.

The host can display the supplied upper-level Amelion map when its SHA-256 matches. That file stays in private local storage, outside the download. Other plans use the installed game’s navigation records. No live site scraping or external map tiles are required. Local guide pages and extracted notes appear only when the user supplies the matching PDF. Do not distribute the private field-guide cache.

The decorative skyline and compass are original SVG components. Fonts are served locally from Fontsource packages for Cinzel, Lora and Source Sans 3. Dependency notices are in THIRD_PARTY.md and the installed packages. The source archive excludes runtime data and third-party binaries.

## Local guide update

Quest articles take inspiration from the GOTY Prima Official Guide and UESP’s [Deliver the Amulet](https://en.uesp.net/wiki/Oblivion:Deliver_the_Amulet). The reading index contains page references and short locally authored cues. The PDF, scans and game assets stay outside the code archive. The interactive map reads textures from each player's installed BSA files. [MapGenie](https://mapgenie.io/oblivion/maps/cyrodiil) was a design reference for the desired controls. No third-party map tiles or marker sets are used.

The reader uses pypdfium2 5.13.0. Its package includes license files and upstream PDFium notices in the distribution's licenses directory. The local texture reader uses the [TES4 BSA format](https://docs.rs/ba2/latest/ba2/tes4/index.html).

## Optional local art

The [classic Steam gallery](https://store.steampowered.com/app/22330/) supplies the forest, chapel, town, inn, ruins and desk scenes. The [Remastered Steam gallery](https://store.steampowered.com/app/2623190/) supplies the Imperial City vista, glade and hall. The gallery uses original files served by Steam. Bethesda’s promotional screenshots are used locally as decoration. No Remastered records enter the classic catalog. The private manifest records each chosen URL. The application also displays selected classic interface textures from the installed archives. Keep these assets and rendered screenshots private. No third-party artwork is in the Git checkout or source zip.

## Quest category screenshots

The [Elder Scrolls Wiki community gallery](https://elderscrolls.fandom.com/wiki/Category:Oblivion_Remastered:_Location_Images) supplies all 23 journal scenes. The links below lead to the file pages for upload history and credits. These are screenshots of The Elder Scrolls IV Oblivion Remastered. The underlying game and artwork belong to their respective owners. Keep the images private. Atlas stores a local copy and records the file page, CDN URL, dimensions and SHA-256 in the journal gallery's sources.json. The main banner uses the 2,560-pixel original. Smaller cards use 1,280-pixel versions served by the community CDN. The interface adjusts framing and brightness. No quest or character data comes from these images.

| Quest group | Elder Scrolls Wiki file |
|---|---|
| Main Quest | [Cloud Ruler Temple Night (Oblivion Remastered).png](https://elderscrolls.fandom.com/wiki/File:Cloud_Ruler_Temple_Night_(Oblivion_Remastered).png) |
| Fighters Guild | [Chorrol Fighter Guild Remastered.png](https://elderscrolls.fandom.com/wiki/File:Chorrol_Fighter_Guild_Remastered.png) |
| Mages Guild | [Frostcrag Spire Altars (Oblivion Remastered).png](https://elderscrolls.fandom.com/wiki/File:Frostcrag_Spire_Altars_(Oblivion_Remastered).png) |
| Thieves Guild | [Sterets of Bravil at Night Remastered.png](https://elderscrolls.fandom.com/wiki/File:Sterets_of_Bravil_at_Night_Remastered.png) |
| Dark Brotherhood | [The Black Door Remastered.png](https://elderscrolls.fandom.com/wiki/File:The_Black_Door_Remastered.png) |
| Arena | [Arena District Remastered.png](https://elderscrolls.fandom.com/wiki/File:Arena_District_Remastered.png) |
| Daedric Quests | [Azura's Shrine Oblivion Remastered.png](https://elderscrolls.fandom.com/wiki/File:Azura%27s_Shrine_Oblivion_Remastered.png) |
| Shivering Isles | [A Strange Door Portal Remastered.png](https://elderscrolls.fandom.com/wiki/File:A_Strange_Door_Portal_Remastered.png) |
| Knights of the Nine | [Anvil Remastered.png](https://elderscrolls.fandom.com/wiki/File:Anvil_Remastered.png) |
| Official Add-ons | [Frostcrag Spire (Oblivion Remastered).png](https://elderscrolls.fandom.com/wiki/File:Frostcrag_Spire_(Oblivion_Remastered).png) |
| Master Training | [Cloud Ruler Temple (Oblivion Remastered).png](https://elderscrolls.fandom.com/wiki/File:Cloud_Ruler_Temple_(Oblivion_Remastered).png) |
| Homes | [Cheydinhal from above Remastered.png](https://elderscrolls.fandom.com/wiki/File:Cheydinhal_from_above_Remastered.png) |
| Anvil | [Anvil Docks Remastered.png](https://elderscrolls.fandom.com/wiki/File:Anvil_Docks_Remastered.png) |
| Bravil | [Bravil Remastered.png](https://elderscrolls.fandom.com/wiki/File:Bravil_Remastered.png) |
| Bruma | [Bruma at Dusk Remastered.png](https://elderscrolls.fandom.com/wiki/File:Bruma_at_Dusk_Remastered.png) |
| Cheydinhal | [Cheydinhal Bridge Remastered.png](https://elderscrolls.fandom.com/wiki/File:Cheydinhal_Bridge_Remastered.png) |
| Chorrol | [Chorrol Remastered.png](https://elderscrolls.fandom.com/wiki/File:Chorrol_Remastered.png) |
| City & Regional | [Market District Remastered.png](https://elderscrolls.fandom.com/wiki/File:Market_District_Remastered.png) |
| Imperial City | [Imperial City Palace Remastered.png](https://elderscrolls.fandom.com/wiki/File:Imperial_City_Palace_Remastered.png) |
| Kvatch | [Kvatch Remastered.png](https://elderscrolls.fandom.com/wiki/File:Kvatch_Remastered.png) |
| Leyawiin | [Leyawiin city square Remastered.png](https://elderscrolls.fandom.com/wiki/File:Leyawiin_city_square_Remastered.png) |
| Settlements & Wilderness | [Skingrad environs Remastered.png](https://elderscrolls.fandom.com/wiki/File:Skingrad_environs_Remastered.png) |
| Skingrad | [Skingrad aerial Remastered.png](https://elderscrolls.fandom.com/wiki/File:Skingrad_aerial_Remastered.png) |

## Private People directory

Classic profiles use [UESP NPCs](https://en.uesp.net/wiki/Oblivion:NPCs) and individual articles such as [Agata](https://en.uesp.net/wiki/Oblivion:Agata) from the [February 2025 UESP archive](https://archive.org/details/wiki-en.uesp.net_w-20250225). Individual revisions and checksums are shown in the profiles. Credit goes to UESP contributors under [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). The local build extracts structured facts and compares them to the installed Classic records. Portraits use original game screenshots in the [2018 Oblivion](https://archive.org/details/wiki-enuespnet_w) and [2014 Shivering Isles](https://archive.org/details/wiki-uespnet_w) UESP media archives. Screenshots are subject to their respective file credits and game copyrights. The host creates smaller preview copies. No images, extracted data or personal records are included in the source tree tracked by Git.

### City guides and person articles

The local city directories, section names and map keys are adapted from [UESP Cities](https://en.uesp.net/wiki/Oblivion:Cities), [Anvil](https://en.uesp.net/wiki/Oblivion:Anvil), [New Sheoth](https://en.uesp.net/wiki/Shivering:New_Sheoth) and the corresponding city, district and character articles, including [Mankar Camoran](https://en.uesp.net/wiki/Oblivion:Mankar_Camoran). The source is the [February 2025 archive](https://archive.org/details/wiki-en.uesp.net_w-20250225). UESP contributors retain credit under [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). The guide reorganizes directories and cross-links the original names to local Classic IDs. Each city's references link to its source revisions. The maps, shields and city views are from the same Oblivion and Shivering Isles media archives as the portraits. Game imagery belongs to its respective owners. The Imperial City uses the Imperial Watch shield icon. The category pictures come from the local quest journal and each quest icon comes from the installed Classic game.
