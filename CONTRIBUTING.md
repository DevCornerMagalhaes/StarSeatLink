# Working on Star Seat Link

## Local checks

Use PowerShell from the repository root on Windows x64 with Python 3.13, Tcl/Tk and Edge WebView2 installed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r SeatLink\requirements.txt pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s SeatLink -v
.\.venv\Scripts\python.exe tests\smoke_webview.py
& '.\launchers\Build exe.cmd'
.\StarSeatLink.exe --demo
```

The first suite uses simulated hardware and a loopback telemetry fixture. The second runs the three screens in a hidden WebView2 with an isolated demo engine. Keep physical USB tests out of CI.

## Where to make changes

| Responsibility | Files under SeatLink |
| --- | --- |
| Native Windows host and lifecycle | web.py |
| WebView action allowlist and screen assembly | web_api.py, web_assets.py |
| Window shell, polling and shared controls | web/app.js, web/controls.js, web/index.html and shared styles |
| Screen markup, interactions and styles | web/game, web/manual, web/leds |
| Controller geometry and interactive SVG | diagram.py and web/leds/board.js |
| Command sequencing, output ownership and state snapshots | engine.py |
| Mapping rules and compatibility with old formats | mappings.py |
| File locations and atomic JSON writes | paths.py, storage.py |
| Telemetry, protobuf messages and mode matching | bridge.py, seat.proto, seat_pb2.py, modes.py |
| Device detection and HID modifier reports | manager.py, hidlink.py |
| LED rules, addresses and USB writer | lights.py, leds.py |
| Optional classic Tk interface | app.py, diagnostic.py, led_panel.py |

Each screen factory receives the catalog, a state reader and an action dispatcher. Keep local edits inside its closure. Register new actions explicitly in web_api.py. The host assembles a single offline page from the components with no Node build or HTTP server. Keep the JSON formats compatible with both interfaces. Use simulated writers in tests.

## Before publishing a release

- Build from a clean checkout and run the EXE under a fresh Windows account. Verify WebView2 startup, demo isolation, persistence after restart and upgrade from an earlier configuration.
- On the target firmware, verify both independent and broadcast requests, manual release, failed writes, unplug/reconnect, game telemetry loss and normal shutdown. Confirm actual joystick button output and LED behavior. Record firmware and game versions.
- Keep profiles, local JSON, credentials, binaries, vendor tools and research files outside commits. Review third-party notices and the project license before distribution.
- Confirm the release tag matches SeatLink/version.txt. Record the artifact SHA-256 and signing status. The workflow only verifies and builds. It does not publish.

When reporting an issue, include the app version, Windows version, product IDs, firmware, mode and steps to reproduce. Remove account details and passphrases.

## Build the installer

After building the portable EXE on Windows x64, run `./installer/Build.ps1` from PowerShell with a .NET SDK installed. The script installs WiX Toolset 4.0.6 locally in `build/wix` for MSI authoring and compiles the WPF front end with the Windows .NET Framework compiler. WiX is a build tool only. The package contains the app, its notices and static artwork. WebView2 is fetched from Microsoft only when missing and its signature is checked before execution.

Run `powershell.exe -NoProfile -STA -File tests/setup.ps1` on a Windows machine with WebView2 to render the setup screens and verify the embedded MSI without installing it. Only the disposable GitHub-hosted runner uses `-ExerciseInstall` to check installation, repair, removal and upgrade. It never launches the live app. The workflow retains both EXEs and `build/SHA256SUMS.txt`.

The MSI version uses the numeric EXE major and minor parts followed by patch × 100 + revision. Increment the numeric version for every release. Sign the portable payload before packaging and the resulting setup separately when producing signed builds. Regenerate checksums after signing.

## Signing a Windows release

The regular build and GitHub checks produce unsigned binaries. Run .\.venv\Scripts\python.exe tests\check_package.py on the build first. Review the generated build\THIRD_PARTY_NOTICES.txt and the [dependency inventory](SeatLink/notices/README.md) before distributing.

If you hold a trusted Windows code signing certificate, run the following PowerShell command from the project root after replacing the placeholder with its thumbprint.

    & '.\launchers\Sign release.ps1' -Thumbprint '<40 hexadecimal digits>'

The signer uses the Windows SDK and the current user's certificate store by default. Use -Store LocalMachine for a machine certificate. It signs a separate copy under build, requests an RFC 3161 timestamp from DigiCert and verifies the Authenticode signature and publisher before printing the signed file's SHA-256. A failed verification invalidates the candidate. Keep keys and credentials out of the repository.
