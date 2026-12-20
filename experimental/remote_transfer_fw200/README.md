# Remote T (USB) for α7C FW 2.00

[NativeT.mod](NativeT.mod) lets a compatible application control the camera
and read files already on the SD card over one USB connection. It is an
optional community experiment for the **original ILCE-7C**, firmware **2.00**
(`39119_05.2021111501`), with the project's v1.0.1 SD boot loader.

The host must request `CrSdkControlMode_RemoteTransfer` (mode 2) and use the
Sony Camera Remote SDK's Remote Transfer APIs. The camera still identifies
itself as ILCE-7C. Apps that only open a regular Remote session or restrict
the feature by model will not gain a transfer UI.

> [!WARNING]
> Back up the card and use a spare for testing. An early prototype froze a
> camera. Changing this setting writes one byte to the module on the card.
> Power loss during the update can damage the file. Let card activity finish
> before shutting down. Keep the card and battery in place until shutdown
> completes.

## Setup and removal

1. Start with a working [SD boot installation](../../README_EN.md) and USB
   PC Remote setup. With the camera off, copy only [`NativeT.mod`](NativeT.mod)
   to `SD:/mods/NativeT.mod`. Keep the filename and a single copy. Remove
   older Remote Transfer experiments from the card first.
2. Safely eject the card, insert it and follow the project's cold-start
   procedure. Leave USB disconnected. Allow about 20–25 seconds for startup.
3. Open **MENU → Mods → Remote T (USB)**. The first load is **OFF**.
   Select **ON**, wait for the access light to go out and exit the menu.
4. Connect USB and start the application. On subsequent cold starts, **open
   and close MENU once before connecting USB**. The loader discovers the
   saved setting when it builds the menu. Leave the switch alone if it says ON.
5. To disable, close the host session, disconnect USB and select **OFF**.
   To remove, shut down after card activity ends, remove `NativeT.mod`
   from the card using a reader and cold-start the camera. The main guide
   also describes the loader's `A7C_OFF` option.

On Windows the test machine used the SDK's libusbK driver for **PC Remote**.
It connected directly without USB forwarding. Check ordinary Remote first if
the SDK cannot find the camera. If mode 2 reports `0x8219`, close the app,
unplug USB and check MENU before reconnecting. The loader can display ON
even if activation or saving failed. Never toggle during a transfer. If you
switched OFF with USB connected, close the app, disconnect USB and cold-start
the camera after card activity stops before enabling the mod again.

**中文速查**　仅限 α7C 一代 FW 2.00 和已安装的 v1.0.1 SD 加载器。早期原型曾导致相机死机，请备份后用备用卡试验。
将 `NativeT.mod` 单独放入 `SD:/mods/`。首次默认关闭，未连接 USB 时在 Mods 中打开
**Remote T (USB)**。开关状态写回插件文件，等存储卡读写结束后再关机。每次冷启动后先打开并关闭一次
**MENU**，再连接 USB。电脑端软件需主动请求模式 2。移除时先断开 USB，关闭开关，
等读写结束并关机后用读卡器移出该文件，再冷启动。若误在 USB 连接时关闭插件，
请先退出电脑端软件并断开 USB，等读写结束后冷启动相机，再重新开启插件。

## What changes

- [Activation](remote_sd.c) checks the firmware libraries and USB callbacks
  before installing handlers in RAM. The [USB worker](worker.h) publishes
  copies of the operation and event tables and restores the originals on stop.
  OFF restores the stock callbacks without clearing library addresses that
  a pending callback may still use. During USB activity, table installation
  or a catalog read, it keeps the library loaded. This can retain a reference
  until the camera process exits. An idle OFF releases the reference.
  The module does not flash firmware or replace the boot loader.
- [Session handling](native_usb.h) relies on a successful camera Remote open
  with a matching session ID before enabling mode 2. It adds operations
  `0x923A–0x923E` for description, dates, metadata, file ranges and embedded
  previews. [Notifications](notifications.h) expose slot status and change
  event `0xC234`. The host can issue controls between transfer requests.
