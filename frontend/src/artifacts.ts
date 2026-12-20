export type Artifact = readonly [name: string, id: string, category: string, editor: string, blurb: string, lore: string]

export const artifacts: Artifact[] = [
  ["Azura's Star", 'classic:oblivion.esm:000193', 'Soul gems', 'AzurasStar', 'A reusable soul gem that can hold the soul of any non-human creature.', 'Azura entrusts this luminous star to the Champion who completes her pilgrimage. It is one of the most coveted rewards of a Daedric quest.'],
  ["Saviour's Hide", 'classic:oblivion.esm:027107', 'Apparel', 'SaviourHide', 'A light cuirass that grants strong resistance to magic.', 'The hide is a trophy of Hircine, the Huntsman of the Princes. It is awarded to the hunter who survives the Bloodmoon-like challenge of Hircine’s Grove.'],
  ['Volendrung', 'classic:oblivion.esm:027108', 'Blunt', 'Volendrung', 'A powerful two-handed hammer that drains an enemy’s stamina.', 'Malacath’s legendary hammer is tied to the vengeance of the spurned and the trials of the Orcs.'],
  ['Ebony Blade', 'classic:oblivion.esm:027109', 'Blade', 'EbonyBlade', 'A two-handed blade that absorbs health from those it strikes.', 'Mephala’s dark blade grows more potent through betrayal and the secret murders of friends and allies.'],
  ['Ring of Khajiiti', 'classic:oblivion.esm:027110', 'Apparel', 'RingKhajiiti', 'A ring that grants invisibility and improves movement.', 'The ring belongs to Meridia’s sphere of stealth and feline grace, and is recovered through the Khajiiti’s shrine quest.'],
  ['Spellbreaker', 'classic:oblivion.esm:027112', 'Armor', 'Spellbreaker', 'A warding shield that protects its bearer from hostile magic.', 'Peryite’s shield is shaped as a portable barrier against the spirits and corruption bound to his domain.'],
  ['Ring of Namira', 'classic:oblivion.esm:01C10A', 'Apparel', 'RingNamira', 'A ring that strengthens the wearer against attacks from the dark.', 'Namira’s ring is tied to the forgotten and reviled. Her shrine rewards those who embrace the outcast rather than reject them.'],
  ['Wabbajack', 'classic:oblivion.esm:0228F0', 'Staff', 'Wabbajack', 'A chaotic staff that transforms its target into another creature.', 'Sheogorath’s crooked gift makes every use a gamble: the result is unpredictable, theatrical and rarely subtle.'],
  ['Sanguine Rose', 'classic:oblivion.esm:0228EF', 'Staff', 'SanguineRose', 'A staff that summons a Daedra to fight for its wielder.', 'Sanguine’s rose turns revelry into mischief, calling a Dremora from the Prince of indulgence’s shadowy court.'],
  ['Skull of Corruption', 'classic:oblivion.esm:027116', 'Staff', 'SkullOfCorruption', 'A staff that creates a hostile double of its victim.', 'Vaermina’s stolen artifact twists dreams and identity, making a person confront a hostile reflection of themselves.'],
  ['Mace of Molag Bal', 'classic:oblivion.esm:027117', 'Blunt', 'MaceOfMolagBal', 'A brutal mace that damages strength and magicka while empowering its wielder.', 'Molag Bal’s mace is a symbol of domination, recovered by corrupting a righteous man and breaking his faith.'],
  ['Mehrunes Razor', 'family:classic:dlcmehrunesrazor.esp:005FBF', 'Blade', 'MehrunesRazor', 'A dagger with a chance to kill an opponent instantly.', 'Mehrunes Dagon’s razor is a relic of assassination and catastrophic change, hidden beneath the Nibenay in a buried Ayleid ruin.'],
  ['Oghma Infinium', 'classic:oblivion.esm:0228F1', 'Books', 'OghmaInfinium', 'A forbidden book that permanently improves a chosen group of skills.', 'The tome contains the knowledge of Xarxes and is claimed by the reader only after completing Hermaeus Mora’s final test.'],
  ['Masque of Clavicus Vile', 'classic:oblivion.esm:0228EE', 'Apparel', 'MasqueClavicusVile', 'A mask that greatly improves the wearer’s personality and reputation.', 'Clavicus Vile’s mask is a bargain with a catch: its power is inseparable from the Prince’s love of deals and consequences.'],
  ['Skeleton Key', 'classic:oblivion.esm:00000B', 'Keys', 'SkeletonKey', 'An unbreakable lockpick that makes difficult locks far more forgiving.', 'Nocturnal’s key is both a thief’s dream and a divine responsibility, returned only when the Twilight Sepulcher’s loss is repaired.'],
]

export const artifactById = (id: string) => artifacts.find((a) => a[1].toLowerCase() === id.toLowerCase())
export const artifactArt = (name: string) =>
  'https://en.uesp.net/wiki/Special:FilePath/OB-item-' + encodeURIComponent(name) + '.jpg'
