import React from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClientProvider } from '@tanstack/react-query'
import '@fontsource/cinzel/latin-600.css'
import '@fontsource/lora/latin-500.css'
import '@fontsource/source-sans-3/latin-400.css'
import '@fontsource/source-sans-3/latin-600.css'
import { client } from './data'
import { App } from './App'
import './style.css'
import './guide.css'
import './theme.css'
import './folio.css'
import './fieldbook.css'
import './people.css'
import './loot.css'
import './almanac.css'
import './quests.css'
import './creatures.css'
import './dashboard.css'
(window as Window & { atlasScriptLoaded?: boolean }).atlasScriptLoaded = true
createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
)