- [Card access](rt_core.h) uses numeric file selectors, a read-only index
  and a workspace of at most 256 KiB allocated on demand. The index accepts
  up to **2,048 files**. A matching JPG/ARW pair counts as two files and one
  content item. A card over the limit can leave the list unavailable.
  Supported paths are DCF stills under `DCIM` and `PRIVATE/M4ROOT/CLIP/Cnnnn.MP4`.
  Preview availability depends on the embedded JPEG.
- Timestamps use the camera's current UTC offset and daylight saving setting
  for the session. Reconnect after changing the time zone. The original time
  zone of a file made elsewhere cannot be inferred from a FAT timestamp.
- [Preference storage](preference.h) validates the existing image, checks
  its relocations and updates byte 8 of the SMOD header only when the selection
  changes. It flushes, closes and reopens the file to verify the result.
  This update is not atomic. A fresh copy resets the selection to OFF.
  The module does not write this choice to camera settings or media files.

## Camera checks and limits

The current build has been tested offline only. The following results are
from the [earlier build](https://github.com/reproducepark/sony-a7c-open-plugin/commit/72d01875cc95cce359ca699e65e6dfea8369d435)
on one ILCE-7C with FW 2.00 and Windows x64 Camera Remote SDK 2.00.00,
before the USB teardown changes.

| Check | Observed result |
| --- | --- |
| Fresh install and two battery removal cycles | Starts OFF. Both saved ON and saved OFF returned after a cold start. |
| Saved ON before / after first MENU | Mode 2 returned `0x8219` before MENU. After MENU it connected without toggling. |
| Saved OFF | Mode 2 returned `0x8219`. Ordinary Remote read 96 properties and closed cleanly. |
| Re-enabled ON | Mode 2 connected and listed 832 items, with the camera set to UTC+09:00. |
| Transfer and control | Read one JPEG and one ARW twice each into memory. Both pairs matched by length and SHA-256. Each of the four reads returned 99 remote properties before the transfer completion callback. |

Some successful sessions also reported SDK warning `0x0002006e` with no
connection error. An earlier fixed-offset prototype captured a still during
a transfer. The build in the table was checked with property reads during transfer.
Full MP4 downloads, continuous shooting, Wi-Fi and other firmware versions
remain unverified.

## Build and offline tests

From this directory on Linux, use Bash, Clang and LLD 18.1.3, GNU readelf
2.42 and Python 3 with pyelftools 0.30 for the reference build. The tests
also use a host C11 compiler and the Python Unicorn package (tested with
2.1.4). No camera, SD card, firmware dump or Sony SDK is needed.

```bash
bash build.sh                  # rebuild in a temporary directory and compare
bash build.sh --test           # also run host C and ARM tests
bash build.sh /tmp/NativeT.mod # write a separate output file
```

The [host test](test_core.c) uses a synthetic card to check paired files,
date cursors, streamed metadata, ranged reads, time zones and the file limit.
The [ARM test](test_image.py) runs the relocated module in Unicorn. It
switches OFF after USB start, verifies all four action pointers and invokes
late Remote and PTP callbacks with mock firmware functions. It also checks
both preference states, stale flags, changed bytes and short reads.

Separate local checks used the v1.0.1 loader with the six English or Chinese
core mods and all four combinations of OpenGate32 and SoftSkinMenu. Each
configuration displayed the expected menu entries and completed six simulated
mode 2 sessions. Only NativeT was activated. These checks require a local
firmware fixture and are separate from `build.sh --test`.

The [packer](pack_native.py) is self-contained apart from pyelftools.
To cross-check against the independent [Prism packer](https://github.com/AlphaPrism-dev/prism-research),
set `CHECK_REFERENCE=1` and `PRISM_ROOT` to the local Prism checkout when building.

Both states are 16,864 bytes. These SHA-256 values identify the supplied
file before and after the setting byte changes.

| Selection | Byte 8 | SHA-256 |
| --- | --- | --- |
| OFF | `04` | `907e526c0c12eec9da272fca86107d06523558754073e22a2a95ef2ecf8ce369` |
| ON | `0C` | `2140cc6902c95170e5fa056caaf4a35e97ae58d219412c653ee927b4b393db5f` |

Community contribution by `@reproducepark` to
[sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin).
See the project's [LICENSE](../../LICENSE) and [NOTICE](../../NOTICE)
for the PolyForm Noncommercial 1.0.0 terms and required attribution.
