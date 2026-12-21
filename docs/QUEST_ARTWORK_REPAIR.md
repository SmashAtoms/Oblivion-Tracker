# RC quest category artwork repair

The Windows RC retained an earlier empty artwork gallery in WebView2's HTTP
cache. The gallery endpoint incorrectly inherited the one-hour artwork cache
policy. Reloading the page did not recover the pictures in the observed RC.

Changes:
- Availability JSON now uses `Cache-Control: no-store`.
- Failed artwork responses no longer receive the successful-image cache policy.
- Quest gallery and image URLs use a new cache key to recover existing RC caches.
- Windows packaging includes all 23 original category images even without the
  optional full media collection, and fails if any category is missing.

Evidence:
- All 23 local category image endpoints returned HTTP 200, 7.3–41.7 ms in a
  six-client read check. These are local endpoint timings, not visual load times.
- Fresh Edge rendering decoded the category pictures successfully.
- After applying the cache fix and reopening the isolated Windows RC, its native
  window visibly displayed Main Quest, Fighters Guild, and Mages Guild artwork.
- TypeScript and Vite production build passed.
- `pytest tests/test_quest_scenes.py -q`: 3 passed, including empty-gallery recovery
  after local images are restored and no long-lived caching of a missing image.
- Rebuilt portable ZIP passed the fresh-package check, including all 23 image
  routes, guide index checksums, a portrait, and an authenticated routine profile.

The modified app uses `.local/rc1-installed-data`. Production installation,
production journals, game files, and GitHub were not changed by this repair.
Full release qualification remains blocked by its existing integration gates.
