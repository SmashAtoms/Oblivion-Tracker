import { ArrowLeft } from 'lucide-react'
import { skillIcon, skillPerks } from './SteamSync'
const ranks = ['Novice · 0–24', 'Apprentice · 25–49', 'Journeyman · 50–74', 'Expert · 75–99', 'Master · 100']
const weaponSkills = new Set(['Blade', 'Blunt', 'Hand to Hand', 'Marksman'])
export function SkillPage({ name }: { name: string }) {
  const skill = decodeURIComponent(name), perks = skillPerks[skill]
  if (!perks) return <div className="card padded"><a href="#overview"><ArrowLeft size={16} /> Back to overview</a><h1>Skill unavailable</h1></div>
  return <div className="skillPage card padded"><a className="back" href="#overview"><ArrowLeft size={16} /> Back to character journal</a><div className="skillPageHero"><img src={skillIcon(skill)} alt={skill + ' emblem'} /><div><span className="eyebrow">{weaponSkills.has(skill) ? 'Weapon skill' : 'Character skill'}</span><h1>{skill}</h1><p>Perks unlock as this skill reaches each rank.</p></div></div><h2>Perks by rank</h2><div className="skillPagePerks">{ranks.map((rank, i) => <article key={rank}><h3>{rank.split(' · ')[0]}</h3><small>{rank.split(' · ')[1]}</small><p>{perks[i] || 'No additional perk listed.'}</p></article>)}</div></div>
}
