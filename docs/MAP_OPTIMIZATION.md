# Map loading optimization

## Implemented in this checkpoint

- Enabled selective gzip compression for responses at least 1 KB. This targets
  marker, road and guide JSON plus JavaScript/CSS while bypassing generated and
  external-style JPEG/PNG/WebP media.
- Added `public, max-age=31536000, immutable` for Vite content-hashed assets.
  `index.html` remains revalidated, so a new build is discovered normally.
- Preserved viewport-aware terrain and UESP tile loading, visible-key
  deduplication, obsolete overlay removal, and cancellation guards already in
  `UespTiles.ts` and `Roads.tsx`.
- Kept map/catalog checksums in `/api/v1/maps/manifest`; changing the source
  files changes the checksum used by the UI.

## Evaluated but deferred

- A persistent terrain tile pyramid is not generated in this checkpoint. The
  backend's bounded in-memory cache and browser cache are retained because a
  disk pyramid needs a catalog fingerprint and a storage quota policy.
- UESP imagery cannot be made immutable or proxied into the repository. The
  browser continues to request only the visible third-party tiles and obeys
  the external host's caching policy.
- Worker-based road routing and a new map renderer were not justified by the
  baseline: the existing map was approximately 60 FPS and the after capture
  already reduced terrain image layers without changing coordinate behavior.

## Validation

The resource inventory is in `docs/MAP_RESOURCE_AUDIT.md`. Before/after
transfer and frame measurements remain bounded by the browser capture and
should be repeated against the packaged Windows candidate before promotion.
Production promotion stays blocked until that capture, soak test and physical
paired-PC validation are complete.

Phase 2B verification confirmed gzip and immutable-cache headers on the
isolated server and verified packaged map API responses with `ATLAS_TEST_MODE`
disabled. The corrected 30-minute soak completed with zero request errors and
only +0.46 MB working-set growth; it did not provide a browser FPS capture.
