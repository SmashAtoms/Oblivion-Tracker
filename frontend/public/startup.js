window.atlasScriptLoaded = false

function atlasScriptError() {
  if (window.atlasScriptLoaded) return
  const root = document.getElementById('root')
  if (!root) return
  root.innerHTML = '<main class="startup"><strong>Oblivion Atlas</strong><p>The app files could not load. Refresh this page. If it still fails, restore the complete Atlas download on the gaming PC.</p><a href="/">Retry</a></main>'
}

window.addEventListener('error', (event) => {
  if (event.target instanceof HTMLScriptElement && event.target.type === 'module') atlasScriptError()
}, true)
setTimeout(atlasScriptError, 20000)
