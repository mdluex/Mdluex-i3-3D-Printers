# Mdluex i3 Firmware

This repository contains the firmware configurations for the **Mdluex i3** 3D printer.

**🚀 Recommendation: Klipper is the recommended firmware for the Mdluex i3 due to its advanced features, ease of configuration, and input shaping capabilities.**

However, full support for **Marlin 2.1.3** (stable) is also provided for those who prefer it.

## Hardware Specifications

*   **Printer Model**: Mdluex i3
*   **Build Volume**: 230 x 210 x 210 mm
*   **Display**: RepRapDiscount 2004 Smart Controller
*   **Extruder**: Bowden, 0.4 mm brass nozzle, 1.75 mm filament
*   **Rods**: Metal (upgraded) - allows 3500 mm/s² acceleration
*   **Y motor**: Japan Servo KH42KM2R001, 0.9° (400 steps/rev), GT2 20T pulley
*   **Probe**: Fixed probe on Z-MIN (Offsets: X 30, Y 10, Z 4.075)
*   **Bed Tramming**: Supports "Screws Tilt Adjust" (Corner leveling)

### ⚠️ Known issue: worn right Z lead-screw nut (2026-12-03)
The brass nut on the **right Z lead screw is worn**, so the screw wobbles inside it. Every fast Z move rattles the right end of the X gantry.
On the "Angry Duck" print, the old Z-hop (0.4 mm on every retraction, ~1000 hops in the head layers) made a loud knocking sound. It tore the outer wall on the right (+X) side of the head, leaving a long vertical gap.
The G-code at that spot was clean (no seam, retraction or support there), so the cause was mechanical.

Workarounds until a **new nut** is fitted:
*   **Z-hop reduced 0.4 → 0.2 mm, and only over top surfaces** (`retract_lift_enforce = Top Only`) in both Orca printer profiles.
*   Travel avoids crossing walls (`reduce_crossing_wall`), so the nozzle stays inside the part.
*   Z is already limited in Klipper (`max_z_velocity: 10`, `max_z_accel: 100`).
*   Keep the lead screw greased, and check that the nut's mounting screws in the X-end are tight.

After the new nut is fitted, Z-hop can go back to 0.4 mm on all surfaces if travel over tall parts needs it.

### Shared calibration values (Klipper and Marlin use the same numbers)

| Setting | Value |
|---|---|
| Steps/mm (X / Y / Z / E) | 100 / 159.40 / 800 / 103.23 |
| Max speed / accel | 300 mm/s / 3500 mm/s² |
| Input shaper | X 80 Hz, Y 45 Hz (MZV on Klipper, ZV on Marlin) - confirmed by test cubes |
| Pressure advance / Linear Advance K | 0.3 (PLA - confirmed by an A/B test cube; 0.82 caused layer banding) |
| Hotend PID (Kp / Ki / Kd) | 11.717 / 0.898 / 38.225 (re-tuned with `PID_TUNE_HOTEND`, part fan on) |
| Part fan max | 80 % (`max_power: 0.8` / `FAN_MAX_PWM 204`) - stops the fan out-cooling the heater |
| Bed PID (Kp / Ki / Kd) | 44.952 / 1.946 / 259.595 |
| Bed mesh | 5 x 5 (bicubic on Klipper, bilinear on Marlin), fade 1-10 mm |
| Park position (pause / end) | X10 Y140 (bed stays inside the frame) |

---

## 📂 1. Klipper Firmware (Recommended)

Configurations are located in the `Klipper/klipper cfg/` directory.

### Option A: RAMPS 1.4 (`ramps_klipper.cfg`) - currently running on the printer
*   **Drivers**: **DRV8825**
*   **Jumpers** (MS1/MS2/MS3): X, E = **1/16** (MS3 only) · Y = **1/16** (all three - this driver needs all three for 1/16) · Z = 800 steps/mm.
    If you change a jumper, change the matching `microsteps:` value.
*   **Rotation Distance**: X: 32, Y: 40.15 with `full_steps_per_rotation: 400` (0.9° motor), Z: 8 (at 32 microsteps), E: 31

### Option B: BTT Octopus v1.1 (`octopus_klipper.cfg`)
*   Same motion, macros and calibration as RAMPS - only pins and drivers differ.
*   **Drivers**: **TMC2226** (TMC2209 compatible), UART, 0.800 A, spreadCycle.
*   **Microsteps**: **32** (Interpolated to 256).
*   Before first use: set your `serial:` ID and check `sense_resistor` (0.110 on most BTT modules).

