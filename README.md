# Star Seat Link

Star Seat Link reads local Star Citizen telemetry and controls temporary SHIFT, SubSHIFT and LED states on VKB joysticks. Each stick stays visible to the game with its own bindings. Button logic stays in VKBDevCfg.

**Beta for Windows x64.** Try the demo first. It simulates two sticks and game telemetry without sending USB commands or saving edits.

[Download the Windows beta](https://github.com/DevCornerMagalhaes/StarSeatLink/releases/tag/v1.0.0-beta.1) · [Code signing policy](#code-signing-policy)

## Quick start

1. Install Microsoft Edge WebView2 Runtime if missing. Running from source also needs Python 3.13 x64 with Tk and the Windows Python launcher.
2. Run `SeatLink\Demo.cmd` or launch a built executable with `StarSeatLink.exe --demo`. Explore the mode grid, manual modifiers and LED Studio.
3. Before live use, close VKB-Link and other modifier writers, release physical controls and keep the game closed during the first controller check. Launch `launchers\Star Seat Link.cmd` or the executable without arguments.
4. Test one mapped button on each stick. Then enable local game telemetry in Star Citizen and enter the telemetry passphrase in the app. Save mappings before enabling automatic output.

The source launcher installs missing dependencies in a local virtual environment. A packaged executable runs without Python. Read the [user guide](SeatLink/README.md) for modifier setup, LED rules, limitations and troubleshooting.

## Hardware behavior

- The live app sends a **clear** to connected VKB joystick collections at startup. Manual mode can replace all modifier bits. Selecting one stick also clears the others when a request goes out.
- The right Gladiator EVO (`0200`) and left EVO with SEM (`0205`) have LED diagrams. Mappings use product IDs. Two controllers with the same product ID cannot have independent modifier targets.
- LED tests and live rules override selected lights. Power cycling may be necessary to restore native behavior. A successful write cannot confirm what firmware applied.
- Switching screens releases held modifiers and disarms automatic output. After a crash or disconnect, check the controls before flying.
- Telemetry connects to loopback. The passphrase stays in process memory. Settings live beside the source files or in `%APPDATA%\Star Seat Link` for the EXE. These are separate settings locations.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the component structure, tests and Windows build. The build script produces `StarSeatLink.exe` in the project root. Hardware checks are separate from automated tests.

Independent community project. No affiliation with VKB or Cloud Imperium Games. Third-party technical references are listed in the [LED guide](SeatLink/README.md#led-studio).

## License

Project code is available under the [MIT license](LICENSE). Bundled dependencies retain their own licenses. Open the included notices with `StarSeatLink.exe --licenses`. See the [dependency review](SeatLink/notices/README.md) for details.

## Code signing policy

Star Seat Link currently distributes unsigned builds. We have applied to the [SignPath Foundation](https://signpath.org/) program. The first beta is unsigned and does not carry a SignPath certificate.

[Felipe Magalhães](https://github.com/DevCornerMagalhaes) maintains the project, reviews changes and approves releases. Signing requests will require manual approval.

## Privacy

Star Seat Link uses local Star Citizen telemetry and connected USB controllers. The passphrase is used in memory to authenticate the local telemetry connection. The app saves modifier mappings and LED settings locally. The application does not send gameplay data or credentials to the project maintainer. Installing dependencies from source requires network access.
