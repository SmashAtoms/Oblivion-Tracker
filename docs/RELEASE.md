# v3.4.0 candidate

Includes guided first launch from RC2, map follow and navigation, interior transitions, building and door links, location banners and photographs, skill grouping, and an Oblivion-themed desktop loading screen showing v3.4.0.

Phase 3 AI remains in the independent development preview and is excluded from this branch and package. No model or inference service is required.

The user explicitly authorized a local production installation despite the open FIRST-LAUNCH, SOAK-01, PAIR-01, GAME-01 and PROD-06 gates. These gates remain open. This authorization is not evidence that those tests passed.

Automated candidate checks passed 60 Python tests and 21 frontend tests. TypeScript and Vite builds and locked .NET restore/publish succeeded. Portable startup passed with test mode disabled, an empty journal, guide bundles and curated media. Windows executable ProductVersion is 3.4.0.

The installer is unsigned. Its Microsoft WebView2 prerequisite has a valid Microsoft signature. Full media packaging is performed locally with verified inputs. CI runs source checks. Package jobs require the ATLAS_FULL_MEDIA_READY repository variable and correctly provisioned inputs. Automatic tag publication is disabled pending full release qualification.

No stable public release or verified public download is claimed. Preserve the existing stable download links until publication and download verification are complete.