### Features (both boards)
*   **`START_PRINT`**: heats bed with the nozzle lifted to Z50 (away from bed heat), adaptive 5x5 mesh
    (only where the parts are), heats nozzle while parked high, then purges.
    Speed and flow are left at 100% - **the slicer controls speed**.
*   **Exclude objects**: cancel a single failed part from Mainsail.
*   **Safe `PAUSE` / `RESUME` / `CANCEL_PRINT` / `M600`** with park at X10 Y140, filament runout sensor, beeper.
*   **Calibration macros**: `PID_TUNE_HOTEND TEMP=225` (part fan ON), `PID_TUNE_BED TEMP=60`, `SCREWS_TILT`, `G29`.
*   **Manual speed macros**: `SPEED_100`, `SPEED_200`, `SPEED_TOGGLE` (testing only).
*   **Retraction 3.0 mm @ 35 mm/s, +0.05 mm extra on restart, seam gap 0 %** (Orca retraction test) - same value in the Orca printer profiles and `[firmware_retraction]`.

### How to Use
1.  Navigate to `Klipper/klipper cfg/`.
2.  Copy the content of your board's `.cfg` file to `printer.cfg` on your Raspberry Pi.
3.  Restart Klipper, Home (`G28`), and Calibrate Probe (`PROBE_CALIBRATE`).

### Calibration order after a new install
1.  `PID_TUNE_HOTEND TEMP=225` then `SAVE_CONFIG`
2.  `SCREWS_TILT` and adjust the bed screws, then check the Z offset
3.  Orca → Calibration → **Max flowrate** → set the filament's max volumetric speed
4.  Orca → Calibration → **Pressure Advance** (pattern)
5.  Orca → Calibration → **Flow rate**
6.  Orca → Calibration → **Input shaping frequency** (or an ADXL345 with `SHAPER_CALIBRATE`)

Backups of the live printer config are kept in `Klipper/backups/`.

---

## 🎛️ 2. Orca Slicer Profiles

Located in: `profiles/`

| Folder | Printer preset | Firmware |
|---|---|---|
| `profiles/Klipper/` | `Mdluex MK3S - Klipper 0.4 nozzle` | Klipper (calls `START_PRINT` / `END_PRINT`) |
| `profiles/Marlin/` | `Mdluex MK3S - Marlin 0.4 nozzle` | Marlin 2.1.3 (full start/end G-code, `M600`, LA via `M900`) |

Each folder contains the printer, the filament (`Generic PLA @Mdluex`: 225 °C, flow 1.016, 9 mm³/s, PA 0.3 (all confirmed by test cubes); bed 65 °C, minimum layer time 6 s)
and all process profiles:

| Process | Layer | Use | Outer / inner wall | Infill |
|---|---|---|---|---|
| `0.12mm Fine @Mdluex` | 0.12 | Small detailed parts | 50 / 90 mm/s | 15% gyroid, 3 walls |
| `0.16mm Quality @Mdluex` | 0.16 | Visible parts | 60 / 110 mm/s | 15% gyroid, 3 walls |
| `0.20mm Standard @Mdluex` | 0.20 | Everyday, strong | 60 / 100 mm/s | 15% gyroid, 3 walls |
| `0.20mm Speed @Mdluex` | 0.20 | Fast prints | 80 / 200 mm/s | 15% crosshatch, 2 walls |
| `0.24mm Speed @Mdluex` | 0.24 | Faster | 80 / 180 mm/s | 15% crosshatch, 2 walls |
| `0.28mm Speed @Mdluex` | 0.28 | Drafts | 80 / 160 mm/s | 15% crosshatch, 2 walls |

