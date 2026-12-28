import React from 'react'
import {expect,test} from 'vitest'
import {render,cleanup} from '@testing-library/react'
import {Context} from '../src/data'
import {JournalStats,skillPerks,skillIcon} from '../src/SteamSync'

test('DEMO custom Mage binds all 21 saved values and perk links by skill',()=>{
  const major=['Alteration','Blade','Conjuration','Destruction','Hand to Hand','Heavy Armor','Restoration']
  const minor=Object.keys(skillPerks).filter(n=>!major.includes(n))
  const skills=Object.fromEntries([...minor,...major].map((n,i)=>[n,i+2]))
  const character={job:'Mage',steam:{checksum:'a',magic:{skills}}}
  const show=(checksum:string)=><Context.Provider value={{summary:{character,skillGroups:{major,minor,checksum,sources:['a']}}}}><JournalStats skills/></Context.Provider>
  const {container,rerender}=render(show('a'))
  const groups=container.querySelectorAll('.skillGroup')
  expect(groups.length).toBe(2)
  for(const [i,entries] of [major,minor].entries()){
    const cards=groups[i].querySelectorAll('.skillBadge')
    expect(cards.length).toBe(i?14:7)
    entries.forEach((name,j)=>{
      expect(cards[j].querySelector('b')?.textContent).toBe(String(skills[name]))
      expect(cards[j].querySelector('img')?.getAttribute('src')).toBe(skillIcon(name))
      expect(cards[j].querySelector('.skillDetail')?.getAttribute('href')).toBe('#skills/'+encodeURIComponent(name))
    })
  }
  rerender(show('b'))
  expect(container.querySelectorAll('.skillGroup')).toHaveLength(1)
  expect(container.querySelectorAll('.skillBadge')).toHaveLength(21)
  cleanup()
})
