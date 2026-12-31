# Sony α7C (ILCE-7C) Open Plugin Project — `v1.0.1` SD-Boot & Full Bilingual Suite

<p align="center"><a href="README.md">简体中文</a> | <strong>English</strong></p>

> **Official Repository**: **[https://github.com/waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin)**
> **License**: **PolyForm Noncommercial License 1.0.0** (**Strictly noncommercial; mandatory attribution required — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE)**)
> **Supported Body & Firmware**: **Sony α7C Mark I (`ILCE-7C`) + Stock Firmware `Ver. 2.00` ONLY** (`/version.txt == 39119_05.2021111501`)

> [!NOTE]
> **Running firmware `Ver. 2.03`?** Releases in this repository target **`Ver. 2.00` ONLY**. For `Ver. 2.03`, see the [Community Firmware Port](#community-fw203) section below (independently maintained; **never mix files between `Ver. 2.00` and `Ver. 2.03`**).

---

## 📖 About This Project

This is an open-source, SD-card auto-loading plugin suite built exclusively for **Sony α7C Mark I (`ILCE-7C`, stock FW `Ver. 2.00`)**. Without modifying `/usr` or flashing any firmware partition, it unlocks modern in-camera features under the 7th **`Mods`** tab and via direct screen touch:

- 🎨 **Creative Looks & Film Simulations (`LookPicker.mod` v2.3.1)**: Choose from 18 JPEG looks, tune six settings and import `.bin` packs from `SD:/ZVC/`. Convert `.cube` files with the included packager first. Look changes are logged in `SD:/ZVC/LOOK_LOG.TSV`.
- 👆 **Full Native Menu Touch (`MenuTouchFull.mod` v3.5.4)**: Tap or swipe through the main menus, the 12-item `Fn` grid, the lists on the left of the shooting screen and confirmation dialogs.
- 🖥️ **Hardware LCD Color Calibration (`ScreenCal.mod` v2.3.0)**: Pure-hardware VPH display-pipeline correction for the α7C's warm/greenish rear LCD with sRGB D65 presets & 8-axis tuning (**never alters captured JPG / RAW files**);
- 📐 **Framing Masks & Lossless Cropping (`AspectCrop.mod` v1.1)**: 9 custom ratios (incl. `65:24` XPan) plus in-camera frequency-domain lossless JPEG crops saved to `SD:/CROP/`;
- 🔊 **Custom Electronic Shutter Sounds (`ShutterSound.mod` v2.2)**: 3 built-in voices + pitch-preserving volume + SD `/SOUNDS/*.bin` hot-swap (paired with an offline browser converter HTML);
- ⚡ **60 fps Rear LCD Live-View (`RearLcd60fps.mod` v2.2, 🆕 NEW)**: Unlocks true **59.94 fps (NTSC) / 50.00 fps (PAL)** standby rear LCD refresh rate with instant ON/OFF toggle and zero `Backup.bin` writes;
- 🌍 **First Full English `.mod` Edition (1:1 Parity)**: All 6 core stable plugins and optional `OpenGate32.mod` now ship in pure ASCII English builds (`sd-boot-en.zip` / `all-mods-en.zip` / `DEPLOY_FOR_AGENT_EN.md`);
- 🎬 **Optional Advanced Mod: 4K 24p 3:2 Open Gate (`OpenGate32.mod`, contributed by `@jbera123`)**: Packaged separately in **`a7c-open-plugin-v1.0.1-optional-mods.zip`** with mandatory usage guide `README_OpenGate32.md`.

> **🏆 Special Thanks**: Huge gratitude to **`jerry` ([@jbera123](https://github.com/jbera123))** for the upgraded MIT `zvc_fl4.ko` (Issue #2 fix & zero-stack HDR gamma) and `OpenGate32.mod`, **[@niubima948-ctrl](https://github.com/niubima948-ctrl)** for the companion Android app **[CardPick](https://github.com/niubima948-ctrl/CardPick)**, **[@reproducepark](https://github.com/reproducepark)** for `SoftSkinMenu.mod` (PR #5) and the English UI polish & offline English Sound Studio (PR #13, now built into official `v1.0.1`), **[@yyffqq261020-yu](https://github.com/yyffqq261020-yu)** for independently maintaining the **[FW `2.03` community port](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter)**, and all community testers and contributors!

> **Safety Boundary**: Zero firmware-partition writes; drop an empty `A7C_OFF` file in the SD root to bypass temporarily, or run `--mode uninstall` over USB to remove completely.

---

## 📦 Release Format & Transparency Note

`v1.0` hardens the **SD-Card Auto-Boot Shell & `zvc_fl4.ko` kernel module (`Stage 2.3.2`, featuring `jerry / @jbera123`'s two-generation grid bank `vfree()` recycling to permanently fix GitHub Issue #2's 8-swap `-28` limit, Off residual grid clear, and zero-stack Auto HDR/DRO gamma paths)** alongside upgrades across **`ShutterSound.mod` v2.2**, **`ScreenCal.mod` v2.3.0**, **`AspectCrop.mod` v1.1**, and **`LookPicker.mod` v2.3.1** (updated color calibration + `LOOK_LOG.TSV` switch log), introduces **`RearLcd60fps.mod` v2.2 (`Rear LCD 60fps` / `背屏 60fps`)**, and ships the **first full English `.mod` edition** — forming a **6-mod core stable suite** (`130.6 KiB` EN / `130.9 KiB` ZH) with **`MenuTouchFull.mod` v3.5.4**. Optional advanced/experimental mods (**`OpenGate32.mod`** and **`SoftSkinMenu.mod`**) live together in **`a7c-open-plugin-v1.0.1-optional-mods.zip`**. **Existing `v0.3.x` / `v0.4.0` / `v0.5.x` users need NO uninstall and NO Zadig driver reinstall** — run `--mode prepare-sd` + in-place `--mode install --confirm-install` and pull the battery for `>= 30s`!

*(Note: The pure-RAM zero-persistence `v0.2.2-beta` release remains preserved in git tags and [`release/beta-stage1-ram/`](release/beta-stage1-ram/) for users who prefer temporary RAM-only trials.)*

---

## ✨ Key Highlights in `v1.0.1` (Official English UI & Sound Studio Update)

> [!IMPORTANT]
> **🔥 Quick `v1.0.1` Upgrade Highlights**: **`v1.0.1` promotes PR #13 (`@reproducepark`'s polished English labels & offline English `a7c_sound_studio_en.html`) straight into the official source builds!** The 6-file boot shell (`71.7 KiB`) and all 6 Chinese `.mod`s are unchanged — **Chinese `v1.0` users need no update; English `v1.0` users only need `all-mods-en.zip` (SD-only refresh + 30s battery pull, no USB)!** Existing `v0.3.x–v0.5.1` users should grab `sd-boot-en.zip` / `sd-boot.zip` for a full in-place reinstall.

### 📋 Complete `.mod` Filename & Feature Reference (6 Core + 2 Optional Pack Mods + 1 Standalone Experiment)

> Quick lookup for every `.mod` file in `SD:/mods/` (and optional community mods) when upgrading from earlier releases (`v0.2.x` / `v0.3.x` / `v0.4.0` / `v0.5.x`):

| Plugin Filename | Version / Menu Name (EN / ZH) | Core Feature Summary | Packaging / Introduced |
| --- | --- | --- | --- |
| `MenuTouchFull.mod` | `v3.5.4` · `Menu Touch Full` (`11.3 KiB`) | **Full Native Menu Touch** (main menu live model value sync, Tab 1 Page 4 & empty My Menu swipe, 1,500+ draggable popups, `Fn` 12-grid w/ right-col fix, left-side lists in shooting and Fn modes, & confirm dialogs) | Bundled (`v0.5.1+`) |
| `LookPicker.mod` | **`v2.3.1`** · `Look Picker` (`61.4 KiB`) | **Real-time Creative Looks & film simulations** (updated 18-look calibration, `SD:/ZVC/LOOK_LOG.TSV` switch log, removed `/dev/mmca*` fallback, capped log, overlay mutex, unlimited `/ZVC/` swaps) | Bundled (**Upgraded in `v1.0`**) |
| `AspectCrop.mod` | **`v1.1`** · `Aspect Crop` (`26.3 KiB`) | **Framing Masks & Lossless MCU Cropping** (eliminated cross-tick handles blocking unmount/shutdown, fixed cross-folder auto-crop & dirty-flag redraw; 9 ratios to `SD:/CROP/`) | Bundled (**Hardened in `v1.0`**) |
| `ShutterSound.mod` | **`v2.2`** · `Shutter Sound` / `快门音效` (`13.9 KiB`) | **Custom Electronic Shutter Sounds** (fixed `GEN_Label` overflow / 42-slot vtable, removed global semaphore GOT hook deadlock; 3 voices + pitch-preserving volume + `SD:/SOUNDS/*.bin`) | Bundled (**Hardened in `v1.0`**) |
| `ScreenCal.mod` | **`v2.3.0`** · `Screen Cal` / `屏幕校色` (`16.8 KiB`) | **Hardware LCD Color Calibration** (zero idle VPH MMIO, clock-gate & zero-reset protection, EVF/LCD snapshot validation + sRGB D65 / `[RGB]` 8-axis drag; zero effect on captured JPG/RAW) | Bundled (**Hardened in `v1.0`**) |
| `RearLcd60fps.mod` | **`v2.2`** · `Rear LCD 60fps` / `背屏 60fps` (`944 B`) | **60 fps Rear LCD Live-View** (true 59.94 fps NTSC / 50.00 fps PAL standby across High/Standard & Battery/USB, instant toggle, zero `Backup.bin` writes) | Bundled (**New in `v1.0`**) |
| `OpenGate32.mod` | **MIT** · `OpenGate 3:2` (`6.9 KiB`) | **OpenGate 3:2** (`@jbera123`; 4K 24p NTSC 4000-line readout + 3:2 preview + SAR 27:32 + `tkhd` 3840×2560, pure RAM) | **Optional** (`optional-mods.zip`, w/ `README_OpenGate32.md`) |
| `SoftSkinMenu.mod` | PR #5 · `Soft Skin Menu` (`288 B`) | Unlocks hidden stock Soft Skin Effect menu at Camera Settings 1 (14/14) for still JPEGs (set back to Off before removing) | **Optional** (`optional-mods.zip`, not bundled by default) |
| [`NativeT.mod`](experimental/remote_transfer_fw200/README.md) | Community experiment (`16,864 B`) | Read SD files while controlling the camera over USB with a Remote Transfer capable app | **Standalone**, starts OFF |

### 0. `v1.0` Full-Stack Stability Overhaul & Stage 3 Plugins
- **New `RearLcd60fps.mod` (`背屏 60fps`, v2.2) — True 60 fps Standby Rear LCD Live-View**:
  - Unlocks native **59.94 fps (NTSC) / 50.00 fps (PAL)** standby Live-View refresh rate on the Sony α7C Rear LCD across both High and Standard Display Quality and both Battery and External USB/AC power (matching EVF and half-press AF smoothness).
  - Toggling **`Rear LCD 60fps`** ON or OFF from the `Mods` tab takes effect **immediately** upon returning to Live-View without EVF eye-sensor cycling. Pure RAM interception (`944 B`), zero `Backup.bin` writes, zero SMOD hook conflicts (slightly higher standby power draw while ON).
- **New `OpenGate32.mod` (`OpenGate 3:2`, contributed by `jerry / @jbera123`) — 4K 24p 3:2 Open Gate**:
  - Reads out the full 3:2 sensor height (4000 lines) in 4K 24p NTSC squeezed into 3840×2160 with 3:2 rear LCD preview, H.264 SAR 27:32 signaling, and a resident `libmpr.so` MP4 `tkhd` 3840×2560 hook. Single-click `--action` + `FSL1` live status bar, zero `/tmp_bt` logs by default, zero `Backup.bin` writes.
  - **⚠️ Important Usage Notes**: (1) **ILCE-7C FW 2.00 + 4K 24p NTSC ONLY** (PAL 4K 25p not supported); (2) Toggle only in **Full-Frame photo Live-View** (compatible with High/Standard Display Quality, EVF & `RearLcd60fps`; APS-C shows `Need FF xx`, Movie/Playback shows `Need Photo xx` or `P to OFF xx` with zero writes/MMIO); (3) **Warm power-cycle rule**: turn OpenGate OFF in photo mode before powering down; if powered off while ON, do **not** press record directly after booting — switch to Full-Frame photo mode and click once (`OFF(130)` restores stock cleanly), then click again for `3:2 ON`; (4) Pure RAM; the resident `libmpr.so` `tkhd` hook stays until a `>= 30s` battery pull.
- **`LookPicker.mod` v2.3.1 (Updated Color Calibration + `SD:/ZVC/LOOK_LOG.TSV` Switch Log)**:
  - Ships updated α7C 18-look calibration data; when `SD:/ZVC/` already exists, closing the panel after an effective change appends an 11-column TSV row to `SD:/ZVC/LOOK_LOG.TSV` (zero writes while browsing/tuning, 64 KiB auto-rotation, never creates `/ZVC/`, fail-silent for external EXIF-matching photo tools).
- **`v1.0` Kernel & Boot-Shell Highlights (`71.7 KiB`)**:
  - Upgraded MIT `zvc_fl4.ko` with two-generation grid bank `vfree()` recycling (30+ consecutive `/ZVC/` ↔ default swaps verified with zero `-28`), active zeroed 3D grid clear on `Off`, zero-stack preview/photo gamma (Auto HDR/DRO verified), plus hardened `mlv2_guard` (`SIGSTOP`/I-Cache/D-state timeout), `a7c_bootd` (atomic `boot.guard`/shutdown check), and `core.bin` (atomic hook write order, AAPCS 8-byte stack alignment, Bluetooth `/tmp_bt` re-sync, log cap).
- **`ScreenCal` v2.3.0 (Hardware Matrix Fix + `[RGB]` 8-Axis Tuning + Zero Idle MMIO)**:
  - **Hardware 3×3 Matrix Color-Cast Fix**: Corrected column-major (`M^T`) VPH register packing so saturation tuning (`-10..+10`) preserves the neutral white point without green/magenta shifts and built-in presets no longer render white walls pinkish (pure RAM — **never touches `/setting/Backup.bin` and never alters captured JPG/RAW image colors**; battery pull restores 100% stock display);
  - **New sRGB D65 Reference Presets (Zero Black Crush)**: Switched all presets to pure subtractive white balance (`<= 512` row sum). Default cold-boot preset is now `01 sRGB Std` (flat 1-D LUT, zero shadow crush), alongside `02 sRGB Soft` (gentle gamut containment + soft curve), `03 Natural`, `04 Outdoor` and `00 Stock`. Status shows `Active` / `Recom.`. Tap `Compare` (`Back` while comparing) to compare with the original display or `Reset` to restore the preset.
  - **New Independent `[RGB]` Tab & 8-Axis Fine-Tuning**: Expanded `[Tune]` (`Warmth / Tint / Saturation -10..+10`, finer `Contrast -8..+8`) and added a 3rd `[RGB]` tab (`Red / Green / Blue -15..+15` + `Luma -10..+10` with highlight-safe dimming/lifting), accessible with a single Left press or touch, guarded across all 3 matrix diagonals and 1-D LUT in both Live View and Playback;
  - **75% Translucent Pure-Gray Glass UI & Continuous Drag Touch**: Redesigned into a compact, zero-tint achromatic gray (~75% transparent) floating rail shifted `18 px` inward from the right bezel with taller top tabs, continuous per-frame touch polling, and horizontal drag adjustment along slider rows; rear LCD only by default with automatic stock EVF restoration.
- **`MenuTouchFull` v3.5.4 (Live Model Value Sync + `Fn` / Left-Side Lists / Confirm Dialogs)**:
  - **Main Menu Live Model Sync**: Syncs native menu state & page models across touch tab switches, horizontal swipes, and page-dot taps (plus cross-tab mode prep), fixing stale right-column & popup values along with Tab 1 Page 4 & empty My Menu swiping and bounded async/busy touch guards;
  - **`Fn` Right-Column Fix, Shooting Left Lists & Confirm Dialogs**: Resolves right-column `Fn` grid deadzones (`slot 5` / `slot 11`) on LCD/EVF, adds touch/drag-scroll support for shooting & `Fn` left vertical lists, and unifies safe 2-tap confirm across Delete, Format, Reset, and Caution dialogs (yielding cleanly when custom overlay rails are open).
- **`AspectCrop` v1.1 (Custom Framing Masks & Lossless MCU Cropping)**:
  - **9 Custom Framing Ratios**: `17:6`, `65:24` (Hasselblad XPan, default), `2.39:1`, `2.35:1`, `21:9`, `7:6`, `5:4`, `4:5`, `9:16` (omitting Sony's built-in `3:2/4:3/16:9/1:1`), with 4 dimming styles, 3 guide modes (`Guide: Off / Guide: Frame / Guide: Thirds`), and 2 view areas (`Above Info Bar` / `Full Screen`);
  - **Smart Live-View & EVF/LCD Integration**: Suppresses Sony's native grid line in pure RAM while active (restores cleanly on off, zero `Backup.bin` writes), auto-hides in Menu / Fn / Playback, and adapts cleanly between EVF and rear LCD;
  - **Touch + D-Pad/Wheel Control**: Use UP/DOWN or rear wheel to switch ratios, CENTER/OK to confirm & close rail, and MENU to close while open; 100% transparent to Sony controls when closed;
  - **SD Folder Requirement & Lossless Output**: Framing masks work without a special folder. **Create `SD:/CROP/` before cropping JPEGs.** Use `Crop Last` for the most recent JPEG or enable `Auto Crop JPEG` to crop new shots automatically. Cropped JPEGs (lossless frequency-domain MCU crop, updated EXIF dimensions, untouched `DCIM/`, `.ARW`, and `AVF_INFO`) go into `SD:/CROP/` (view via card reader; not shown in camera Playback by design);
  - **Why In-Camera Cropping Takes Several to ~15 Seconds (Not Frozen!)**: The α7C's embedded ARM Cortex-A5 CPU has no plugin-accessible hardware JPEG cropper, so the plugin performs pure-software lossless MCU bitstream re-packing of 24MP JPEGs. To keep Live-View smooth and prevent watchdog resets, it **deliberately throttles itself to ~8 ms CPU slices per UI frame** (and `Auto Crop JPEG` waits ~1–2s after capture for Sony to finish writing the original JPG). Watch the **top-left progress badge (progress percentage → `Saved CROP/DSCxxxxx.JPG`)** — this is normal background work, **not a freeze**. Do not power off or pull battery/card mid-crop; use a U3/V30+ SD card and disable `Auto Crop JPEG` during bursts.
- **`ShutterSound` v2.2 (Custom Electronic Shutter Sounds + Offline Sound Studio)**:
  - Choose `Stock`, `Mech Click`, `Soft Tap` or a custom `.bin` file in `SD:/SOUNDS/`. Short names like `01_fx.bin` leave room for the number that the camera displays before each filename.
  - Use the left and right buttons or the wheel to adjust `Enable`, `Sound`, `Volume` and `Interval`. Press `OK` (`OK Play`) or tap `Sound` or `Volume` to preview. `Interval` sets the minimum time between sounds. The four volume levels preserve pitch.
  - **Bundled Offline English Converter (`a7c_sound_studio_en.html`)**: Open locally in any browser (zero uploads, mobile-responsive, live filename-length warning) to convert MP3/WAV/M4A/OGG/FLAC into camera-native **Sony 24 kHz SDS ADPCM `.bin`** files with waveform trim, 1 kHz cal tone, and hardware preview.

### 1. Standalone SD-Card Auto-Boot (No PC Needed Daily)
- **One-time lightweight boot shell (`71.7 KiB`)**: Installs cleanly with zero writes to `/usr` or stock firmware partitions. Once installed, booting with a plugin SD card inserted automatically loads the 7th **`Mods`** tab after **10–20 seconds**;
- **Hot-update mods & LUTs via SD card reader**: Adding or removing `.mod` plugins or `/ZVC/*.bin` look bundles only requires copying files onto your SD card (`/mods/` or `/ZVC/`);
- **Clean stock switching via battery pull**: To switch cleanly between a plugin card and a plain stock SD card (6 tabs), simply **remove and reinsert the battery once**;
- **Temporary bypass & one-click uninstall**: Create an empty 0-byte `A7C_OFF` file in the SD card root (or turn Bluetooth OFF) to boot stock temporarily, or run `--mode uninstall` over USB at any time to remove the boot shell completely.

### 2. α7C-Dedicated Color Optimization (18 Re-Tuned Built-In Looks + Comparisons)
Upstream default LUT packs were calibrated on ZV-E10, which caused undersaturation (~`0.66–0.69×`), muted contrast, and hue shifts on Sony α7C Mark I. `v0.3.0` re-tunes all 18 built-in looks specifically for α7C FW `2.00` (see [`docs/COLOR_OPTIMIZATION.md`](docs/COLOR_OPTIMIZATION.md) for principles and `.cube` crafting tips).

All comparison strips below were shot on the same **Sony α7C (FW `2.00`)** straight out of camera with EXIF stripped (left = ungraded reference, **top blue badge = legacy output, bottom orange badge = `v0.3.0` α7C-calibrated output**):

- **Slots 01–08 — Sony Creative Looks (`ST / PT / NT / FL / FL2 / FL3 / IN / SH`)**: Fixes legacy magenta/pink cast and crushed shadow contrast, restoring natural skin tones and crisp `FL2 / FL3` cyan-green shadows.
  ![01-08 Sony Creative Look Comparison](docs/assets/color_compare_01_08_sony.jpg)

- **Slots 09–16 — Fujifilm Simulations (`ClassicChrome / ClassicNeg / NostalgicNeg / Astia / Velvia / ProNegHi / ProNegStd / Provia`)**: Eliminates legacy undersaturation and hue drift, restoring `ClassicNeg` warm/cool separation, `NostalgicNeg` amber warmth, `Astia` skin clarity, and rich `Velvia` primaries.
  ![09-16 Fujifilm Simulation Comparison](docs/assets/color_compare_09_16_fuji.jpg)

- **Slots 17–18 — Ricoh GR Profiles (`GR_Positive / GR_Negative`)**: Replaces flat, washed-out legacy output with punchy `GR_Positive` contrast and muted cyan-gray `GR_Negative` film tones.
  ![17-18 Ricoh GR Comparison](docs/assets/color_compare_17_18_ricoh.jpg)

### 3. Included 11-Look Extension Pack (`a7c_extra_11.bin`) & Why Two Sets of `FL2 / FL3` Exist
Copy `release/v0.3-sd-boot/sd_card_files/ZVC/a7c_extra_11.bin` to `SD:/ZVC/`. Open **Look Picker → Packs**, tap **Scan**, select the pack and tap **Load**.
- **Indoor Warm-Light Presets (`FL2_Warm`, `FL3_Warm`)**:
  > **Why are there two sets of `FL2 / FL3`?**
  > Built-in **`FL2` / `FL3`** (slots 05–06) are tuned for **daylight and neutral white balance**. Under **warm indoor tungsten/LED lighting (`< 4700K`)**, daylight looks can appear slightly cool, so **`FL2_Warm` / `FL3_Warm`** in the extension pack are specifically adjusted for warm ambient light. Choose either set according to your shooting white balance — your camera's WB Kelvin and `A-B / G-M` shift remain active upstream and can be tweaked freely.
- **Additional Sony Looks**: `VV`, `VV2`, `BW`, `SE`
- **Additional Ricoh GR Looks**: `GR_HardMono` (hardware-locked pure neutral high-contrast monochrome with zero color tint), `GR_Monotone`, `GR_SoftMono`, `GR_Vivid`, `GR_Standard`

*(Also includes `MenuTouchFull` v3.5.4 touch support for menus, Fn, side lists and dialogs with live model sync, plus `LookPicker` v2.3.1 Glass Rail UI, 6-axis pure-RAM live tuning, and `.cube` LUT packager — all 6 core mods total only `130.6 KiB` EN / `130.9 KiB` ZH in `/mods/` with zero hook conflicts.)*

---

## 🚀 Quick Start (AI-Assisted Deployment & Upgrade Matrix)

### Option 1: Let Your AI Agent Deploy / Upgrade Safely (Recommended)
Download **`a7c-open-plugin-v1.0.1-sd-boot-en.zip`** (English) or **`a7c-open-plugin-v1.0.1-sd-boot.zip`** (Chinese) from [**Releases**](https://github.com/waisiwei17/sony-a7c-open-plugin/releases) and ask your AI coding assistant:
> **"Please read `DEPLOY_FOR_AGENT_EN.md`, confirm which user category matches my camera, and follow every step using `deploy_a7c_sd_boot.py` to safely prepare my SD card, verify my camera, and install/upgrade Sony α7C (FW 2.00) v1.0.1."**

👉 English AI Deployment Guide: **[`DEPLOY_FOR_AGENT_EN.md`](DEPLOY_FOR_AGENT_EN.md)** ｜ 中文手册: **[`DEPLOY_FOR_AGENT.md`](DEPLOY_FOR_AGENT.md)**
👉 Upgrade Matrix & FAQ: **[`docs/UPGRADE_AND_FAQ.md`](docs/UPGRADE_AND_FAQ.md)**

### Upgrade Summary

| Your Current Setup | How to Upgrade |
| --- | --- |
| **0. Existing `v1.0` SD-boot user** | Chinese edition: **no update needed**. English edition: **no USB needed!** Download `a7c-open-plugin-v1.0.1-all-mods-en.zip`, replace `SD:/mods/`, and pull battery `>= 30s`. |
| **0b. Existing `v0.3.x` / `v0.4.0` / `v0.5.x` SD-boot user** | ✅ **NO uninstall / NO Zadig reinstall needed!** Download **`a7c-open-plugin-v1.0.1-sd-boot-en.zip`** (or Chinese `sd-boot.zip`):<br>① Run `--mode prepare-sd` with a card reader (updates all 6 core `.mod` files and `ZVC/a7c_extra_11.bin`, leaving other packs and `/SOUNDS/` in place);<br>② Connect USB and run `--mode install --confirm-install` in place once (upgrades the 6-file boot shell & `zvc_fl4.ko` to fix Issue #2);<br>③ Unplug USB and **pull battery `>= 30s`**. (Use `all-mods-en.zip` / `all-mods-zh.zip` for `.mod`-only refreshes.) |
| **1. Brand-new user** (never installed any mod) | Verify **α7C Mark I FW `2.00`**, Bluetooth ON, Airplane Mode OFF, USB = Mass Storage → run `--mode prepare-sd` (or copy `sd_card_files/` to SD root) → bind two-stage Zadig `libusb-win32` (`054C:0D29` & `054C:0336`) → run `--mode install --confirm-install` → unplug USB & battery pull `>= 30s` |
| **2. Existing `v0.1.x` / `v0.2.x` pure-RAM user** | No Zadig driver reinstall needed! Pull battery `>= 30s` to clear RAM → run `--mode prepare-sd` (preserves your existing `/ZVC/*.bin` packs) → run `--mode install --confirm-install` |
| **3. User with another third-party persistent mod** | ⚠️ **You MUST uninstall the third-party persistent mod first and cold-boot via battery pull to verify stock 6-tab menus!** The installer automatically blocks installation (exit code `3`) if unknown preload/boot hooks are detected. |

### Option 2: Manual Installation (Windows Interactive Menu / macOS / Linux)
Prefer installing step by step yourself without an AI Agent? Follow our full manual guide:
- **Step-by-step Manual Guide (Chinese)**: **[`docs/MANUAL_INSTALL.md`](docs/MANUAL_INSTALL.md)** (covers two-stage Zadig `libusb-win32` setup, Windows `install_windows.bat`, macOS/Linux CLI, battery-pull card switching, and error troubleshooting).
- Extract `a7c-open-plugin-v1.0.1-sd-boot-en.zip` (or Chinese `sd-boot.zip`) and double-click **`install_windows.bat`** on Windows for `[1] verify-local`, `[2] prepare-sd`, `[3] check-only`, `[4] install`, `[5] status`, and `[6] uninstall`.

### Option 3: Pack Your Own `.cube` 3D LUTs
👉 LUT Packaging & Import Guide: **[`docs/LUT_IMPORT_GUIDE.md`](docs/LUT_IMPORT_GUIDE.md)** (uses zero-dependency [`release/v0.3-sd-boot/a7c_pack_lut_bundle.py`](release/v0.3-sd-boot/a7c_pack_lut_bundle.py))
👉 Color Optimization Details: **[`docs/COLOR_OPTIMIZATION.md`](docs/COLOR_OPTIMIZATION.md)**

---

## 🧩 Optional Mods Pack (Not Bundled by Default)

Both optional mods ship together inside **`a7c-open-plugin-v1.0.1-optional-mods.zip`** (excluded from default `sd-boot*.zip` and `all-mods-*.zip`). Read each README before copying to `SD:/mods/` and cold-booting via battery pull:

- **`OpenGate32.mod` (α7C FW `2.00` 4K 24p NTSC 3:2 Open Gate — contributed by `jerry / @jbera123`, Clean-Room MIT)**:
  - Includes both English and Chinese builds (pick one). Read the complete usage rules, **warm power-cycle recovery procedure**, and `FSL1` status table in **[`experimental/open_gate_fw200/README.md`](experimental/open_gate_fw200/README.md)**;
  - **4K 24p NTSC ONLY**; toggle in **Full-Frame photo Live-View** only; if powered off while ON, do **not** press Record directly on next boot — switch to Full-Frame photo mode and click once (`OFF(130)` restores stock cleanly).
- **`SoftSkinMenu.mod` (α7C FW `2.00` Soft Skin Menu Unlock — contributed by `@reproducepark`, PR #5)**:
  - Inspect full source, offline check, and documentation in [`experimental/soft_skin_menu_fw200/`](experimental/soft_skin_menu_fw200/README.md).
  - **Mechanism & scope**: Exposes Sony's existing hidden **Soft Skin Effect** item at Camera Settings 1 → Shooting Assist (14/14) in RAM; **affects captured still JPEGs only (no effect observed in live view or movie preview)**.
  - **⚠️ Two important notes**: (1) After enabling `Soft Skin Menu` in `Mods`, **press `MENU` to exit and press `MENU` again to reopen** so page 14/14 initializes row 4 cleanly; (2) Soft Skin settings are stored by Sony in camera settings (disabling/deleting the mod only hides the menu row and does **not** reset Soft Skin to Off), so **always set Soft Skin Effect back to `Off` in the menu before removing this mod**.

## Standalone experiment (outside the release ZIPs)

- **[Remote T (USB)](experimental/remote_transfer_fw200/README.md)** for the original α7C FW `2.00` lets a compatible Sony Camera Remote SDK app read card files and control the camera in one USB session. The app must request `CrSdkControlMode_RemoteTransfer`.
  - Back up the card first. Copy only [`NativeT.mod`](experimental/remote_transfer_fw200/NativeT.mod) to `SD:/mods/`. It starts **OFF** and saves changes to its own file. Disconnect USB before toggling. Wait for card activity to finish before powering down.
  - After a cold start, open and close **MENU** once before connecting USB. See the [setup, limits and removal steps](experimental/remote_transfer_fw200/README.md#setup-and-removal) before testing.

---

## 🌐 Community Ecosystem & Firmware Ports

> The projects below are independently maintained by community developers under **PolyForm Noncommercial 1.0.0** (strictly noncommercial with attribution preserved). Please open support questions or bug reports directly in their respective repositories.

<a id="community-fw203"></a>

### 🔧 Firmware Port: Sony α7C FW `2.03` Community Adapter (`@yyffqq261020-yu`)

- **Repository**: [yyffqq261020-yu/sony-a7c-fw203-adapter](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter) (PolyForm Noncommercial 1.0.0 — strictly noncommercial, retains project attribution)
- **Scope**: **Sony α7C Mark I (`ILCE-7C`) + Stock Firmware `Ver. 2.03` ONLY** (currently focused on Chinese-UI builds; check the repository's latest release for included modules and validation status).
- **Important Safety Notes**:
  - **Never mix firmware versions**: Installers, camera boot files (`/setting/a7c_boot/`), and SD card `.mod` plugins are **not interchangeable** between `Ver. 2.00` and `Ver. 2.03`.
  - **Verification boundary**: This main repository currently focuses on `Ver. 2.00` feature development and **has not hardware-verified the `Ver. 2.03` port**. Before installing or upgrading, read the port's release validation notes and `KNOWN_ISSUES.md`, and verify the SHA-256 checksums.

### 📱 Companion App: CardPick (`@niubima948-ctrl`)

- **Repository**: [niubima948-ctrl/CardPick](https://github.com/niubima948-ctrl/CardPick) (PolyForm Noncommercial 1.0.0 — strictly noncommercial, retains project attribution)
- **Overview**: Native Android card-reader culling & SD card plugin manager designed for Sony α7C photographers — supports high-speed card-reader photo import, `AspectCrop` lossless crop preview, `LookPicker` `LOOK_LOG.TSV` integration, one-click SHA-256 verified α7C plugin updates with backup/rollback & SMOD/ZVC/SOUNDS guardrails, and mobile LUT pack management.

---

## 📁 Repository Layout

```text
.
├── README.md                              # Chinese homepage (default)
├── README_EN.md                           # English homepage (this file)
├── DEPLOY_FOR_AGENT.md                    # AI Agent zero-mistake deploy guide (Chinese)
├── DEPLOY_FOR_AGENT_EN.md                 # AI Agent zero-mistake deploy guide (English)
├── LICENSE                                # PolyForm Noncommercial License 1.0.0
├── NOTICE                                 # Noncommercial & mandatory attribution notice
├── THIRD_PARTY_NOTICES.md                 # Full upstream acknowledgements & licenses
├── docs/
│   ├── COLOR_OPTIMIZATION.md              # Color calibration overview, comparisons & DIY tips
│   ├── LUT_IMPORT_GUIDE.md                # .cube -> .bin packaging & SD /ZVC/ guide
│   ├── MANUAL_INSTALL.md                  # Step-by-step manual installation guide (Windows / macOS / Linux)
│   ├── UPGRADE_AND_FAQ.md                 # v1.0.1 upgrade guide, per-user upgrade matrix, battery-pull swap & FAQ
│   └── assets/                            # EXIF-stripped real-camera comparison images and WeChat group QR codes
├── experimental/
│   ├── open_gate_fw200/                   # Optional advanced mod: OpenGate32.mod (ZH/EN + bilingual README)
│   ├── remote_transfer_fw200/             # Optional USB Remote Transfer mod, source and offline tests
│   └── soft_skin_menu_fw200/              # Optional community mod: Soft Skin Menu source, docs & .mod
└── release/
    ├── v0.3-sd-boot/                      # Recommended: v1.0.1 SD-Boot + 6 Core Plugins (ZH & EN)
    │   ├── deploy_a7c_sd_boot.py          # Open-source installer, conflict guard & uninstaller (--lang)
    │   ├── install_windows.bat            # Windows double-click interactive menu
    │   ├── MANUAL_INSTALL.md              # Bundled manual install guide copy
    │   ├── a7c_pack_lut_bundle.py         # Open-source .cube -> ZVLOOK01 .bin packer
    │   ├── a7c_sound_studio.html          # Offline Sound Studio (Chinese, shipped in sd-boot.zip)
    │   ├── a7c_sound_studio_en.html       # Offline Sound Studio (English, PR #13, shipped in sd-boot-en.zip)
    │   ├── MANIFEST.sha256                # Locked SHA-256 manifest for all 19 payloads (ZH & EN)
    │   ├── vendor_usb/                    # MIT USB transport layer
    │   ├── payloads/boot_shell/           # Precompiled 6-file boot shell (73,392 B)
    │   ├── sd_card_files/                 # Copy to SD root (6 ZH core .mod + ZVC/a7c_extra_11.bin)
    │   └── sd_card_files_en/              # 6 EN core .mod (used for sd-boot-en / all-mods-en / --lang en)
    └── beta-stage1-ram/                   # Legacy pure-RAM trial bundle (v0.2.2-beta)
```

---

## 🙏 Acknowledgements & Legal Notice

Built with deep gratitude to the Sony BIONZ X open-source camera research community — special thanks to **`jerry` ([@jbera123](https://github.com/jbera123))** for `zvc_fl4.ko` (Issue #2 fix) & `OpenGate32.mod`, **[@niubima948-ctrl](https://github.com/niubima948-ctrl)** for **[CardPick](https://github.com/niubima948-ctrl/CardPick)**, **[@reproducepark](https://github.com/reproducepark)** for `SoftSkinMenu.mod` (PR #5) & English UI / Sound Studio (PR #13), and **[@yyffqq261020-yu](https://github.com/yyffqq261020-yu)** for maintaining the **[FW `2.03` community port](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter)**! (`ivica00/bionz-x-research`, `harrisonzhenghanyu-web/a7c-look-picker`, `dino2048/ZV-E10-Custom-LUT`, `dino2048/zv-e10-toolkit`, `ma1co/Sony-PMCA-RE`, `nolan2628/ZVE10-Plugin`, `PCIEARIA/A6400-Extra-Menu`, `AlphaPrism-dev/prism-mods`, `751K/sony-look-bridge`, and `abpy/FujifilmCameraProfiles` — full notices in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).

- **Strictly Noncommercial**: Released free for personal photography & research under [`LICENSE`](LICENSE) (PolyForm Noncommercial 1.0.0) and [`NOTICE`](NOTICE). Commercial resale, paid installation, hardware/software bundling, or stripping attribution is strictly prohibited.
- **Disclaimer**: Sony / α7C / ILCE-7C are trademarks of Sony Corporation. This independent community project is not affiliated with Sony. Always verify FW `2.00` before installing.

---

## 💬 Bug Reports, Contact & Discussion Group

Feedback, bug reports, and color tuning discussions are welcome (please include your camera firmware version, deployment stage, and observed symptoms when reporting issues):

- **GitHub Issues (Recommended)**: [Open an Issue](https://github.com/waisiwei17/sony-a7c-open-plugin/issues)
- **Author WeChat**: `wxid_otx86wdj4kxe22` (please include `a7c` in your friend request note)
- **WeChat Discussion Groups (Group 1 nearly full — Group 2 recommended for new members)**:

<table>
  <tr>
    <td align="center"><strong>Group 1: <code>a7c-open-plugin</code> (nearly full)</strong><br /><img src="docs/assets/wechat_group_qr.jpg" width="220" alt="WeChat Group 1 a7c-open-plugin" /></td>
    <td align="center"><strong>Group 2: <code>a7c-open-plugin (2)</code> (recommended)</strong><br /><img src="docs/assets/wechat_group_2_qr.jpg" width="220" alt="WeChat Group 2 a7c-open-plugin (2)" /></td>
  </tr>
</table>

> Note: WeChat group QR codes expire after 7 days (currently valid until **12/28**). If a QR code has expired or a group is full, please add `wxid_otx86wdj4kxe22` (note `a7c`) or leave a message in GitHub Issues for an updated invite.
