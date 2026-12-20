// Temporary local profiling probe. Activated only by ?profile-map=1.
if (new URLSearchParams(location.search).has('profile-map')) {
  const frameTimes = []
  const longTasks = []
  let lastFrame = 0
  let frameCount = 0
  try {
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) longTasks.push(entry.duration)
    }).observe({ type: 'longtask', buffered: true })
  } catch { /* Not supported in every browser. */ }
  const tick = (time) => {
    if (lastFrame) frameTimes.push(time - lastFrame)
    if (frameTimes.length > 600) frameTimes.shift()
    lastFrame = time
    frameCount++
    requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
  const publish = () => {
    const nav = performance.getEntriesByType('navigation')[0]
    const resources = performance.getEntriesByType('resource')
    const byOrigin = {}
    for (const entry of resources) {
      let origin
      try { origin = new URL(entry.name).origin } catch { continue }
      const row = byOrigin[origin] ??= { count: 0, transferBytes: 0, decodedBytes: 0, durationMs: 0 }
      row.count++
      row.transferBytes += entry.transferSize || 0
      row.decodedBytes += entry.decodedBodySize || 0
      row.durationMs += entry.duration || 0
    }
    const images = [...document.images]
    const sorted = [...frameTimes].sort((a, b) => a - b)
    const percentile = (p) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] ?? null
    document.documentElement.dataset.mapProfile = JSON.stringify({
      capturedAt: new Date().toISOString(),
      navigation: nav && { responseEnd: nav.responseEnd, domContentLoaded: nav.domContentLoadedEventEnd, load: nav.loadEventEnd, duration: nav.duration },
      resources: resources.length,
      byOrigin,
      frameCount,
      frames: { count: sorted.length, p50: percentile(0.5), p95: percentile(0.95), p99: percentile(0.99), over16: frameTimes.filter((x) => x > 16.7).length, over33: frameTimes.filter((x) => x > 33.3).length },
      longTasks: { count: longTasks.length, totalMs: longTasks.reduce((a, b) => a + b, 0), maxMs: Math.max(0, ...longTasks) },
      domNodes: document.querySelectorAll('*').length,
      markers: document.querySelectorAll('.leaflet-marker-icon').length,
      tooltips: document.querySelectorAll('.leaflet-tooltip').length,
      imageLayers: document.querySelectorAll('.leaflet-image-layer').length,
      images: { count: images.length, complete: images.filter((x) => x.complete && x.naturalWidth > 0).length },
      heap: performance.memory && { used: performance.memory.usedJSHeapSize, total: performance.memory.totalJSHeapSize, limit: performance.memory.jsHeapSizeLimit },
    })
  }
  setInterval(publish, 1000)
  addEventListener('load', publish)
}