All layer heights are multiples of 0.04 mm (one full Z motor step on the TR8x8 screw) for even layers.
Speed is limited automatically by the filament's max volumetric speed (9 mm³/s, measured with the Orca max-flow test), so the hotend never under-extrudes.
Top surfaces: monotonic lines, one top wall, 1500 mm/s² accel. Outer walls: max 80 mm/s at 1500 mm/s² on every profile, which keeps curved surfaces smooth.
Seams: **aligned**, with a **scarf seam** on smooth curves for outer and inner walls (corners keep a normal hidden seam). The scarf seam is 10 mm long, 35 mm/s, start height 10 %. Each outer loop ends with a small inward wipe ("wipe on loops") so the retraction happens inside the wall, not on the surface.
Z-hop: **reduced 0.4 → 0.2 mm, only over top surfaces**, and travel avoids crossing walls (see the worn right Z nut issue under Hardware Specifications).
Supports: **tree, Default (Grid/Organic) style**, top/bottom gap = **at least 0.3 mm, rounded up to whole layers** (0.36 mm on 0.12 layers, 0.32 on 0.16, **0.40 on 0.20**, 0.48 on 0.24, 0.56 on 0.28), 0.5 mm XY gap for easy removal. The Default style always rounds the gap to whole layers (0.3 mm became 0.4 in Orca but 0.2 in Bambu Studio), so the gap is set to exact layer multiples; measured in the G-code of Orca, Bambu Studio and Anycubic Slicer Next: 0.4 mm on 0.2 layers, 0.36 mm on 0.12 layers. A one-layer gap (0.2 mm) made the supports weld on at 225 °C; tree hybrid can keep an exact 0.3 mm if the 0.4 mm gap leaves the undersides too rough.

**Compared with the Anycubic Kobra S1 profiles (Anycubic Slicer Next):** the S1 process settings are almost the same as ours, because both come from the same Bambu/Orca defaults (walls, shells, overhang speeds, supports, brim, cooling). The S1's better quality comes from its hardware: CoreXY, direct drive (0.8 mm retraction, PA 0.035), 20 000 mm/s² with input shaping, and stronger cooling. Those values do not transfer to a Bowden i3. Taken from the S1: scarf seam details, extra perimeters on overhangs, a longer minimum layer time (20 mm/s minimum speed) so small tops and tips cool. The S1 uses 12 s; we use **6 s**. On the Kratos test model 12 s took 60 min, 6 s takes 45 min and 4 s took 40 min, because each extra second slows every small layer. Kept ours: 225 °C / flow 1.016 / PA 0.3 / 3 mm retraction (tested on this printer), bed 65 °C (S1: 55 °C), and support gap 0.25 mm (S1: 0.18 mm, which only works with its stronger cooling).

**Minimum layer time: 6 s (default) or 12 s (quiet, best quality).** Both were test printed with the Kratos model (0.20mm Speed):

| Minimum layer time | Kratos print time | Result |
|---|---|---|
| **6 s** (profile default) | ~45 min | Almost the same quality as 12 s |
| **12 s** | ~60 min | **Perfect quality, and noticeably quieter** (the printer moves slower on small layers), but slower |

For a showpiece, or when noise matters, set *Filament → Cooling → Slow printing down for better layer cooling → Layer time* to **12 s** for that print.

### Install in any Orca-based slicer: the "Mdluex" printer brand (recommended)
`profiles/vendor/` holds a complete printer brand, **Mdluex → Mdluex i3 Klipper / Mdluex i3 Marlin** (one printer model per firmware, so both show in the printer list), like the built-in Prusa or Anycubic brands. It brings its **own printer picture, PEI bed model and logo bed texture**, and does not depend on any other brand:

| Type | Presets |
|---|---|
| Printer | `Mdluex i3 Klipper` and `Mdluex i3 Marlin`, each with **0.25 / 0.4 / 0.6 / 0.8 nozzle** variants |
| Process, 0.4 nozzle (tested) | `0.12mm Fine`, `0.16mm Quality`, `0.20mm Standard`, `0.20mm Speed` (default), `0.24mm Speed`, `0.28mm Speed` (all `@Mdluex i3`) |
| Process, 0.25 nozzle | `0.08mm Fine`, `0.12mm Standard` (default), `0.16mm Draft` (`@Mdluex i3 0.25 nozzle`) |
| Process, 0.6 nozzle | `0.24mm Standard` (default), `0.32mm Speed`, `0.40mm Draft` (`@Mdluex i3 0.6 nozzle`) |
| Process, 0.8 nozzle | `0.32mm Standard` (default), `0.40mm Speed`, `0.48mm Draft` (`@Mdluex i3 0.8 nozzle`) |
| Filament | `Mdluex PLA @Mdluex i3` (all nozzles) |

