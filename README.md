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
Supports: **organic tree**, top/bottom gap = 1.25 × layer height, 0.5 mm XY gap for easy removal. Brim-to-object gap 0.2 mm. Extra perimeters on steep overhangs.

**Compared with the Anycubic Kobra S1 profiles (Anycubic Slicer Next):** the S1 process settings are almost the same as ours, because both come from the same Bambu/Orca defaults (walls, shells, overhang speeds, supports, brim, cooling). The S1's better quality comes from its hardware: CoreXY, direct drive (0.8 mm retraction, PA 0.035), 20 000 mm/s² with input shaping, and stronger cooling. Those values do not transfer to a Bowden i3. Taken from the S1: scarf seam details, extra perimeters on overhangs, a longer minimum layer time (20 mm/s minimum speed) so small tops and tips cool. The S1 uses 12 s; we use **6 s**. On the Kratos test model 12 s took 60 min, 6 s takes 45 min and 4 s took 40 min, because each extra second slows every small layer. Kept ours: 225 °C / flow 1.016 / PA 0.3 / 3 mm retraction (tested on this printer), bed 65 °C (S1: 55 °C), and support gap 0.25 mm (S1: 0.18 mm, which only works with its stronger cooling).

**Minimum layer time: 6 s (default) or 12 s (quiet, best quality).** Both were test printed with the Kratos model (0.20mm Speed):

| Minimum layer time | Kratos print time | Result |
|---|---|---|
| **6 s** (profile default) | ~45 min | Almost the same quality as 12 s |
| **12 s** | ~60 min | **Perfect quality, and noticeably quieter** (the printer moves slower on small layers), but slower |

For a showpiece, or when noise matters, set *Filament → Cooling → Slow printing down for better layer cooling → Layer time* to **12 s** for that print.

### Bed model, texture and printer picture (`profiles/bed/`)
*   `Mdluex_i3_bed.stl`: the real PEI sheet (230 × 230 mm plus the front tab), centred on the 230 × 210 mm printable area.
*   `Mdluex_i3_texture.svg`: 10 mm grid (50 mm lines thicker) with the Mdluex logo in the centre. The logo's dark parts are light grey so they show on the dark sheet.
*   `Mdluex_i3_cover.png`: 240 × 240 picture of the printer.

Orca stores the bed model and texture as **absolute file paths** in the printer preset (`bed_custom_model`, `bed_custom_texture`), and the `.orca_printer` bundles store only those paths, not the files. The presets point to `%APPDATA%\OrcaSlicer\mdluex_bed\`. On another PC, copy the two files there (same user name), or re-select them in *Printer settings → Basic information → Printable space → Bed custom model / Bed custom texture*.
Orca takes a printer's picture only from the built-in vendor profile (`Prusa MK3S_cover.png`), so a user preset cannot carry its own picture. To show the Mdluex picture, overwrite that file (needs an administrator PowerShell; an Orca update puts the original back, so run it again after updating):

```powershell
Copy-Item "$env:USERPROFILE\Desktop\Marlin-2.1.3-b3\profiles\bed\Mdluex_i3_cover.png" "C:\Program Files\OrcaSlicer\resources\profiles\Prusa\Prusa MK3S_cover.png" -Force
esources\profiles\Prusa\Prusa MK3S_cover.png" -Force
```


### How to Import
*   **Bundle**: Orca → File → Import → **Import Configs...** → select the `.orca_printer` file.
*   **Or individual files**: same menu, select the `.json` files in `printer/`, `filament/` and `process/`.
*   The presets inherit from Orca's built-in **Prusa MK3S 0.4 nozzle** profiles, so keep the Prusa vendor enabled.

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
