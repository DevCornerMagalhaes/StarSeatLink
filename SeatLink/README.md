# Star Seat Link for Star Citizen and VKB HID


Run Check.cmd first on Windows. It needs no Python. It lists VKB USB devices and opens the Windows controller test panel. No modifier packets are sent.
Experimental Windows bridge. Star Citizen reports your crew role and operator mode. Star Seat Link writes temporary modifier states directly to every connected VKB joystick. The button assignments and optional LED rules stay in VKBDevCfg. No GremlinEx, HidHide, vJoy, VKB-Link, controller profile writes, .cfg loads or gameplay commands. Close previous Seat Bridge and Seat Modes apps. Close VKB-Link before using Star Seat Link output.

## What seven SubSHIFTs mean

Each SubSHIFT is an on/off modifier. Different buttons can watch different modifiers. Multiple buttons can share one. With ButtonS a button follows one selected modifier. Its normal output stays active when other modifiers change. ButtonS is documented for 1–6 and ButtonX for 7. Global SHIFT can separately give a standard button normal, SHIFT 1 and SHIFT 2 outputs. ButtonX can combine SubSHIFT 7 with SHIFT 1 for four combinations. More complex VKB Boolean and Modal Switch logic requires separate configuration. Seven independent modifiers do not automatically give each button seven assignments.

For example, choose the left controller and mark Sub 1 in Mining, then choose the right controller and mark Sub 2 if each stick needs a different industrial layout. Check Send to all sticks when both should receive the same mapping. A button listening to Sub 1 will act the same in every mode that enables Sub 1 on that stick. Use several rows with the same settings for modes that share controls.

## Start and stop

Double-click launchers\Star Seat Link.cmd. On startup, the live app sends a clear request to connected VKB sticks to release any leftover modifiers. Demo mode sends no USB reports. Star Seat Link talks to each VKB joystick over HID output report 0x58. It does not start VKB-Link.

The window is HTML in Microsoft Edge WebView2, without a local web server. engine.py holds the state and modifier output, lights.py the LED rules, web.py the window and web/ its page. SeatLink\Classic.cmd opens the previous Tkinter window. Both use the same saved files and only one can run at a time. Demo.cmd shows sample data and neither writes to the controllers nor saves settings.

## Sharing

Run launchers\Build exe.cmd to create StarSeatLink.exe in the project folder, a single file that needs no Python. It needs 64-bit Windows and the Microsoft Edge WebView2 Runtime, which Windows 11 includes. Personal settings are not bundled. The exe keeps them in %APPDATA%\Star Seat Link, separate from the ones used when running from source. StarSeatLink.exe --demo opens the demo.

## All connected controllers