The 0.4 mm processes are the tested ones. The other nozzles reuse them (0.08/0.12/0.16 from Fine/Quality/Standard, the larger ones from Standard/Speed/Draft) with layer heights for that nozzle: multiples of 0.04 mm (one Z step), at most 75 % of the nozzle, first layer 0.16 / 0.32 / 0.40 mm, support gaps at least 0.3 mm in whole layers. Line widths are % of the nozzle, so they scale by themselves. These nozzle variants are **not test printed yet**. The 9 mm³/s flow limit of the hotend still applies, so 0.8 mm is not faster than 0.6 mm.
**Defaults in every slicer:** 0.4 mm nozzle (listed first), **0.20mm Speed @Mdluex i3** process, **Textured PEI Plate** (`default_bed_type`).
Only the Mdluex processes are listed: the printers no longer carry Prusa's `printer_notes` keywords, which made Orca also show the Prusa `@MK3S` processes.
**Print host:** the Klipper printers send G-code to Moonraker at `http://mdluexi3.local:7125` (host type *OctoPrint*, which Moonraker understands) and open Mainsail at `http://mdluexi3.local` as the device page, in every slicer. The Marlin printers have no host.

**Install:** close your slicers, double-click **`profiles/install_slicer_profiles.bat`** and accept the administrator prompt. The installer:
1.  Finds every Orca-based slicer on the PC: Orca Slicer, Bambu Studio, Anycubic Slicer Next, Elegoo Slicer, Snapmaker Orca, QIDI Studio, Creality Print 6 and other Orca / Bambu Studio forks (from the Windows install list and from slicer data folders in `%APPDATA%`).
2.  Lists them and asks which ones to install into (for example `1,3`, or `A` for all), then **which firmware your printer runs** (`K` Klipper, `M` Marlin, `B` both); only that printer is installed. PrusaSlicer is listed as **not supported**: it is not Orca-based and uses a different profile format.
3.  Copies the brand into each chosen slicer's `resources\profiles\` (so it appears in the *Add printer* list) and its data folder's `system\` (so it loads), choosing the right version for that slicer:
    *   **Settings:** `vendor/orca/` (all settings) for Orca Slicer and its forks; `vendor/compat/` for other Orca-based slicers such as Anycubic Slicer Next (same settings, but fuzzy skin `none`: those slicers show Orca's newer `disabled_fuzzy` as an *enabled* fuzzy skin option, and Anycubic really printed with it); `vendor/bambu/` for Bambu Studio and its forks, which cannot read some Orca-only values. That version changes only these: arc fitting `disabled` → `0`, fuzzy skin `disabled_fuzzy` → `none`, crosshatch infill → grid, support ironing `rectilinear` → `zig-zag`, G-code flavor → `marlin` (Klipper understands Marlin's acceleration commands), line widths % → mm; scarf seams are left to Bambu Studio's default. Start / end G-code, bed size, host and every other setting are kept.
    *   **Bed texture:** Orca maps the texture onto the 230 × 210 mm printable area; Bambu Studio and Anycubic stretch it over the whole PEI sheet and draw their own grid, so they get `Mdluex i3_texture_full_bed.svg` (logo only, placed with the sheet's 10 mm margins and front tab).
    *   **Printer picture:** Bambu Studio takes printer pictures from `resources\images\printer_preview_<model id>.png`, so the installer adds `printer_preview_Mdluex-i3-Klipper.png` / `-Marlin.png` there (104 × 104).
4.  Puts back the original Prusa MK3S picture if an older version of these profiles had replaced it.

Then, in each slicer: open the printer list → *add / edit printers* → brand **Mdluex** → tick **Mdluex i3 Klipper** and/or **Mdluex i3 Marlin** with the nozzles you use → confirm, and pick `Mdluex i3 Klipper 0.4 nozzle` (or Marlin). The default process is **0.20mm Speed @Mdluex i3**, the one used for the test prints.
*   **Remove:** run `install_slicer_profiles.bat -Uninstall` (or type `U` in the menu).
*   **Without questions:** `install_slicer_profiles.bat -Targets A -Firmware klipper` (`klipper`, `marlin` or `both`).
*   **After a slicer update**, run the installer again if the Mdluex brand is missing.
*   **Identical to the tested profiles (Orca Slicer 2.5.1):** every setting matches the `@Mdluex` presets (only the filament values are stored once instead of once per extruder type), and the Kratos test model slices to the same time: 0.20mm Speed 45 min 7 s, 0.20mm Standard 52 min 4 s, Marlin 0.20mm Standard 52 min 58 s (all six processes checked the same way).
*   All 15 processes slice with their nozzle in Orca Slicer 2.5.1, Bambu Studio 2.9 and Anycubic Slicer Next 2.0 (command-line test on a 20 mm cube). The slicers are different engines, so their times differ a little.

**Rebuilding the brand after changing a profile:** edit the presets in `profiles/Klipper` / `profiles/Marlin`, import them into Orca Slicer, then run `python profiles/tools/build_vendor.py`. It asks Orca Slicer for the full settings of every preset (the repo presets only store the differences from Orca's Prusa MK3S) and rewrites `profiles/vendor/orca` and `profiles/vendor/bambu` (the Bambu version needs Bambu Studio installed).

### Bed model, texture and printer picture (`profiles/bed/`)
*   `Mdluex_i3_bed.stl`: the real PEI sheet (230 × 230 mm plus the front tab), centred on the 230 × 210 mm printable area.
*   `Mdluex_i3_texture.svg`: 10 mm grid (50 mm lines thicker) with the Mdluex logo in the centre. The logo's dark parts are light grey so they show on the dark sheet.
*   `Mdluex_i3_cover.png`: 240 × 240 picture of the printer.

The Mdluex brand includes these three files, so nothing else is needed. The older Orca presets below use the bed files through absolute paths (`bed_custom_model` / `bed_custom_texture`, written with forward slashes because Orca strips backslashes) pointing to `C:/Users/mdlue/AppData/Roaming/OrcaSlicer/mdluex_bed/`.

### Older Orca presets (`profiles/Klipper`, `profiles/Marlin`)
These are the source of the brand. They inherit from Orca's built-in **Prusa MK3S 0.4 nozzle** profiles, so they only work in Orca Slicer, show the Prusa picture, and need the Prusa vendor enabled.
*   **Bundle**: Orca → File → Import → **Import Configs...** → select the `.orca_printer` file.
*   **Or individual files**: same menu, select the `.json` files in `printer/`, `filament/` and `process/`.

---

## 🔌 3. Klipper Wi-Fi Autopilot Plugin

Located in: `Klipper/klipper_tools/wifi_autopilot/`

This plugin ensures your printer is always connected. If Wi-Fi is lost, it creates a hotspot (`Klipper-Setup`) to allow you to reconnect easily.

### Features
*   **Auto-Hotspot**: Activates when offline (open network by default)
*   **Captive Portal**: Web UI at `http://10.42.0.1:8888` to scan & connect
*   **LCD Status**: Shows Wi-Fi status on your printer display (via M117)

