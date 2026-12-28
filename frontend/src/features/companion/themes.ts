export const themes = {
  scroll:{name:'The Elder Scroll',style:'Ancient archivist',greeting:'What would you have revealed?',art:new URL('./scroll.svg',import.meta.url).href,accent:'#e5bc72',aside:'The record reads'},
  prince:{name:'Sheogorath',style:'Prince of Madness',greeting:'Ah, you again! How delightful.',art:'/atlas-people/982fe6574c0ab6d3ea2a306d9f2ca9cfc736e691bbb07b0ad9fd71f06cced690.jpg',accent:'#dda3ea',aside:'A moment of alarming clarity!'},
  watcher:{name:'The Watcher',style:'Silent observer',greeting:'I see beyond the Gate.',art:new URL('./watcher.svg',import.meta.url).href,accent:'#ff987b',aside:'I see it.'}
}
export type Theme=keyof typeof themes
