# α7C v1.0 English menu and sound editor

This optional English edition is based on [waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin). It targets **ILCE-7C firmware 2.00** with the v1.0 SD boot components already installed. Keep the project's [license](https://github.com/waisiwei17/sony-a7c-open-plugin/blob/v1.0/LICENSE) and [notices](https://github.com/waisiwei17/sony-a7c-open-plugin/blob/v1.0/NOTICE) with the files.

## Quick start

From the repository root, run these commands with Python 3.9 or later. The builder works offline, using only the Python standard library. It writes to `dist/english-ui-v1/` and never accesses a camera or card.

```sh
python3 experimental/english_ui_fw200/test_english.py
python3 experimental/english_ui_fw200/build_english.py
```

1. If upgrading from a previous release, first follow the [v1.0 upgrade guide](https://github.com/waisiwei17/sony-a7c-open-plugin/blob/v1.0/DEPLOY_FOR_AGENT_EN.md). Back up the card, including any existing `ZVC/a7c_extra_11.bin`. The standard preparation step replaces that file. Apply this UI **after** the official preparation step.
2. Once the camera has finished saving, turn it off and use a card reader. Save a copy of the current `mods/` directory on your computer.
3. Copy the six files in the output's `mods/` folder to `SD:/mods/`. Replace only matching filenames. You can also copy individual files for just the features you use.
4. The two files under `optional/mods/` are opt-in. Read the included OpenGate and Soft Skin guides before installing them. Keep only one copy of each module.
5. Eject the card safely. Insert it with the camera off, remove the battery for at least 30 seconds, reinsert it and turn on the camera. Allow 10–20 seconds, then open **MENU → Mods**.
6. To restore the previous UI, restore the original files and repeat the cold start. Follow the optional modules' removal instructions before removing either one.

## What changed

| Control | Official English v1.0 | This edition |
| --- | --- | --- |
| Crop the newest JPEG | CropNow | Crop Last |
| Automatically crop new JPEGs | Auto JPG | Auto Crop JPEG |
| Use the area above the status bar | Area: No Bar | Above Info Bar |
| Preview the original look and return | Orig / A/B On | Before / Back |
| Screen calibration status | On / Rec | Active / Recom. |
| Compare screen calibration | A/B Orig / Orig On | Compare / Back |
| Preview the shutter sound | OK Test | OK Play |
| Return to photo mode to disable OpenGate | PhotoOff | P to OFF |

- **Aspect Crop** saves a separate JPEG in `SD:/CROP/`. Create that folder first. Original files remain in DCIM.
- **Look Picker → Packs** lets you scan for and load a compiled look pack from `SD:/ZVC/`. Pack and look counts now follow a label so that a count of one reads correctly. **FJ** indicates the film simulation group. **GR** indicates the GR group. An asterisk means the look was adjusted. An exclamation mark indicates an application error. If an older kernel reaches the eight-swap limit, restart the camera or update its SD boot components.
- **Screen Cal** uses **Recom.** for the recommended preset. This abbreviation fits the narrow status column.
- **Shutter Sound** uses **Interval** for the minimum time between sounds. Open the generated `a7c_sound_studio.html` on your computer. It suggests short names such as `01_fx.bin` because the camera also displays a sound number. Choose a unique name before saving each file. Longer custom names are still allowed and may be clipped.
- **OpenGate 3:2** requires NTSC 4K 24p. The short message **P to OFF** means return to full-frame photo live view (P, A, S or M) and press the item again to turn it off. The trailing code is preserved. Read the [complete procedure and power-cycle instructions](https://github.com/waisiwei17/sony-a7c-open-plugin/blob/v1.0/experimental/open_gate_fw200/README.md) before use. Credit to jerry (@jbera123) and the contributors named there.

## How it works

The editable label table lives in `labels.py`. The four interactive modules use the v1.0 Chinese originals because their fixed UTF-8 fields have more room for readable English. The builder verifies each input SHA-256, the SMOD v2 layout, every original field and shared suffix, then refreshes the format checksum. English OpenGate uses its own v1.0 English input. Menu Touch Full, Rear LCD 60fps and Soft Skin Menu match the official English files byte for byte.

The tests pin the reviewed output hashes and verify that each module changes only within declared fields and its checksum. `SHA256SUMS.txt` covers the generated files. The unmodified upstream manifest is retained separately for reference. No boot payloads are generated.

Offline ARM tests compared 539 screen states across Aspect Crop, Look Picker, Shutter Sound and Screen Cal. The 373 distinct observed label and layout combinations fit on one line with both English and Korean camera menu settings. Long custom filenames were tested separately. The offline sound editor produced byte-identical results for three test clips. The ARM lab uses simulated camera services and is separate from the Python tests here. Physical display, touch, playback, capture and recording still need on-device testing.
