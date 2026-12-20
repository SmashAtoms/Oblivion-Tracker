# ADR 0002: Windows desktop shell and installer

Status: proposed. Date: 2026-12-17.

## Context

Atlas already ships a Python 3.12 backend and a compiled React frontend as a portable Windows ZIP. The backend needs to keep its loopback API and optional, explicit second-PC listener. A desktop install must own one backend process, show the unchanged frontend in an application window, and preserve `%LOCALAPPDATA%\OblivionAtlas` across upgrades.

## Decision

Use a small .NET 10 WinForms executable with Microsoft's WebView2 control as the Windows shell. The shell starts the existing packaged Python backend on a private loopback port, waits for its health endpoint, then navigates WebView2 to the local page. A single-instance mutex and owned child process prevent duplicate desktop backends. The shell requests graceful shutdown and reports startup failures. The existing browser and source development modes remain available.

Publish the shell self-contained for `win-x64` so users do not need a separate .NET installation. Use the installed Evergreen WebView2 Runtime, with a clear missing-runtime message and an installer prerequisite path. Place WebView2's profile under the Atlas data root, outside the install directory. Use Inno Setup for a per-user installer with a stable AppId, Start Menu shortcut, optional desktop shortcut and ordinary uninstall. Keep the portable ZIP as a second artifact. Build the installer from a clean, allowlisted staging tree.

## Alternatives

| Approach | Fit and trade-off |
|---|---|
| Existing portable package plus WebView2 WinForms | Reuses Python, API, Vite output and packaging. WebView2 uses a maintained system runtime. Adds a small C# project and requires a WebView2 prerequisite. The self-contained .NET shell adds size, but avoids a separately installed .NET runtime. Chosen. |
| pywebview | Reuses Python and can show a native window. Windows Chromium support adds pywebview, Python.NET and WebView2 dependencies to the embedded Python package. Process ownership and packaging become less transparent than a dedicated launcher. |
| Tauri 2 | Supports WebView2 and installer/updater plugins, including sidecar binaries. Requires Rust tooling and sidecar lifecycle integration for the Python service. A larger change to this repository. |
| Electron | Strong window and update ecosystem, but bundles Chromium and Node around an already bundled Python runtime. Highest expected package and resident memory cost of the evaluated options. |
| NSIS or WiX installer | Both can produce Windows installers. NSIS would need more custom upgrade scripting; WiX brings MSI and a heavier build system. Inno Setup covers this per-user, file-based deployment with less project machinery. |

These are architectural comparisons, not measured size, startup or memory benchmarks. Package size and launch time must be recorded from the actual build before release. The WinForms shell is Windows-specific; a future cross-platform client can reuse the API and frontend, but not the shell or installer.

## Security and lifecycle

- WebView2 must only navigate to the owned loopback origin or a deliberate external link. It must not expose a bridge into the host process to arbitrary web content.
- The shell must distinguish its child backend from an unrelated service on a busy port. It must not kill another Atlas process by name or assume any health response grants ownership.
- Development data defaults to a separate directory. Existing installed data stays at the current path. No installer or update may remove it.
- Updates are full installer replacements from a verified release artifact. Public release automation needs checksum and install/upgrade smoke tests and must not run from an unverified feature branch.
- The installer does not bundle proprietary game files, personal exports or optional guide material. Artwork distribution needs its own rights review.

## References

- [WebView2 distribution and runtime detection](https://learn.microsoft.com/microsoft-edge/webview2/concepts/distribution)
- [.NET single-file self-contained publishing](https://learn.microsoft.com/en-us/dotnet/core/deploying/single-file/)
- [Tauri sidecars](https://v2.tauri.app/develop/sidecar/) and [updater](https://v2.tauri.app/plugin/updater/)
- [pywebview Windows installation](https://github.com/r0x0r/pywebview/blob/master/docs/guide/installation.md)
- [Electron process model](https://www.electronjs.org/docs/latest/tutorial/process-model) and [updates](https://www.electronjs.org/docs/latest/tutorial/updates)
- [Inno Setup AppId](https://jrsoftware.org/inno-setup/documentation/topic_setup_appid.htm), [non-admin mode](https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm) and [commercial licensing](https://jrsoftware.org/inno-setup/purchase)
