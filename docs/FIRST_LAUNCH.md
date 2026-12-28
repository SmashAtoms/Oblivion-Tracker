# FIRST-LAUNCH release gate

Status: blocked pending clean Windows and 3.2.0 upgrade evidence.

RC2 source change: the setup screen scans Steam on first open, accepts a
manually selected Classic folder, validates its files, and requires a confirmed
catalog build. Atlas then checks all six bundled guide index checksums and the
catalog snapshot fingerprint. Matching guides are ready immediately; a
mismatch prompts an in-app rebuild. The rebuild writes to the Atlas data
directory, reports progress, and can be retried after an interruption. SQLite
initialization still runs at backend start. The catalog snapshot is a
deterministic digest of selected source records, parsed entities, and editorial
policy. The optional guide rebuild needs the checked UESP archive online.

RC1 root causes: guide files were bound to one catalog snapshot; the manual
Build guides.cmd workflow wrote into the application directory; and the daily
routine builder was missing from release-source even though its generated
bundle was packaged. RC2 addresses these in source. Fresh-machine UI and
full guided setup behavior still need observation.

Isolated host evidence for RC2: the portable ZIP started with an empty data
directory, test mode disabled, 23 quest pictures, nine scenes, 183 creature
images, six guide indexes, and a bundled Python runtime. The RC2 installer
installed and uninstalled in an isolated path. The actual published v3.2.0
installer (SHA-256
`c0ac5cc0210909c7385ecb4268517fa6c9d95c47fe2fc4610635675dc7e67107`)
was installed in a separate path, seeded with test character, progress,
history, and generated artwork, then upgraded to RC2. The RC2 EXE started with
that data. Database counts remained 1/1/1, integrity_check returned `ok`,
foreign_key_check returned zero rows, and the artwork file remained. A second
RC2 EXE launch with a new empty data directory reached the waiting-for-catalog
state. These are shared-host checks, not a clean Windows or full UI walkthrough.

The packaged guide builder was exercised against an isolated official-plugin
catalog and an isolated base-only catalog. The base-only catalog had a distinct
fingerprint, and Atlas marked all six bundled guide indexes incompatible.
The packaged local workflow then rebuilt all six, including 1,094 People
routine profiles, and all six checksum and snapshot checks returned ready.
This verifies mismatch handling on this host, not the complete setup UI on a
new Windows machine.

The final RC2 installer (`SHA-256
627d2cf961e741f1004815b7077bc8a1694fa2b2ae646419612a4a89e5c4c145`)
passed isolated install and uninstall. A second isolated run installed the
checksum-verified published v3.2.0 installer, then installed this final RC2
installer over it. The RC2 desktop EXE started and returned the preserved test
character; character, progress, and history counts remained 1/1/1, one
artwork file remained, integrity_check was `ok`, and foreign_key_check returned
zero rows. Clean-machine WebView2 handling and the complete visual setup flow
still require a Windows VM or second PC.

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
