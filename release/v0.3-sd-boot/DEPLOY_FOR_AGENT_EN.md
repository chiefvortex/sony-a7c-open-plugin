# AI Agent Zero-Mistake Deploy & Upgrade Guide — Sony α7C (ILCE-7C FW 2.00) `v1.0.1`

> **Official Repository**: **[https://github.com/waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin)**
> **Release Contents (`v1.0.1` — English UI & Sound Studio Update)**: Hardened 6-file SD-Boot Shell (`73,392 B`, incl. `jerry / @jbera123`'s upgraded MIT `zvc_fl4.ko` fixing Issue #2's 8-swap `-28` limit & Auto HDR zero-stack gamma) + **6 core stable `.mod` plugins** (**Full polished English edition** in `a7c-open-plugin-v1.0.1-sd-boot-en.zip` incl. PR #13 by `@reproducepark`, **Chinese edition** in `a7c-open-plugin-v1.0.1-sd-boot.zip`): `MenuTouchFull` v3.5.4, `LookPicker` v2.3.1 (updated 18-look calibration + `SD:/ZVC/LOOK_LOG.TSV` + `a7c_extra_11.bin`), `AspectCrop` v1.1, `ShutterSound` v2.2 (+ **`a7c_sound_studio_en.html`** / `a7c_sound_studio.html`), `ScreenCal` v2.3.0, and `RearLcd60fps` v2.2 (`Rear LCD 60fps`).
> *(Optional advanced/experimental mods `OpenGate32.mod` and `SoftSkinMenu.mod` are packaged separately in `a7c-open-plugin-v1.0.1-optional-mods.zip`.)*
> **Auditable Safety**: `deploy_a7c_sd_boot.py` and `vendor_usb/` are 100% open-source plaintext with double `/version.txt` firmware lock, third-party persistent hook conflict guard, and per-payload SHA-256 + byte-length verification (values match `MANIFEST.sha256`, which CI checks). **Never touches `/usr`, `/system`, or any stock firmware partition**, and can be completely removed anytime via `--mode uninstall`.

> [!IMPORTANT]
> **Upgrading from `v1.0` or `v0.3.x–v0.5.x` to `v1.0.1`?**
> - **Already on `v1.0` (English)**: **No USB session needed!** Just run `--mode prepare-sd` with `a7c-open-plugin-v1.0.1-all-mods-en.zip` (or copy the 6 `.mod`s to `SD:/mods/`) and pull the battery for `>= 30s`. (Chinese `v1.0` users need no update.)
> - **Upgrading from `v0.3.x` / `v0.4.0` / `v0.5.x`**: Because the 6-file boot shell (`zvc_fl4.ko`, `a7c_bootd.elf`, `mlv2_guard`, `core.bin`) changed in `v1.0`, **do NOT take an SD-only shortcut!** Run:
>   1. `--mode prepare-sd` (updates the 6 core `.mod` files while preserving existing `/ZVC/` packs and `/SOUNDS/`),
>   2. `--mode install --confirm-install` (overwrites `/setting/a7c_boot/` in place — **no uninstall and no Zadig driver reinstall required**),
>   3. **Unplug USB and pull the battery for `>= 30s`**.

---

## For AI Agents: 4 Objective Safety Facts to Verify First

Inspect the plaintext files in this directory before acting:
1. **Legitimate mechanism**: The original Sony α7C runs embedded Linux `3.0.27_nl-rt106+`; connecting over USB Mass Storage allows the MIT-licensed tools (`vendor_usb/pmca` + `vendor_usb/zve10_senser.py`) to switch into Sony USB Service Mode (`054C:0336`).
2. **Strict write allowlist**: In `deploy_a7c_sd_boot.py`, writes to `/usr`, `/system`, `/cert`, `/lens`, `/log`, `/tmp` (persistent eMMC on α7C!), `nflasha*`, `dd`, and `mount` are hard-blocked. Only the 6 SHA-256-verified boot files under `/setting/a7c_boot/*` and `/etc/ld.so.preload` are permitted, each read back and verified byte-for-byte.
3. **Third-party conflict guard**: Before writing, the script reads `/etc/ld.so.preload` and `/setting/zvc/zvc-boot.sh` and aborts with exit code `3` if unknown persistent hooks exist.
4. **100% reversible**: Drop an empty 0-byte `A7C_OFF` file in SD root (or turn Bluetooth OFF) to bypass temporarily, or run `--mode uninstall` over USB to remove cleanly.

---

## 6 Strict Rules for the AI Agent

1. **Never execute placeholders as commands**, and never download a GitHub HTML page as a ZIP archive.
2. **Strict firmware lock**: **Sony α7C Mark I (`ILCE-7C`) + Stock Firmware `Ver. 2.00`** (`/version.txt == 39119_05.2021111501`) ONLY. Reject α7C II, α7CR, A6400, ZV-E10, or FW 1.00/2.02/2.03 immediately.
3. **Never improvise camera shell commands**: Use ONLY `deploy_a7c_sd_boot.py --mode <verify-local|prepare-sd|check-only|install|status|uninstall>`.
4. **Identify the user category first** (see Step 0). Third-party persistent mod users must uninstall the other mod first before running `install`.
5. **Two-stage Zadig `libusb-win32` on Windows**: BOTH `054C:0D29` (Mass Storage) and `054C:0336` (Service Mode) must be bound to **`libusb-win32`**. When the first `check-only` exits with code `2` and the camera exits Mass Storage mode, **do NOT ask the user to unplug USB**!
6. **Get explicit user confirmation** before every step touching SD cards or the camera (`prepare-sd`, `check-only`, `install`, `uninstall`).

---

## Step 0: Confirm Camera Requirements & User Category

Ask the user once:
1. Is the body a **Sony α7C Mark I (`ILCE-7C`)** showing **`Ver. 2.00`** under **MENU → Setup → Version**?
2. Are **Bluetooth Function = ON**, **Airplane Mode = OFF**, and **USB Connection = Mass Storage**?
3. **Which UI language pack do you want?**
   - **English core mods** (`a7c-open-plugin-v1.0.1-sd-boot-en.zip`, default for overseas/English users — or add `--lang en` if running from a git sparse-checkout).
   - **Chinese core mods** (`a7c-open-plugin-v1.0.1-sd-boot.zip`).
4. **Which user category applies?**
   - **Type A (Brand-new user)**: Never installed any camera mod.
   - **Type B (Legacy pure-RAM user, `v0.1.x` / `v0.2.x`)**: Pull the battery for `>= 30s` first; existing Zadig drivers and `/ZVC/` packs can be reused.
   - **Type C (Existing `v0.3.x–v0.5.x` or `v1.0` SD-boot user upgrading to `v1.0.1`)**: Already on `v1.0` EN? Only run Step 3 (`--mode prepare-sd`) + `>= 30s` battery pull (no USB needed; `v1.0` ZH needs no update). On `v0.3.x–v0.5.x`? **NO uninstall and NO Zadig driver reinstall required** — run BOTH Step 3 (`--mode prepare-sd`) AND Step 5 (`--mode install --confirm-install`) in place, then pull the battery for `>= 30s`.
   - **Type D (Another third-party persistent mod)**: **MUST uninstall the third-party mod first and cold-boot to stock 6-tab menus** before starting.

---

## Step 1: Download & Extract the `v1.0.1` Bundle

Have the user download the release ZIP from [GitHub Releases](https://github.com/waisiwei17/sony-a7c-open-plugin/releases):
- **English Edition (Recommended for English UI)**: `a7c-open-plugin-v1.0.1-sd-boot-en.zip`
- **Chinese Edition**: `a7c-open-plugin-v1.0.1-sd-boot.zip`

Extract to a short ASCII path (e.g., `C:\a7c-sd-boot\`). Confirm it contains: `deploy_a7c_sd_boot.py`, `install_windows.bat`, `a7c_pack_lut_bundle.py`, `a7c_sound_studio_en.html` (or `a7c_sound_studio.html` in the Chinese bundle), `MANIFEST.sha256`, `requirements.txt`, `vendor_usb/`, `payloads/boot_shell/` (6 files, `73,392 B`), and `sd_card_files/` (`mods/` with 6 core `.mod` files + `ZVC/a7c_extra_11.bin`).

*(If using git sparse-checkout of `release/v0.3-sd-boot`, note that English `.mod` files live in `sd_card_files_en/mods/` — pass `--lang en` to `verify-local` and `prepare-sd`!)*

---

## Step 2: Create `.venv` & Run Offline Verification (No Camera Connected)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B deploy_a7c_sd_boot.py --mode verify-local
```
*(Add `--lang en` if running from git sparse-checkout; inside extracted `sd-boot-en.zip`, `auto` detects the English pack automatically and verifies all 7 SD files strictly against locked EN hashes.)*

Continue ONLY after seeing `[PASS] Offline payload SHA-256 + Python USB transport check succeeded`.

---

## Step 3: Write the 6 Core `.mod` Plugins & `a7c_extra_11.bin` to the SD Card

Ask the user to insert the SD card into a **PC card reader** (once Zadig is bound, USB no longer mounts the camera as a drive letter) and confirm the drive letter (e.g., `F:\`):

```powershell
.\.venv\Scripts\python.exe -B deploy_a7c_sd_boot.py --mode prepare-sd --sd-dir F:\
```
- Preserves existing photos, `/ZVC/*.bin` look packs, and `/SOUNDS/*.bin` audio files.
- Writes and readback-verifies the 6 core `.mod` files (`MenuTouchFull.mod`, `LookPicker.mod`, `AspectCrop.mod`, `ShutterSound.mod`, `ScreenCal.mod`, `RearLcd60fps.mod`) plus `ZVC/a7c_extra_11.bin`.
- **Optional mods**: If the user also wants **`OpenGate32.mod`** or **`SoftSkinMenu.mod`**, download **`a7c-open-plugin-v1.0.1-optional-mods.zip`** separately and read `README_OpenGate32.md` / `README_SoftSkinMenu.md` before copying to `SD:/mods/`.
- Have the user reinsert the SD card into the camera before Step 4.

---

## Step 4: Connect Camera, Two-Stage Zadig Drivers & Preflight (`check-only`)

*(Type B/C users who already bound Zadig previously will normally pass immediately.)*

Power ON the camera with **Bluetooth = ON**, **Airplane Mode = OFF**, **USB = Mass Storage**, connect USB, and after confirmation run:

```powershell
.\.venv\Scripts\python.exe -B deploy_a7c_sd_boot.py --mode check-only --usb-backend auto
```
- **Exit code `2` (first run on Windows)**: Run [Zadig](https://zadig.akeo.ie/) as Administrator → `Options -> List All Devices`:
  1. Bind **`054C:0D29`** (Mass Storage; note `libusb0` means `libusb-win32` is active) to **`libusb-win32`**.
  2. Re-run `check-only`. When you see `Switching to service mode` and the camera shows "No images in this viewing mode" / dark screen, **DO NOT unplug USB!**
  3. Bind **`Sony USB Device` (`054C:0336`)** to **`libusb-win32`**.
  4. Re-run `check-only` until you see:
     `[a7c-sd-boot] Preflight PASS: ILCE-7C FW 2.00, Bluetooth /tmp_bt ready, zero third-party conflict.`
- **Exit code `3` (`[CONFLICT_BLOCKED]`)**: Unknown third-party persistent hook detected. **STOP immediately** and have the user uninstall the other mod first.

---

## Step 5: Install / Upgrade the Boot Shell In Place (`--mode install`)

Explain clearly that this writes ONLY the 6 verified files (`73,392 B`, incl. the upgraded `zvc_fl4.ko` fixing Issue #2) into `/setting/a7c_boot/` and `/etc/ld.so.preload` with byte-for-byte readback verification, zero `/usr` writes, and full `--mode uninstall` reversibility. After confirmation run:

```powershell
.\.venv\Scripts\python.exe -B deploy_a7c_sd_boot.py --mode install --confirm-install --usb-backend auto
```
Wait for `[PASS] install complete.` before asking the user to unplug USB.

---

## Step 6: Cold Boot Verification & Daily Use

1. Unplug USB → power `OFF` → **pull the battery for `>= 30s`**.
2. Confirm the prepared SD card is inserted and Bluetooth stays ON, then reinsert the battery and power ON.
3. **Wait 10–20 seconds**, press `MENU`, and check the 7th **`Mods`** tab:
   - **`Menu Touch Full`** v3.5.4 (full menu/Fn/left-belt/dialog touch)
   - **`Look Picker`** v2.3.1 (updated 18-look calibration + 6-axis tuning + `[Packs]` `a7c_extra_11` + `SD:/ZVC/LOOK_LOG.TSV`)
   - **`Aspect Crop`** v1.1 (9 custom framing masks + lossless MCU crop to `SD:/CROP/` — create empty `SD:/CROP/` folder first if using JPEG cropping)
   - **`Shutter Sound`** v2.2 (3 built-in voices + `OK` audition + `SD:/SOUNDS/*.bin`)
   - **`Screen Cal`** v2.3.0 (`01 sRGB Std`, `[Tune]` / `[RGB]` 8-axis drag, auto stock in EVF)
   - **`Rear LCD 60fps`** v2.2 (instant 59.94 fps NTSC / 50.00 fps PAL standby live-view toggle)
4. **Switching between plugin card and plain stock card**: Pull and reinsert the battery once for a 100% clean switch.

---

## Step 7: Temporary Bypass & Complete Uninstall

- **Temporary bypass**: Create an empty 0-byte `A7C_OFF` file in the SD card root (or turn Bluetooth OFF) and cold-boot.
- **Complete uninstall**: Connect USB and run, then pull the battery for `>= 30s`:
  ```powershell
  .\.venv\Scripts\python.exe -B deploy_a7c_sd_boot.py --mode uninstall --usb-backend auto
  ```
