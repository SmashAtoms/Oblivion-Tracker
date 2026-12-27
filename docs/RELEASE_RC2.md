# Oblivion Atlas v3.3.0-rc.2

This prerelease adds guided first launch to the Windows app. Atlas scans Steam,
accepts a Classic game folder when needed, builds a catalog with consent, and
checks six bundled guide indexes against the resulting snapshot. If the guide
snapshot differs, the app offers an in-app rebuild into the writable Atlas data
directory. The build reports progress and can be retried after an interruption.

The installer and portable ZIP contain the desktop shell, bundled Python,
guides and curated artwork. A new Windows user does not need Python, Node, or a
development checkout. WebView2 installation may need internet when the runtime
is absent. The optional guide rebuild needs internet for its checked UESP
source archive. Locally bundled art, guides, and catalogs work offline; external
map tiles and update checks need internet.

Qualification: A fresh physical Windows install, a v3.2.0 to RC2 upgrade,
second-PC pairing, real-game lifecycle, and packaged frame measurements are
still required before any stable production promotion. Keep v3.2.0 installed
until you have backed up your journal and chosen to test this prerelease.
