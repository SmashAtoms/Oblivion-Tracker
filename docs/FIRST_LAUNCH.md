# FIRST-LAUNCH release gate

Status: blocked pending clean Windows and 3.2.0 upgrade evidence.

Test the exact public installer and portable ZIP, recording their downloaded
SHA-256 values. Use a fresh Windows guest with a clean user profile, no Atlas
or artwork cache, no development directories, no Python or Node, and no
developer environment overrides.

- Install and start directly from OblivionAtlas.exe. Repeat with the extracted
  portable ZIP. Verify the WebView2 prerequisite on a guest without the runtime.
- Verify setup opens with a fresh database. Test missing Steam discovery,
  invalid and valid Classic folders, and a successful consented catalog build.
- Reopen the app and verify the same catalog and journal. Check People routines,
  walkthroughs, quest artwork, creatures and the local map in the actual UI.
- Disconnect the guest from the network and repeat local browsing. Detailed
  external map tiles and GitHub update checks require a connection.
- Upgrade a test 3.2.0 installation with seeded progress. Compare journal
  records before and after and run SQLite integrity and foreign-key checks.

Record the failing step, underlying cause, evidence and resolution. An installer
compile or backend health response alone cannot pass this gate.

Source findings for RC1: the entry screen required a manual Steam scan, with no
fallback folder control. Generated guides deliberately require a matching
catalog snapshot, so a different plugin selection may need a guide rebuild.
SQLite initialization already runs at backend startup. The current host lacks
Windows Sandbox, and shared-host checks do not establish a clean guest result.

The published RC1 installer and ZIP were downloaded from the GitHub release.
Their SHA-256 values matched the published manifest. The downloaded ZIP passed
the production-mode package smoke test on this host with a temporary empty
journal, bundled Python, guide indexes, scene art and creature image checks.
The installer was checksum-verified only. Native launch, clean guest setup,
and the 3.2.0 upgrade remain unverified.
