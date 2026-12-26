# Star Seat Link

Star Seat Link reads local Star Citizen telemetry and controls temporary SHIFT, SubSHIFT and LED states on VKB joysticks. Each stick stays visible to the game with its own bindings. Button logic stays in VKBDevCfg.

**Beta for Windows x64.** Try the demo first. It simulates two sticks and game telemetry without sending USB commands or saving edits.

[Download the Windows beta](https://github.com/DevCornerMagalhaes/StarSeatLink/releases/tag/v1.0.0-beta.3) · [Code signing policy](#code-signing-policy)

## Prerequisites

- **Windows x64** with Microsoft Edge WebView2 Runtime. The packaged EXE runs without Python. Running from source requires Python 3.13 x64 with Tk and the Windows Python launcher.
- **Live modifiers** require a VKB controller with firmware that supports global SHIFTs and SubSHIFTs. Use a compatible version of VKBDevCfg for the one-time setup below. Star Seat Link communicates directly over USB. Close VKB-Link and any other modifier writers before testing.
- **Automatic switching** requires Star Citizen's local telemetry and the matching passphrase. You can test modifiers manually with the game closed.

### Windows setup

Choose `StarSeatLink-Setup.exe` to install for your account or `StarSeatLink.exe` to run the portable version. Both use the same saved settings. Setup checks for WebView2 and downloads Microsoft's installer only if needed. Internet access is required for that download. Desktop and sign-in shortcuts are optional.

Choose **Finish** to exit without opening the live app. Setup does not access controllers. **Launch app** starts live mode, which clears temporary modifiers. Run setup again to repair or remove the app, or run a newer installer to update it. Uninstalling keeps your settings and WebView2.

## Quick start

1. Run `SeatLink\Demo.cmd` or `StarSeatLink.exe --demo` to explore the app without hardware.
2. Configure each stick in VKBDevCfg as described below. Keep the game closed and release all controls.
3. Launch `launchers\Star Seat Link.cmd` or the executable without arguments. Test one mapped button on each stick in **Manual**.
4. Enable local telemetry in Star Citizen and enter the passphrase in the app. Save your mappings before enabling automatic output.

The source launcher installs missing dependencies in a local virtual environment. Read the [user guide](SeatLink/README.md) for LED rules, limitations and troubleshooting.

## Configure each stick in VKBDevCfg

Select the correct controller. Use **Action → Get** to read its current profile, then **Save** to back it up to a file. Repeat the setup for each stick you want to control.

### 1. Enable external modifiers

Open **Global → External** and find **Slave Settings** on the right. For full Star Seat Link support, check both boxes.

- **Global SHIFTs** enables SHIFT 1 and SHIFT 2.
- **Global SubSHIFTs** enables SubSHIFTs 1–7 and is required for the example below.

![VKBDevCfg Global tab with Slave Settings on the right and Global SubSHIFTs checked](docs/vkb/slave-settings.png)

*This Gladiator EVO R profile uses only SubSHIFTs, so Global SHIFTs is off in the screenshot. Check it too if you use regular SHIFTs.*

If you already have button mappings, use **Action → Set** to write the profile. Otherwise, finish the example below before writing. The stick may restart. Star Seat Link itself only sends temporary states.

### 2. Create one Modal Switch for all seven SubSHIFTs

In **Profile → Boolean**, open an unused **OFF** row and choose **Modal Switch**. Use the following settings, then click **OK**.

| Field | Value | Purpose |
| --- | --- | --- |
| Modal Switch ID | `1` | Choose a free ID and reuse it on each ButtonM. |
| Layer | `sSHIFT` | Read the stick's SubSHIFTs directly. |
| But N | `1` | Start at **sS1**, the first SubSHIFT. |
| Second input | `OFF` | Leave the extra modifier unused. |
| N Pos | `7` | Read seven consecutive inputs, **sS1** through **sS7**. |
| Neutral Position | Checked | Keep a base action when no SubSHIFT is active. |

![Modal Switch 1 with sSHIFT input starting at sS1 and seven positions plus neutral](docs/vkb/modal-switch.png)

Check the diagram for **sS1**, **MSw #1** and **7+Np**. One Boolean covers all seven inputs. You can skip intermediate virtual buttons entirely.

### 3. Map one physical button with ButtonM

In **Profile → Buttons → Physical layer**, select the physical button you want to reuse.

1. Choose **ButtonM**. The wizard should display **Modal Switch controlled Button**.
2. Set **MSw #** to `1` to match the Boolean above.
3. Set **V.Button** to the first free number in a block of consecutive virtual buttons. Reserve room for all seven modified outputs. Click **OK**, then **Action → Set** to write the profile.

![ButtonM on physical button 6 with MSw 1, V.Button 82 and automatic output rows](docs/vkb/button-m.png)

Here, physical button **6** keeps its original output **27**. With **V.Button** set to **82**, the wizard assigns **Auto 82**, **Auto 83** and so on. The screenshot shows rows through **Auto 87**. Check the full range on your controller before using it. To add more buttons, reuse **MSw #1** and give each ButtonM its own free range.

### 4. Verify the actions before binding them in Star Citizen

1. With the game closed, open **Manual** in Star Seat Link. Select one stick, leave **Send to all sticks** off and click **Clear all**. Enable **Live output**.
2. Press and release the physical button. Record the neutral output in VKBDevCfg's **Test** page or Windows Game Controllers (`joy.cpl`).
3. Click **SubSHIFT 1**, then press and release the same physical button. Record its output. Click **SubSHIFT 1** again to release it.
4. Repeat for **SubSHIFT 2** through **SubSHIFT 7**, one at a time. Press **Esc** to clear the modifiers and verify the base action returns.

Seven distinct modified outputs plus neutral give you up to eight actions. If any outputs repeat or disappear, check the switch ID, **7+Np**, and the buttons exposed to Windows. Bind the button numbers you actually observe in Star Citizen.

## Hardware behavior

- The live app sends a **clear** to connected VKB joystick collections at startup. Manual mode can replace all modifier bits. Selecting one stick also clears the others when a request goes out.
- LED studio covers the VKB controllers in the list below. The right Gladiator EVO (`0200`) and left EVO with SEM (`0205`) have diagrams. Gunfighter and STECS Space still receive modifiers. Mappings use product IDs. Two controllers with the same product ID cannot have independent modifier targets.

### LED maps

Gladiator NXT and Gladiator EVO share these product IDs and lamp addresses. A product ID with two maps uses the **Lamps** menu. The smaller map is the default.

| Product ID | Controller | Lamps |
| --- | --- | --- |
| `012B` | STECS Mini | On, Frame, DNT, Lock |
| `012C` | STECS Mini Plus | On, Frame, DNT, Lock |
| `012D` | STECS Standard | On, Frame, DNT, Lock, STEM On |
| `012E` | STECS Max | On, Frame, DNT, Lock, STEM On. With FSM.GA, also the 12 FSM lights. |
| `0200` | Gladiator R | Base pair, grip oval, grip dot |
| `0201` | Gladiator L | Base pair, grip oval, grip dot |
| `0204` | Gladiator R with SEM | Base pair, grip, SEM buttons, three gear lights |
| `0205` | Gladiator L with SEM | Base pair, grip, SEM buttons, three gear lights |
| `0210` | Gladiator R with THQ | Base pair, grip oval, grip dot |
| `0214` | Gladiator R with SEM and THQ | Base pair, grip, SEM buttons, three gear lights |
| `0220` | Gladiator R with THQx2 | Base pair, grip oval, grip dot. With FSM.GA, also the 12 FSM lights. |
| `0224` | Gladiator R with SEM and THQx2 | Base pair, grip, SEM, gear. With FSM.GA, also the 12 FSM lights. |
| `0600` | Gladiator KG12 | Base pair |
| `0A00` | Gladiator F14 | Base pair |
| `2204` | GNX SEM | Status light, SEM buttons, three gear lights |
| `2210` | GNX THQ | Status light |
| `2214` | GNX SEM with THQ | Status light, SEM buttons, three gear lights |
| `2220` | GNX FSM.GA | Status light and the 12 FSM lights |
| `2224` | GNX SEM with THQx2 | Status light, SEM, gear. With FSM.GA, also the 12 FSM lights. |
| `2230` | GNX THQx3 with FSM.GA | Status light and the 12 FSM lights |
| `2234` | GNX SEM with THQx3 | Status light, SEM buttons, three gear lights |
| `3200` | Gladiator OT R | Base pair, grip oval, grip dot |
| `3201` | Gladiator OT L | Base pair, grip oval, grip dot |
| `3204` | Gladiator OT R with SEM | Base pair, grip, SEM buttons, three gear lights |
| `3205` | Gladiator OT L with SEM | Base pair, grip, SEM buttons, three gear lights |

Gunfighter, STECS Space and any other VKB device without a published lamp map stay on the modifier tabs.
- LED tests and live rules override selected lights. Power cycling may be necessary to restore native behavior. A successful write cannot confirm what firmware applied.
- Switching screens releases held modifiers and disarms automatic output. After a crash or disconnect, check the controls before flying.
- Telemetry connects to loopback. The passphrase stays in process memory. Settings live beside the source files or in `%APPDATA%\Star Seat Link` for the EXE. These are separate settings locations.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the component structure, tests and Windows build. The build script produces `StarSeatLink.exe` in the project root. Hardware checks are separate from automated tests.

Independent community project. No affiliation with VKB or Cloud Imperium Games. Third-party technical references are listed in the [LED guide](SeatLink/README.md#led-studio).

## License

Project code is available under the [MIT license](LICENSE). Bundled dependencies retain their own licenses. Open the included notices with `StarSeatLink.exe --licenses`. See the [dependency review](SeatLink/notices/README.md) for details.

## Code signing policy

Star Seat Link currently distributes unsigned builds. We have applied to the [SignPath Foundation](https://signpath.org/) program. Both beta executables are unsigned and do not carry a SignPath certificate.

[Felipe Magalhães](https://github.com/DevCornerMagalhaes) maintains the project, reviews changes and approves releases. Signing requests will require manual approval.

## Privacy

Star Seat Link uses local Star Citizen telemetry and connected USB controllers. The passphrase is used in memory to authenticate the local telemetry connection. The app saves modifier mappings and LED settings locally. The application does not send gameplay data or credentials to the project maintainer. Installing dependencies from source requires network access.