Manual and Star Citizen both use a dropdown of currently plugged controller names, or Send to all sticks. Unplugged controllers leave the list. USB detection cannot confirm that firmware applied a command. The [LED map list](../README.md#led-maps) names the product IDs that LED studio can edit.

## Manual

Release controls before testing. Choose a plugged controller, or check Send to all sticks. Click once to hold, again to clear or click another modifier to replace the entire bitmap. This can override physical modifiers. Escape releases held output. Switching tabs and closing Star Seat Link also request a release. A failed clear is retried when the controllers return. Verify normal button behavior after any disconnect or crash.

Numbers are raw. The right stick test associated raw SubSHIFT 4 with native SubSHIFT 3. Verify each mapping by button output before relying on it. No offset is applied. LED effects require controller-side rules.

## Star Citizen

Enable local game telemetry, keep telemetry actions off and enter your passphrase on the Star Citizen tab. Connect uses local gRPC on 127.0.0.1 port 2942. Star Seat Link keeps the passphrase in memory. Start in monitor mode. Choose a plugged controller name in the Stick dropdown to edit that stick. The list updates when a controller is plugged in or removed. Each controller keeps its own saved mapping, so unplugging and plugging it back in restores that stick. Check Send to all sticks to apply the visible grid to every controller. A stick left Off is cleared while another stick can keep its mapping. The grid defaults to all off. Save mappings stores modifiers.json locally. Enable automatic output separately each session.

Pilot defaults to Flight, combat and missile use Combat, gunner defaults to Turret and other crew to Crew. Mining, salvage, scanning and turret override the seated role. Foot includes EVA. See modes.py for the groups. The display also shows the reported role and operator mode.

Automatic requests require 1.5 seconds of stable observations. Unstable, unmatched or stale readings (over two seconds) release previous automatic output. New stable readings can resume output. Loss of every VKB controller disarms automation. Demo.cmd simulates telemetry with output disabled.

Run tests from the project root with .\.venv\Scripts\python.exe -m unittest discover -s SeatLink.

## LED studio

Open launchers\LED Studio.cmd or use the LED studio tab. The dropdown lists only plugged controllers that have a published lamp map, using the detected device name. Saved LED rules stay with that controller PID, so unplugging and plugging it back in restores its lights. Gladiator NXT and Gladiator EVO share the same product IDs and lamp addresses. The EVO R and EVO L with SEM use a drawing. Other mapped controllers use a lamp list. Click a light. The highlight shows the selected lamp. Select a telemetry source, preview states by clicking their names and save the rule locally. Select Unassigned and save to remove it. The gear indicators on a SEM can share one rule. They all receive the same overall gear state.

Some product IDs cover more than one module set. The Lamps menu chooses the attached modules and remembers that choice. The smaller map is the default, so lights that may be absent stay unused until you select them. The supported product IDs are listed in the [LED maps](../README.md#led-maps) section. Gunfighter and STECS Space have no published lamp map here. They still receive modifiers.

The editor shows Star Seat Link rules only. Test 3s sends a temporary HID override for the selected light followed by Off after three seconds. **Off can leave the native event overridden until a controller power cycle.** Test outside gameplay. No profile or calibration is written. The normal configuration cannot be read from the override report.

After connecting telemetry in Star Citizen, enable live LEDs separately for each controller. This works independently of modifier output. Automatic modifier output still disarms when changing tabs. Set up lighting first. No lights are assigned by default. A previously driven light receives Off when data is unknown or older than two seconds. Stop all also ends any physical test. Delivery and physical color are unconfirmed. If USB is disconnected, check the lights before re-enabling.

Air at character reports breathable_atmosphere around the actor. Ship atmosphere indicates positive or zero atmospheric_density at the ship. Density does not indicate breathable oxygen. Ship lights, VTOL, gear, landed status and seat modes use separate fields. A missing reading is unavailable.

Technical references include [MobiFlight LED support](https://docs.mobiflight.com/game-controllers/vkb/led-support/), [VKB report format](https://github.com/MobiFlight/MobiFlight-Connector/tree/300c1c4434a3adee62b7823109fb4bbe41cfd708/src/MobiFlightConnector/MobiFlight/Joysticks/VKB), [device definitions](https://github.com/MobiFlight/MobiFlight-Connector/tree/300c1c4434a3adee62b7823109fb4bbe41cfd708/src/MobiFlightConnector/Joysticks/vkbsim) and [pyvkb override limitations](https://github.com/ventorvar/pyvkb/blob/master/vkb/led/__init__.py).

The left red and right blue base lights have separate rules. Both share address 0 in the MobiFlight transport definition. Star Seat Link combines their requested states into one report, using the combined color mode when both are active. Independent flashing uses software timing. Testing or overriding one base light can affect the other. Test both base lights checks simultaneous operation on the selected controller.

Select either base light. With Link base lights to one source checked, choose the telemetry source and click the red and blue dots separately for each state. Both dim means Off. Both lit requests both lights. Click a state to preview, then Save base pair. Uncheck Link to configure a separate source and pattern for each light, saving each with Save LED. Both sets of saved rules are retained per controller. Saving a base rule selects the active mode.
