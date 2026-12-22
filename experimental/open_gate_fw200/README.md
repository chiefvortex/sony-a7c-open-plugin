# OpenGate 3:2 (`OpenGate32.mod`) — Sony α7C (ILCE-7C FW 2.00) 可选进阶插件说明

**简体中文** | [English](#english-guide)

> **贡献者 / Author**：**`jerry`（[@jbera123](https://github.com/jbera123)）**，经项目安全加固后以 **Clean-Room MIT License** 发布（致谢 `ivica00/bionz-x-research` 与 `AlphaPrism-dev/prism-mods` `14965ae2`）。
> **适用机型与固件**：**仅限 Sony α7C 一代（`ILCE-7C`）+ 原厂固件 `Ver. 2.00`**（`/version.txt == 39119_05.2021111501`）。

---

## 为什么是「可选进阶插件」？

`OpenGate32.mod` 在 **4K 24p NTSC** 下读出完整 3:2 传感器高度（4000 行）并压入 `3840×2160` 画面，同时提供背屏 3:2 预览、H.264 `SAR 27:32` 标记与 MP4 `tkhd` `3840×2560` 显示尺寸信息。由于它对**拍摄模式切换顺序**与**暖关机恢复**有明确的操作要求，因此自 `v1.0` 起不默认打包进 `sd-boot.zip` / `all-mods` 中，而是与 `SoftSkinMenu.mod` 一起收录在独立的 **`a7c-open-plugin-v1.0.1-optional-mods.zip`** 中，供有 3:2 开放式取景录像需求的用户按需安装。

---

## 一、安装方式（中 / 英文二选一）

无需重装机身引导壳、无需连接 USB。在相机**关机**状态下：

1. 解压 `a7c-open-plugin-v1.0.1-optional-mods.zip`，在 `OpenGate32/` 中二选一：
   - **中文版状态提示**：`OpenGate32/zh/mods/OpenGate32.mod`（`7,036 B`，SHA-256 `ece9dd1d58488da03de7d7191b29a6c252a349f0f43d0412cb7ebf5114674e0b`）
   - **英文版状态提示**：`OpenGate32/en/mods/OpenGate32.mod`（`7,020 B`，SHA-256 `0aabebf44edd8f039ca95a49df43d16df94758dd70c2f22247b1329bd8fe5fe4`）
2. 将所选的 **`OpenGate32.mod`** 拷贝到 SD 卡 **`SD:/mods/OpenGate32.mod`**（与现有插件同目录，不要同时放两份）。
3. 安全弹出 SD 卡并插回相机 → **拔出电池静置 30 秒以上再装回开机** → 等待 10～20 秒，在 `MENU` 第 7 页 `Mods` 中即可看到 **`OpenGate 3:2`**。

---

## 二、必读使用规则（操作前请务必看完）

1. **仅支持 4K 24p NTSC**
   - 仅适配 **ILCE-7C FW `2.00` + NTSC 4K 24p**；**不支持 PAL 4K 25p**。
   - 请勿在 OpenGate 开启状态下切换 NTSC/PAL 制式。
2. **只能在「全画幅拍照实时取景」下点按开关**
   - 开启前：将转盘切到 **P/A/S/M 全画幅拍照模式**（确认关闭 APS-C/Super 35mm 裁切），在实时取景下打开 `MENU` → `Mods` → 点击 **`OpenGate 3:2`**。
   - 看到状态栏显示 **`3:2 ON`** 后，再将转盘切至**视频档（4K 24p）**进行 3:2 预览与录制。
   - 兼容显示质量「标准 / 高」、EVF 取景器以及 `RearLcd60fps`（60fps 背屏）。
3. **关闭与暖开关机恢复口诀（非常重要！）**
   - **标准关闭流程**：结束录制后，**先切回全画幅拍照实时取景**，再点一次 **`OpenGate 3:2`**，看到 **`OFF`** 或 **`OFF(130)`** 即已干净还原原厂 16:9。
   - **如果忘记关闭就直接拨电源键暖关机了**：下次开机后**千万不要直接按录制键！** 请先切回**全画幅拍照实时取景**点一次 `OpenGate 3:2`——状态栏会显示 **`OFF(130)`** 并干净还原原厂状态；若要继续录制，再点一次重新进入 `3:2 ON`。
4. **纯 RAM 运行与彻底卸载**
   - 全程纯 RAM 运行：**零 `/setting/Backup.bin` 写入、默认零 `/tmp_bt` 日志**。
   - 启用后 `libmpr.so` 的 MP4 `tkhd` `3840×2560` Hook 会随当前进程常驻；**拔电池 30 秒冷启动即可 100% 移除并恢复原厂态**。
   - 不再使用时，直接从 SD 卡删除 `SD:/mods/OpenGate32.mod` 并拔电池冷启动即可。

---

## 三、`FSL1` 实时状态栏提示对照表

| 中文版状态 | 英文版状态 | 含义与处理方式 |
| --- | --- | --- |
| `3:2 ON` | `3:2 ON` | 已成功开启 3:2 OpenGate，可切至视频档 4K 24p 录制 |
| `OFF` / `OFF(130)` | `OFF` / `OFF(130)` | 已干净还原为原厂 16:9 状态 |
| `需全幅 xx` | `Need FF xx` | 当前处于 APS-C/Super 35mm 模式，请先切回全画幅 |
| `需P档 xx` | `Need Photo xx` | 当前不在拍照实时取景（如录像/回放），请切回 P/A/S/M 拍照档开启（零写入） |
| `需P关 xx` | `P to OFF xx` | 当前不在拍照实时取景，请切回全画幅拍照档再点击关闭（零写入） |
| `仅支持NTSC` | `NTSC Only` | 当前相机为 PAL 制式，不支持 4K 25p，请切换至 NTSC |
| `管线 xxxx` / `需关 xxxx` | `Pipe xxxx` / `Busy xxxx` | 管线正忙，请退回空闲的拍照实时取景稍候重试 |
| `写入已回滚` | `Rolled Back` | 校验保护触发，已安全回滚未保留异常状态 |
| `互斥冲突` / `冲突 xxx:xxxx` | `Conflict` / `Conf xxx:xxxx` | 检测到与其它钩子或模块存在冲突，已拒绝写入 |
| `缺 xxx:xxxx` | `Miss xxx:xxxx` | 未找到预期锚点，已安全中止（fail-closed） |
| `固件不匹配` | `FW Mismatch` | 机身不是 ILCE-7C FW 2.00，已拒绝执行 |
| `系统错误` | `Sys Err` | 系统检查失败，已安全中止 |

---

<a id="english-guide"></a>

# OpenGate 3:2 (`OpenGate32.mod`) — Optional Advanced Mod Guide

[简体中文](#opengate-32-opengate32mod--sony-α7c-ilce-7c-fw-200-可选进阶插件说明) | **English**

> **Author / Contributor**: **`jerry` ([@jbera123](https://github.com/jbera123))**, hardened and released under the **Clean-Room MIT License** (acknowledging `ivica00/bionz-x-research` and `AlphaPrism-dev/prism-mods` `14965ae2`).
> **Target Lock**: **Sony α7C Mark I (`ILCE-7C`) + Stock Firmware `Ver. 2.00` ONLY** (`/version.txt == 39119_05.2021111501`).

---

## Why Is This an Optional Advanced Mod?

`OpenGate32.mod` reads out the full 3:2 sensor height (4000 lines) in **4K 24p NTSC** squeezed into `3840×2160`, providing 3:2 rear LCD preview, H.264 `SAR 27:32` signaling, and an MP4 `tkhd` `3840×2560` display matrix header. Because it requires a specific **mode-switching sequence** and **warm power-cycle recovery discipline**, it is NOT bundled in the default `sd-boot` or `all-mods` packs starting in `v1.0`. It is shipped in the standalone **`a7c-open-plugin-v1.0.1-optional-mods.zip`** archive alongside `SoftSkinMenu.mod`.

---

## 1. Installation (Pick Chinese OR English Build)

No USB session or boot-shell reinstall is required. With the camera **powered OFF**:

1. Extract `a7c-open-plugin-v1.0.1-optional-mods.zip` and choose ONE build under `OpenGate32/`:
   - **English status bar**: `OpenGate32/en/mods/OpenGate32.mod` (`7,020 B`, SHA-256 `0aabebf44edd8f039ca95a49df43d16df94758dd70c2f22247b1329bd8fe5fe4`)
   - **Chinese status bar**: `OpenGate32/zh/mods/OpenGate32.mod` (`7,036 B`, SHA-256 `ece9dd1d58488da03de7d7191b29a6c252a349f0f43d0412cb7ebf5114674e0b`)
2. Copy the chosen **`OpenGate32.mod`** to **`SD:/mods/OpenGate32.mod`** (do not copy both).
3. Eject safely, insert the SD card into the camera, **pull the battery for `>= 30s`**, power ON, wait 10–20s, and open `MENU` → tab 7 **`Mods`** → **`OpenGate 3:2`**.

---

## 2. Mandatory Usage Rules (Read Before Shooting)

1. **4K 24p NTSC ONLY**
   - Supports **ILCE-7C FW `2.00` + NTSC 4K 24p** only. **PAL 4K 25p is NOT supported.**
   - Do not toggle NTSC/PAL while OpenGate is enabled.
2. **Toggle ONLY in Full-Frame Photo Live-View**
   - Set the mode dial to **P/A/S/M Photo mode** with **APS-C/Super 35mm OFF**, open `MENU` → `Mods` → click **`OpenGate 3:2`**.
   - Once the status bar shows **`3:2 ON`**, switch the mode dial to **Movie (4K 24p)** to preview and record 3:2.
   - Compatible with High/Standard Display Quality, EVF, and `RearLcd60fps` (60 fps rear LCD).
3. **Warm Power-Cycle Recovery Rule (CRITICAL)**
   - **Normal shutdown**: Switch back to **Full-Frame Photo Live-View** and click **`OpenGate 3:2`** once until you see **`OFF`** or **`OFF(130)`** before turning the camera off.
   - **If you powered off via the switch while OpenGate was still ON**: After powering back on, **do NOT press Record directly!** Switch to **Full-Frame Photo Live-View** and click **`OpenGate 3:2`** once — it will show **`OFF(130)`** and cleanly restore stock 16:9. Click once more if you want to re-enter `3:2 ON`.
4. **Pure RAM & Complete Removal**
   - Zero `/setting/Backup.bin` writes and zero `/tmp_bt` logs by default.
   - Once enabled, the `libmpr.so` MP4 `tkhd` `3840×2560` hook stays resident until a **`>= 30s` battery pull** cold boot.
   - To uninstall, delete `SD:/mods/OpenGate32.mod` from the SD card and pull the battery for `>= 30s`.

---

## 3. `FSL1` Live Status Bar Reference

| English Build | Chinese Build | Meaning & Action |
| --- | --- | --- |
| `3:2 ON` | `3:2 ON` | OpenGate active — switch to Movie 4K 24p to record |
| `OFF` / `OFF(130)` | `OFF` / `OFF(130)` | Cleanly restored to stock 16:9 |
| `Need FF xx` | `需全幅 xx` | APS-C/Super 35mm is active; switch back to Full-Frame |
| `Need Photo xx` | `需P档 xx` | Not in Photo Live-View (e.g., Movie/Playback); switch to Photo mode to enable (zero writes) |
| `P to OFF xx` | `需P关 xx` | Not in Photo Live-View; switch back to Full-Frame Photo mode to disable (zero writes) |
| `NTSC Only` | `仅支持NTSC` | Camera is set to PAL; switch to NTSC (4K 24p) |
| `Pipe xxxx` / `Busy xxxx` | `管线 xxxx` / `需关 xxxx` | Pipeline busy; return to idle Photo Live-View and retry |
| `Rolled Back` | `写入已回滚` | Guard verification rolled back safely |
| `Conflict` / `Conf xxx:xxxx` | `互斥冲突` / `冲突 xxx:xxxx` | Incompatible hook/mod conflict detected; write refused |
| `Miss xxx:xxxx` | `缺 xxx:xxxx` | Expected anchor missing; fail-closed abort |
| `FW Mismatch` | `固件不匹配` | Body is not ILCE-7C FW 2.00; refused |
| `Sys Err` | `系统错误` | System check failed; safe abort |

---

## License & Attribution

- Contributed by `jerry` (`@jbera123`), hardened with project maintainers.
- Clean-Room **MIT License** — retains attribution to `jerry / jbera123`, `ivica00/bionz-x-research`, and `AlphaPrism-dev/prism-mods` (`14965ae2`).