### Hotspot Details
*   **SSID**: `Klipper-Setup`
*   **Password**: None (open network) - can be set in script config

### How to Install
(Requires SSH access to your Pi)

```bash
mkdir -p ~/wifi_autopilot && cd ~/wifi_autopilot
wget https://raw.githubusercontent.com/mdluex/Mdluex-i3-3D-Printers/main/Klipper/klipper_tools/wifi_autopilot/install.sh
wget https://raw.githubusercontent.com/mdluex/Mdluex-i3-3D-Printers/main/Klipper/klipper_tools/wifi_autopilot/wifi_autopilot.py
chmod +x install.sh && ./install.sh
```

### How to Uninstall
```bash
cd ~/wifi_autopilot
wget https://raw.githubusercontent.com/mdluex/Mdluex-i3-3D-Printers/main/Klipper/klipper_tools/wifi_autopilot/uninstall.sh
chmod +x uninstall.sh && ./uninstall.sh
```

---

## ⚙️ 4. Marlin Firmware (Legacy)

The Marlin configuration is located in the `Marlin/` directory.

Upgraded to **Marlin 2.1.3 stable** (from 2.1.3-beta3). Kept in sync with the Klipper RAMPS config (same steps/mm, PID, probe offset, input shaping and accel - see the table above).
`Marlin/Marlin/config.ini` is applied at build time, so it is the main source; `Configuration.h` / `Configuration_adv.h` hold the same values.

### Key Features
*   **Input Shaping** (X 80 Hz, Y 45 Hz) and **Linear Advance** (K 0.3)
*   **Bilinear 5x5 mesh** with 10 mm fade, **Bed Tramming / Screws Tilt Adjust**
*   **Z Probe Offset Wizard**, **Babystepping**
*   **Filament change (`M600`)** and pause park at X10 Y140

### How to Build
1.  Open the `Marlin/` folder in VSCode.
2.  Use **Auto Build Marlin**.
3.  Build environment `mega2560` for `RAMPS_14_EFB` (or target board).
4.  After flashing: `M502` then `M500` to load the new defaults into EEPROM.

---

## Credits
*   Marlin Firmware: [https://marlinfw.org/](https://marlinfw.org/)
*   Klipper Firmware: [https://www.klipper3d.org/](https://www.klipper3d.org/)
