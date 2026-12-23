# Sony α7C (ILCE-7C) Open Plugin Project — `v1.0.1` SD-Boot & Full Bilingual Suite

<p align="center"><strong>简体中文</strong> | <a href="README_EN.md">English</a></p>

> **官方发布地址**：**[https://github.com/waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin)**
> **许可证**：**PolyForm Noncommercial License 1.0.0**（**严格禁止任何商业用途；引用或二次分发须保留本仓库署名，详见 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)**）
> **支持机身与固件**：**仅限 Sony α7C 一代（`ILCE-7C`）+ 原厂固件 `Ver. 2.00`**（`/version.txt == 39119_05.2021111501`）

> [!NOTE]
> **机身固件为 `Ver. 2.03`？** 本仓库发行包**仅适用于 `Ver. 2.00`**；`Ver. 2.03` 用户请参阅下方 [社区固件移植入口](#community-fw203)（第三方独立维护，**严禁与 `Ver. 2.00` 文件混用**）。

---

## 📖 项目简介（这是什么？）

这是一个专为 **Sony α7C 一代（`ILCE-7C`，原厂固件 `Ver. 2.00`）** 打造的**开源 SD 卡脱机功能扩展套件**——在不修改相机 `/usr` 或刷写任何固件分区的前提下，为 α7C 带来一套可通过第 7 页 `Mods` 菜单或触控直接调用的现代机身能力：

- 🎨 **机内创意外观与胶片模拟（`LookPicker.mod` v2.3.1）**：内置 α7C 专属新调校 18 档直出预设（索尼创意外观 / 富士胶片模拟 / 理光 GR）+ 6 轴微调 + 无限次 `/ZVC/` `.cube` 滤镜热导入 + `SD:/ZVC/LOOK_LOG.TSV` 切换日志；
- 👆 **原生全菜单与弹窗触控（`MenuTouchFull.mod` v3.5.4）**：直接点按/滑动操作原生主菜单、`Fn` 12 宫格、左侧参数列与确认弹窗；
- 🖥️ **背屏硬件色彩校准（`ScreenCal.mod` v2.3.0）**：纯硬件显示管线实时矫正 α7C 背屏偏黄偏绿，提供 sRGB D65 预设与 8 轴微调，**绝不影响直出 JPG / RAW 色彩**；
- 📐 **取景构图遮罩与无损裁切（`AspectCrop.mod` v1.1）**：9 档宽银幕/中画幅取景框（含 `65:24` XPan）与机内频域无损 JPEG 裁切（输出至 `SD:/CROP/`）；
- 🔊 **自定义电子快门音（`ShutterSound.mod` v2.2）**：3 档内置音色 + 4 档不变调音量 + SD 卡 `/SOUNDS/*.bin` 热替换（配套离线浏览器音效工坊）；
- ⚡ **背屏 60fps 流畅取景（`RearLcd60fps.mod` v2.2，🆕 新增）**：解锁待机背屏真 **59.94 fps（NTSC）/ 50.00 fps（PAL）** 实时取景，开关即刻生效、零 `Backup.bin` 写入；
- 🌍 **首次推出全英文版 `.mod`（1:1 对等体验）**：6 个核心稳定插件与可选 `OpenGate32.mod` 均同步提供纯英文版（`sd-boot-en.zip` / `all-mods-en.zip` / `DEPLOY_FOR_AGENT_EN.md`）；
- 🎬 **可选进阶：4K 24p 3:2 开放式取景 OpenGate（`OpenGate32.mod`，社区 `@jbera123` 贡献）**：收录于独立可选包 **`a7c-open-plugin-v1.0.1-optional-mods.zip`**（附完整使用注意事项 `README_OpenGate32.md`）。

> **🏆 特别致谢**：衷心感谢 **`jerry`（[@jbera123](https://github.com/jbera123)）** 贡献 `zvc_fl4.ko`（根治 Issue #2 的 8 次切包限制 + Auto HDR 零栈加固）与 `OpenGate32.mod`、**[@niubima948-ctrl](https://github.com/niubima948-ctrl)** 打造社区配套工具 **[CardPick（导片）](https://github.com/niubima948-ctrl/CardPick)**、**[@reproducepark](https://github.com/reproducepark)** 贡献 `SoftSkinMenu.mod`（PR #5）与英文 UI 润色 / 离线英文音效工坊（PR #13，已正式整合进 `v1.0.1`）、**[@yyffqq261020-yu](https://github.com/yyffqq261020-yu)** 独立维护 **[FW `2.03` 社区适配版](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter)**，以及所有持续反馈与贡献代码的社区开发者！

> **安全边界**：零系统分区写入，支持 SD 卡根目录建 0 字节空文件 `A7C_OFF` 临时跳过回原厂，或随时运行 `--mode uninstall` 彻底卸载；拔插电池冷启即可干净切换插件态与纯原厂态。

---

## 📦 关于本版本发布形式

`v1.0` 在全面加固 **SD 卡脱机自动加载底座与内核 `zvc_fl4.ko`（Stage 2.3.2，由 `jerry / @jbera123` 贡献两代 Grid 回收根治 Issue #2 与 Auto HDR 零栈加固）** 的基础上，同步对 **`ShutterSound.mod` v2.2**、**`ScreenCal.mod` v2.3.0**、**`AspectCrop.mod` v1.1** 与 **`LookPicker.mod` v2.3.1**（最新色彩标定 + `LOOK_LOG.TSV` 切换日志）进行全面升级，新增 **`RearLcd60fps.mod` v2.2（`背屏 60fps` / `Rear LCD 60fps`）**，并**首次发布全套英文版 `.mod` 插件**，与 **`MenuTouchFull.mod` v3.5.4** 共同组成 **6 个稳定核心模块默认套件**（中文 `130.9 KiB` / 英文 `130.6 KiB`）；**`OpenGate32.mod`（`OpenGate 3:2`，`jerry / @jbera123` 贡献）** 与 **`SoftSkinMenu.mod`（PR #5）** 则合并收录于独立的 **`optional-mods.zip`** 可选包中，默认安装更稳更省心！**已装过 `v0.3.x` / `v0.4.0` / `v0.5.x` 的老用户无需卸载旧版或重装 Zadig 驱动**，推荐下载完整包用 `--mode prepare-sd` + 原地 `--mode install --confirm-install` 升级底座与全部 `.mod` 并拔电池 30 秒冷启动！

*(注：早期纯 RAM 零写入版本 `v0.2.2-beta` 仍完整保留于历史 Tag 与 [`release/beta-stage1-ram/`](release/beta-stage1-ram/) 中，喜欢“拔电池即零痕迹”的用户可继续选用。)*

---

## ✨ `v1.0.1` 更新说明（整合 PR #13 英文 UI 润色与离线英文音效工坊）

> [!IMPORTANT]
> **🔥 `v1.0.1` 小更新速览**：本版将 **PR #13**（`@reproducepark` 贡献的润色英文文案与离线英文版 `a7c_sound_studio_en.html`）正式整合进官方源码编译与发布包。**机身 6 件套底座与中文版 `.mod` 字节完全未变**——**中文 `v1.0` 用户无需更新**；**英文 `v1.0` 用户免连 USB，仅下载 `all-mods-en.zip` 覆盖 `SD:/mods/` 并拔电池 30 秒冷启即可**；`v0.3.x–v0.5.1` 老用户请下 `sd-boot.zip` / `sd-boot-en.zip` 原地覆写重装。

### 📋 全量 `.mod` 插件文件名与功能对照表（6 默认核心 + 2 可选包插件 + 1 独立实验插件）

> 不确定 SD 卡 `mods/` 里每个 `.mod` 文件对应什么功能，或从旧版（`v0.2.x` / `v0.3.x` / `v0.4.0` / `v0.5.x`）升级不知如何取舍时，请直接对照下表：

| 插件文件名 | 版本 / 菜单名（中 / 英） | 核心功能简介 | 分发方式 / 引入版本 |
| --- | --- | --- | --- |
| `MenuTouchFull.mod` | `v3.5.4` · `Menu Touch Full` (`11.3 KiB`) | **原生全菜单触控**（主菜单/Tab 1 第 4 页/空页滑动与实时模型值同步、1,500+ 居中弹窗拖动直选、`Fn` 12 宫格全区触控、拍摄左侧列表防误触与通用确认弹窗） | 默认预装（`v0.5.1+`） |
| `LookPicker.mod` | **`v2.3.1`** · `Look Picker` (`61.5 KiB`) | **机内实时创意外观与胶片模拟**（更新 18 档专属标定、新增 `SD:/ZVC/LOOK_LOG.TSV` 切换日志接口、移除 `/dev/mmca*` 残留、日志封顶、浮层互斥，无限次 `/ZVC/` 热导入） | 默认预装（**`v1.0` 升级**） |
| `AspectCrop.mod` | **`v1.1`** · `Aspect Crop` (`26.4 KiB`) | **构图遮罩与机内无损 JPEG 裁切**（消除跨帧持句柄阻塞关机卸载、修复跨文件夹同名漏裁切与脏标记重绘，9 档画幅直出至 `SD:/CROP/`） | 默认预装（**`v1.0` 加固**） |
| `ShutterSound.mod` | **`v2.2`** · `快门音效` / `Shutter Sound` (`13.9 KiB`) | **自定义电子快门音**（修复 `GEN_Label` 越界与 42 槽虚表、彻底删除高危全局信号量钩子消除死锁，3 音色 + 不变调音量 + `SD:/SOUNDS/*.bin`） | 默认预装（**`v1.0` 加固**） |
| `ScreenCal.mod` | **`v2.3.0`** · `屏幕校色` / `Screen Cal` (`16.9 KiB`) | **硬件屏幕校色**（关闭/空闲态零 VPH MMIO 读取、时钟门控/全 `0` 复位守卫与 EVF/LCD 快照校验 + sRGB D65/`[RGB]` 8 轴拖拽，绝不影响直出照片色彩） | 默认预装（**`v1.0` 加固**） |
| `RearLcd60fps.mod` | **`v2.2`** · `背屏 60fps` / `Rear LCD 60fps` (`944 B`) | **背屏 60fps**（解锁待机背屏真 59.94 fps NTSC / 50.00 fps PAL，高/标画质与电池/USB 全场景即时生效，零 `Backup.bin` 写入） | 默认预装（**`v1.0` 新增**） |
| `OpenGate32.mod` | **MIT** · `OpenGate 3:2` (`6.9 KiB`) | **OpenGate 3:2**（`@jbera123` 贡献；4K 24p NTSC 4000 行全高读出 + 3:2 预览 + SAR 27:32 + `tkhd` 3840×2560，纯 RAM） | **可选进阶**（`optional-mods.zip`，附 `README_OpenGate32.md`） |
| `SoftSkinMenu.mod` | 社区 PR #5 · `Soft Skin Menu` (`288 B`) | 解锁相机设置 1 第 `14/14` 页原厂「柔肤效果」菜单（仅对静态拍照 JPEG 生效，移除前须先设回「关」） | **可选实验**（`optional-mods.zip`，不默认打入） |
| [`NativeT.mod`](experimental/remote_transfer_fw200/README.md) | 社区实验版（`16,864 B`） | 通过 USB 在同一会话中遥控相机并读取 SD 卡文件，需配套软件支持 Remote Transfer | **单独下载**，初始为关 |

### 0. `v1.0` 稳定性大扫除与阶段 3 插件核心能力
- **新增 `RearLcd60fps.mod`（`背屏 60fps`，v2.2）—— 真 60 fps 丝滑背屏取景**：
  - 解锁 Sony α7C 一代在日常待机取景下被固件限制为 30 fps 的机背 LCD 刷新率，还原真 **59.94 fps（NTSC）/ 50.00 fps（PAL）** 流畅实时取景（显示质量「高 / 标准」、电池供电与外接 USB/AC 供电全场景生效，对齐 EVF 取景器与半按快门对焦态流畅度）。
  - 在第 7 页签 `Mods` 菜单开启或关闭 **`背屏 60fps`** 后回到取景界面**即时生效**（无需晃动切入 EVF 触发刷新）；纯内存拦截、零 `Backup.bin` 改写、零新增 SMOD 钩子冲突、体积仅 `944 B`（开启期间待机功耗略增，关闭即回落 30 fps 省电态）。
- **新增 `OpenGate32.mod`（`OpenGate 3:2`，由 `jerry / @jbera123` 贡献）—— 4K 24p 3:2 开放式取景**：
  - 在 4K 24p NTSC 下读出完整 3:2 传感器高度（4000 行）并压缩进 3840×2160 画布，同步开启背屏 3:2 预览、H.264 SAR 27:32 标记与常驻 `libmpr.so` MP4 `tkhd` 3840×2560 显示尺寸；采用单入口动作开关 + `FSL1` 实时状态栏，默认零 `/tmp_bt` 日志，零 `Backup.bin` 写入。
  - **⚠️ 必看使用说明**：① 仅支持 **ILCE-7C FW 2.00** + **4K 24p NTSC**（不支持 PAL 4K 25p）；② 开关操作须在**全画幅拍照实时取景**下点击（兼容显示质量标准/高、EVF 与 `RearLcd60fps` 60fps；APS-C 拍照提示 `需全幅 xx`，录像/回放提示 `需P档 xx`/`需P关 xx` 且零写入/零 MMIO）；③ **暖开关机提示**：建议关机前先在拍照档关闭 OpenGate；若忘记关闭就直接电源键关机，下次开机**不要直接按录制**，先切回全幅拍照档点一次（会显示 `OFF(130)` 干净还原），要续录再点一次进 `3:2 ON`；④ 纯 RAM 运行，`libmpr.so` `tkhd` Hook 启用后随进程常驻，仅在拔电池 30 秒冷启动后彻底移除。
- **`LookPicker.mod` v2.3.1（新色彩标定 + `SD:/ZVC/LOOK_LOG.TSV` 切换日志）**：
  - 同步更新 α7C 18 档内置预设标定数据；在卡内已存在 `/ZVC/` 目录的前提下，收起面板且有效状态真实变化时向 `SD:/ZVC/LOOK_LOG.TSV` 追加 11 列纯文本记录（面板打开/调参期间 0 写卡，64 KiB 自动轮转，不建目录，全程 fail-silent，便于外部工具按 EXIF 时间窗整理照片）。
- **`v0.6.0` 底座与 4 插件加固要点**：
  - **机身引导壳 + 内核 `zvc_fl4.ko`（`71.7 KiB`）**：新增两代 Grid Bank（`current` / `previous`）+ `vfree` 延后回收彻底根治 Issue #2 满 8 次报错（实测 30+ 次无 `-28`）、Off 清残留 3D LUT Grid、Auto HDR/DRO 零栈 Gamma 路径、以及 `mlv2_guard` / `a7c_bootd` / `core.bin` 的 `SIGSTOP`/I-Cache/原子 `boot.guard`/热路径写序/AAPCS 栈对齐与蓝牙重启 `/tmp_bt` 重同步；
  - **`ShutterSound` v2.2 & `ScreenCal` v2.3.0 & `AspectCrop` v1.1 & `LookPicker` v2.3.1**：分别解决信号量全局 GOT 死锁/132B 越界、息屏/VPH 复位总线挂死与黑屏、跨帧 PrFILE 写句柄阻塞关机及 `/dev/mmca*` 与日志膨胀隐患。
- **阶段 3 核心插件细节**：
  - **`ScreenCal` v2.3.0（硬件矩阵色偏修复 + `[RGB]` 8 轴微调 + 连续触控 + 零 MMIO 空闲守卫）**：
  - **硬件矩阵色偏彻底修复**：修正 VPH 3×3 矩阵硬件寄存器列主序打包问题，彻底消除调节饱和度时偏绿/偏洋红以及内置预设白墙偏粉的色偏现象，白平衡在饱和度调整全区间保持中性准确（纯内存运行，**绝不修改 `/setting/Backup.bin`，绝不改变直出 JPG / RAW 成片色彩**，拔电池冷启动即恢复原厂）；
  - **全新 sRGB D65 基准预设（不压黑不过亮）**：内置预设全面采用减法白平衡，首开默认切换为 **`01 sRGB 标准`**（纯平 LUT 零暗部压死），新增 **`02 sRGB 柔和`**（温和色域收敛感 + 柔和低反差）与不压黑版 **`03 通透自然`** / **`04 户外强光`**，另保留 **`00 原厂默认`** 与一键 `[原屏 A/B]` 对比、`[重置]`；
  - **新增 `[RGB]` 独立三通道与 `亮度`（共 8 轴精细微调）**：`[微调]` 扩展为 `冷暖 / 绿品 / 饱和`（各 `-10..+10`）与细腻 `反差`（`-8..+8`）；顶栏新增第 3 页 **`[RGB]`**，提供 **`红 R / 绿 G / 蓝 B`（`-15..+15`）** 及 **`亮度`（`-10..+10`，负值匀降不过暗、正值提亮不溢高光）**，按左键可从预设页一键直达，支持取景与相册回放双场景及全三通道矩阵/LUT 自愈监视；
  - **75% 透明纯灰窄浮层 + 连续触控顺滑升级**：菜单重构为无偏色纯灰 ~75% 透视悬浮窄栏，去除了冗余暗底与微绿色调；整栏左移 `18 px`、增高顶栏页签并支持滑条行内按住左右连续拖动调节，彻底解决右边缘 `[RGB]` 页签难按与快点丢点问题；默认 `仅背屏` 生效，凑近 EVF 自动还原原厂态。
- **`MenuTouchFull` v3.5.4（主菜单实时模型同步 + `Fn` / 二级列表 / 确认弹窗全触控）**：
  - **主菜单选项值同步与防跳变**：补全触控切页签/滑页/点页点时原生菜单模型同步链与跨页签模式预备，彻底解决此前切页后右列显示值及二级弹窗高亮项停留在默认第 1 项的问题，同时修复 Tab 1 第 4 页与空「我的菜单」页滑页，并加入异步写入窗口与忙态守卫；
  - **`Fn` 12 宫格右列死角修复 + 拍摄左侧列表 + 通用确认弹窗**：扩展 `Fn` 网格热区解决最右列（右上/右下）难按问题，并完整支持 `ISO` / 白平衡 / 对焦等左侧竖列（防重叠抢触、拖动滚动、轻点进入）及回放删除/重置/格式化/警告弹窗安全二次确认（兄弟浮层展开时自动让出触控）。
- **`AspectCrop` v1.1（构图遮罩与机内无损裁切）**：
  - **9 档自定义构图比例**：内置 `17:6`、`65:24`（哈苏 XPan，默认）、`2.39:1`、`2.35:1`、`21:9`、`7:6`、`5:4`、`4:5`、`9:16`（已剔除机身自带 `3:2/4:3/16:9/1:1`），支持 `45% / 70% / 全黑 / 仅线框` 4 种遮幅样式、`无 / 构图框 / 三分线` 3 种辅助线与 `去底栏 / 全屏` 2 种显示区域；
  - **取景联动与零残留**：开启遮罩时纯内存自动隐藏索尼原生九宫格（关闭自动还原，绝不修改 `Backup.bin`）；进入菜单、`Fn` 或回放时自动隐藏，退出自动恢复；完整自适应电子取景器（EVF）与背面屏幕（LCD）；
  - **触控 + 物理按键协同**：侧栏打开时支持方向键上下、后拨轮切换比例，中键（OK）确认收起，MENU 键关闭；面板收起后按键 100% 交还相机原厂功能；
  - **SD 卡目录要求与机内真·无损裁切（可选）**：仅用构图遮罩无需额外建目录；**如需开启「`自动裁切`」或点击「`[裁最新]`」，请提前在 SD 卡根目录手动新建全大写空文件夹 `CROP`（`SD:/CROP/`）**。插件会以频域 MCU 级无损方式直出裁剪后 JPG 至 `SD:/CROP/` 并更新 EXIF 宽高与清除未裁缩略图；**绝不修改 `DCIM/` 原图、`.ARW` RAW 文件与机身照片数据库（安全零损库设计）**（裁剪图请用读卡器查看，不会出现在相机回放相册里）；
  - **为什么裁切需要几秒到十余秒（并非相机卡死）**：α7C 的嵌入式 ARM Cortex-A5 处理器没有开放给插件调用的硬件 JPEG 裁切加速器，插件必须在 CPU 上对 24MP 原图做**纯软件频域位流无损重组**并写回 SD 卡；为保证取景不掉帧、不触发异常重启，插件**故意以每帧约 8 ms CPU 时间片在后台低负载分片运行**，且开启「自动裁切」时拍完后会先等待约 1–2 秒确认原图落盘。因此单张通常需要 **数秒至十余秒**，**屏幕左上角会持续显示百分比进度（`无损裁切 XX%` / `裁切中 XX%` → `已存 CROP/DSCxxxxx.JPG`），属于正常后台处理，请勿误以为卡死或中途关机/拔卡**；建议使用 U3/V30+ 高速卡，连拍时关闭自动裁切。
- **`ShutterSound` v2.2（自定义电子快门音 + 离线音效工坊）**：
  - **3 档截然不同的内置音色 + SD 卡热加载**：内置「原厂默认 / 机械咔嚓 / 轻快点按」3 种明显区分音色，并自动扫描 SD 卡 **`\SOUNDS\*.bin`** 显示真实文件名；
  - **灰黑白极简悬浮卡交互**：精简为 `模块开关`、`快门音效`、`音效音量`（25/50/75/100% Sony SDS ADPCM 无损移位线性缩放，调音量不变调）、`防抖间隔`（25–300 ms）4 行；`◀▶`/拨盘静默切换，按 `OK` 或点触音效/音量行即时试听，按 `MENU` 或点卡片外退出；
  - **随包离线转换工具（`a7c_sound_studio.html`）**：浏览器本地打开即可零上传将 MP3/WAV/M4A/OGG/FLAC 转换为相机原生 **Sony 24 kHz SDS ADPCM `.bin`**，支持波形选区、1 kHz 测试音与实机音质预听。

### 1. 告别每次连电脑：SD 卡脱机自动加载
- **一次配置，插卡即用**：在机身安装轻量化引导壳（`71.7 KiB`，零 `/usr` 与系统分区写入），此后插着带 `/mods/` 的 SD 卡开机，静待约 **10～20 秒**即可自动出现第 7 页 **`Mods`**；
- **SD 卡热扩展新插件与新滤镜**：后续新增 `.mod` 插件或 `.bin` 滤镜包，只需将 SD 卡插回读卡器拷贝进 `/mods/` 或 `/ZVC/` 目录即可生效，日常无需再连电脑；
- **安全切换原厂状态**：需要从插件卡切换回普通白卡恢复原厂 6 页签（或从普通卡换回插件卡）时，**拔插一次电池冷启动**即可 100% 干净切换；
- **临时跳过与彻底卸载**：在 SD 卡根目录新建 0 字节空文件 `A7C_OFF`（或关闭蓝牙）可临时跳过插件以纯原厂开机；随时连一次电脑运行 `--mode uninstall` 可彻底清除机身引导壳。

### 2. α7C 专属机内色彩优化（内置 18 档全面重调 + 实拍对比）
针对原版上游默认滤镜在 α7C 一代实拍偏灰、欠饱和及肤色/青红偏移的问题，我们针对 α7C 硬件管线对内置 18 档滤镜进行了全新专属调校（技术思路与自助调色指南详见 👉 **[`docs/COLOR_OPTIMIZATION.md`](docs/COLOR_OPTIMIZATION.md)**）。

以下对比图均为同一台 **Sony α7C（FW `2.00`）真机直出实拍**（左为无调色原片参考，**上排蓝色角标为旧版输出，下排橙色角标为本版 α7C 专属优化输出**）：

- **01–08 索尼创意外观（`ST / PT / NT / FL / FL2 / FL3 / IN / SH`）**：改善旧版偏粉/偏品红与反差发闷，还原通透肤色与 `FL2 / FL3` 青绿暗调质感。
  ![01-08 索尼创意外观对比](docs/assets/color_compare_01_08_sony.jpg)

- **09–16 富士胶片模拟（`ClassicChrome / ClassicNeg / NostalgicNeg / Astia / Velvia / ProNegHi / ProNegStd / Provia`）**：彻底解决旧版约 `0.67×` 欠饱和与色相漂移，显著恢复 `ClassicNeg` 冷暖分离与 `NostalgicNeg` 琥珀影调。
  ![09-16 富士胶片模拟对比](docs/assets/color_compare_09_16_fuji.jpg)

- **17–18 理光胶片风格（`GR_Positive / GR_Negative`）**：摆脱旧版平淡发灰感，还原 `GR_Positive` 高反差浓郁正片感与 `GR_Negative` 柔和低饱青灰胶片色调。
  ![17-18 理光胶片对比](docs/assets/color_compare_17_18_ricoh.jpg)

### 3. 随包附带「11 档精选扩展滤镜包」及双版本 `FL2 / FL3` 说明
升级包 `release/v0.3-sd-boot/sd_card_files/ZVC/a7c_extra_11.bin` 已内置 11 款精选扩展预设，拷入 SD 卡 `/ZVC/` 后在 `Look Picker` 的 **`[导入]`** 页即可一键切入：
- **室内暖光专用：`FL2_Warm`、`FL3_Warm`**
  > **为什么会有两套 `FL2 / FL3`？**
  > 原厂创意外观在不同色温光源下会有明显响应差异。内置槽位的 **`FL2` / `FL3`** 针对**日光及标准中性白平衡**优化；而夜间、室内暖黄灯光（色温约 **`< 4700K`**）下若继续使用日光版可能略显偏青或不够温润，因此扩展包里单独准备了针对暖光优化的 **`FL2_Warm` / `FL3_Warm`**。**建议根据实拍环境的白平衡倾向自由选用，同时配合相机自带白平衡与偏移微调（正常前置生效）以获得最佳肤色与氛围。**
- **索尼风格补全**：`VV`、`VV2`、`BW`、`SE`
- **理光风格补全**：`GR_HardMono`（纯黑白零偏色高反差硬单色）、`GR_Monotone`、`GR_SoftMono`、`GR_Vivid`、`GR_Standard`

*(同步保留 `MenuTouchFull` v3.5.4 全菜单与 `Fn` / 左侧列表 / 弹窗触控，以及 `LookPicker` v2.3.1 玻璃侧栏、6 轴纯内存硬件实时微调与 `.cube` 自助打包工具；6 个核心模块同卡仅约 `131 KiB`，互不冲突。)*

---

## 🚀 快速开始（支持 AI 一键部署 & 手动安装 & 四类用户升级）

### 方式一：让 AI Agent 照着手册帮你零失误部署 / 升级（推荐最省心）
下载 [**Releases**](https://github.com/waisiwei17/sony-a7c-open-plugin/releases) 中的 **`a7c-open-plugin-v1.0.1-sd-boot.zip`**（英文版选 **`a7c-open-plugin-v1.0.1-sd-boot-en.zip`**，或拉取 `release/v0.3-sd-boot/`），对你的 AI 助手发送：
> **「请阅读 `DEPLOY_FOR_AGENT.md`，先确认我的相机属于哪一类用户，严格照步骤用 `deploy_a7c_sd_boot.py` 帮我安全写卡、校验并安装/升级 Sony α7C (FW 2.00) v1.0.1。」**

👉 中文 AI 部署手册：**[`DEPLOY_FOR_AGENT.md`](DEPLOY_FOR_AGENT.md)** ｜ English AI Guide：**[`DEPLOY_FOR_AGENT_EN.md`](DEPLOY_FOR_AGENT_EN.md)**
👉 用户升级路径 & 常见问答：**[`docs/UPGRADE_AND_FAQ.md`](docs/UPGRADE_AND_FAQ.md)**

### 用户升级速查表

| 你的当前状态 | 操作要点 |
| --- | --- |
| **`0. 已安装过 v1.0 SD 自启版`** | 中文版**无需更新**；英文版**免连 USB**，下载 `a7c-open-plugin-v1.0.1-all-mods-en.zip` 覆盖 `SD:/mods/` 并拔电池 30 秒冷启 |
| **`0b. 已安装过本项目 v0.3.x / v0.4.0 / v0.5.x SD 自启版`** | ✅ **无需卸载旧版、无需重装 Zadig 驱动！** 下载 **`a7c-open-plugin-v1.0.1-sd-boot.zip`**（英文版 `sd-boot-en.zip`）：<br>① 用读卡器跑一次 `--mode prepare-sd`（写入 6 个最新 `.mod`，保留原有 `/ZVC/` 与 `/SOUNDS/`）；<br>② 连线原地跑一次 `--mode install --confirm-install`（覆盖升级 6 件套底座与 `zvc_fl4.ko` 根治 Issue #2）；<br>③ 拔线并**拔电池静置 30 秒以上冷启动**。（补装/切语言可下 `all-mods-zh.zip` 或 `all-mods-en.zip`） |
| **1. 全新用户（从未装过）** | 准备 α7C 一代 FW `2.00` + 蓝牙开/飞行模式关 → 用 `prepare-sd` 或读卡器复制 `sd_card_files/`（`mods/` + `ZVC/`）到 SD 卡 → 走两阶段 Zadig 驱动运行一次 `install` → 拔电池 30 秒冷启 |
| **2. 本项目旧版纯 RAM 用户（`v0.1.x` / `v0.2.x`）** | 无需卸驱动！拔电池清旧内存 → 用 `prepare-sd` 写入 `mods/` 与扩展包（原 `/ZVC/` 滤镜自动保留）→ 连线跑一次 `install` 升级为脱机自启 |
| **3. 装过其它第三方持久自启版的用户** | ⚠️ **务必先按原项目方法彻底卸载干净并拔电池重启确认回原厂**！新版部署器检测到未知预加载项会自动**安全拦截拒绝安装（退出码 `3`）**，防止钩子冲突 |

### 方式二：自己手动安装（Windows 双击菜单 / macOS / Linux）
不想借助 AI Agent、希望自己一步步手动安装的摄影师，请直接阅读手把手分步教程：

👉 **完整手动安装指南（含两阶段 Zadig 图解步骤、macOS/Linux 命令与常见报错速查）**：**[`docs/MANUAL_INSTALL.md`](docs/MANUAL_INSTALL.md)**

- 下载并解压 `a7c-open-plugin-v1.0.1-sd-boot.zip`（或 `sd-boot-en.zip`）后，Windows 用户直接双击 **`install_windows.bat`**，按 `[1] 离线自检 → [2] 写 SD 卡 → [3] 连线体检/绑驱动 → [4] 安装` 即可完成；macOS / Linux 命令行步骤亦已附在 [`docs/MANUAL_INSTALL.md`](docs/MANUAL_INSTALL.md) 第三节。
- *(注：`v0.3.1` 已修复旧版 `v0.3.0` 误导入 `axmlparserpy`/`typeconstants` 冗余依赖的问题，Python `3.10`–`3.15` 仅需 `requirements.txt` 中的 3 个最小依赖即可运行。)*

### 方式三：自制 SD 卡 `.cube` LUT 滤镜包
👉 打包与实机导入指南：**[`docs/LUT_IMPORT_GUIDE.md`](docs/LUT_IMPORT_GUIDE.md)**（内置零依赖工具 [`release/v0.3-sd-boot/a7c_pack_lut_bundle.py`](release/v0.3-sd-boot/a7c_pack_lut_bundle.py)）
👉 色彩调校思路与拍摄设置建议：**[`docs/COLOR_OPTIMIZATION.md`](docs/COLOR_OPTIMIZATION.md)**

---

## 🧩 可选 MOD 合集（默认不安装，按需自选）

以下两个插件已统一打包进 **`a7c-open-plugin-v1.0.1-optional-mods.zip`**（未包含在默认 `sd-boot*.zip` / `all-mods-*.zip` 中），请先阅读各自说明后再拷入 `SD:/mods/` 并拔电池 30 秒冷启：

- **`OpenGate32.mod`（α7C FW `2.00` 4K 24p NTSC 3:2 开放式取景，协作者 `jerry / @jbera123` 贡献，Clean-Room MIT）**：
  - 提供中/英文两版 `.mod`（二选一），完整操作规则、**暖开关机恢复口诀**与 `FSL1` 状态栏对照表见 👉 **[`experimental/open_gate_fw200/README.md`](experimental/open_gate_fw200/README.md)**；
  - 仅支持 **4K 24p NTSC**，开关须在**全画幅拍照实时取景**下点击；若忘记关闭就暖关机，下次开机**不要直接按录制**，先切全幅拍照档点一次显示 `OFF(130)` 干净还原！
- **`SoftSkinMenu.mod`（α7C FW `2.00` 柔肤菜单解锁，社区 PR #5 `@reproducepark` 贡献）**：
  - 详见 [`experimental/soft_skin_menu_fw200/README.md`](experimental/soft_skin_menu_fw200/README.md)；
  - **机制与实拍边界**：纯内存修改索尼隐藏的菜单项计数（相机设置 1 第 `14/14` 页），显示原厂「柔肤效果」入口；**仅影响静态照片 JPEG（实时取景与录像预览均未观察到效果）**；
  - **⚠️ 两条必看使用注意**：① 首次在 `Mods` 页开启 `Soft Skin Menu` 后，请**按 `MENU` 退回取景再重开一次 `MENU`**，第 `14/14` 页第 4 项才会正常显示；② 柔肤等级由索尼写入机身持久设置（关闭或删除插件只会隐藏菜单、**不会**自动关闭柔肤），**移除或禁用本插件前务必先在原厂菜单里把柔肤效果设回「关」**。

## 独立实验插件（不含在发行压缩包中）

- **[Remote T (USB)](experimental/remote_transfer_fw200/README.md)** 适用于 α7C 一代 FW `2.00`。支持在同一 USB 会话中遥控相机并读取 SD 卡文件。电脑端应用需通过 Sony Camera Remote SDK 指定 `CrSdkControlMode_RemoteTransfer`。
  - 请先备份存储卡。仅将 [`NativeT.mod`](experimental/remote_transfer_fw200/NativeT.mod) 复制到 `SD:/mods/`。首次加载默认为**关**，切换时会将选择写回该文件。切换前请断开 USB。请等存储卡指示灯熄灭后再关机。
  - 每次冷启动后，请先打开并关闭一次 **MENU**，再接入 USB。试用前请阅读[安装、限制与移除说明](experimental/remote_transfer_fw200/README.md#setup-and-removal)。

---

## 🌐 社区生态与固件移植

> 以下项目均由社区开发者独立维护，遵循 **PolyForm Noncommercial 1.0.0**（严格非商用并保留本仓库署名）。相关使用咨询与 Bug 反馈请直接提交至对应项目仓库 Issues。

<a id="community-fw203"></a>

### 🔧 固件移植：Sony α7C FW `2.03` 社区适配版（`@yyffqq261020-yu`）

- **独立维护仓库**：[yyffqq261020-yu/sony-a7c-fw203-adapter](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter)（PolyForm Noncommercial 1.0.0，严格非商用，保留本项目署名）
- **适用范围**：仅限 **Sony α7C 一代（`ILCE-7C`）+ 原厂固件 `Ver. 2.03`**（当前主要提供中文版适配包，具体包含插件与实测覆盖范围以对方仓库最新 Release 说明为准）。
- **使用与安全须知**：
  - **严禁跨版本混用**：`Ver. 2.00` 与 `Ver. 2.03` 的安装器、机身底座（`/setting/a7c_boot/`）及 SD 卡 `.mod` 插件完全不通用，请勿混装或交叉升级；
  - **验证边界说明**：本仓库主线当前聚焦 `Ver. 2.00` 新功能研发，**未对 `Ver. 2.03` 适配包进行真机逐项验收**。安装或升级前，请务必阅读对方仓库的发布验证记录与 `KNOWN_ISSUES.md`，并自行核对下载文件 SHA-256 校验和。

### 📱 配套工具：CardPick（`@niubima948-ctrl`）

- **开源仓库**：[niubima948-ctrl/CardPick](https://github.com/niubima948-ctrl/CardPick)（PolyForm Noncommercial 1.0.0，严格非商用，保留本项目署名）
- **简介**：面向 Sony α7C 等微单摄影师的原生 Android 读卡选片与 SD 卡插件管理工具，支持手机直连读卡器高速选片导入与 `AspectCrop` 无损裁切图预览，并支持 α7C 开源插件的一键校验更新（纯 SHA-256 版本比对、备份回滚、SMOD/ZVC/SOUNDS 格式与硬上限校验）、手机素材库批量导入与在线滤镜包管理。

---

## 📁 仓库目录概览

```text
.
├── README.md                              # 项目主页（中文默认）
├── README_EN.md                           # English Homepage (1:1 parity)
├── DEPLOY_FOR_AGENT.md                    # ⭐ AI Agent 安装/升级/卸载手册（中文）
├── DEPLOY_FOR_AGENT_EN.md                 # ⭐ AI Agent Deploy & Upgrade Guide (English)
├── LICENSE                                # PolyForm Noncommercial License 1.0.0
├── NOTICE                                 # 非商业用途与强制署名声明
├── THIRD_PARTY_NOTICES.md                 # 上游开源项目致谢与原始许可声明
├── docs/
│   ├── COLOR_OPTIMIZATION.md              # 色彩优化说明、对比图与自助适配思路
│   ├── LUT_IMPORT_GUIDE.md                # .cube 转 .bin 打包与 SD 卡导入指南
│   ├── MANUAL_INSTALL.md                  # ⭐ 手动安装全流程指南（Windows 双击 / Zadig / macOS / Linux）
│   ├── UPGRADE_AND_FAQ.md                 # v1.0 升级一键指南、四类用户矩阵与 FAQ
│   └── assets/                            # 3 张实拍新老对比图（已剥离全部 EXIF/ICC）
├── experimental/
│   ├── open_gate_fw200/                   # 🧩 可选进阶插件：OpenGate32.mod（中/英版 + 双语使用注意事项）
│   ├── remote_transfer_fw200/             # 可选 USB 遥控与传输插件、源码及离线测试
│   └── soft_skin_menu_fw200/              # 🧩 可选社区实验插件：柔肤菜单源码、说明与 .mod
└── release/
    ├── v0.3-sd-boot/                      # ⭐ 主力推荐：v1.0.1 SD 卡脱机自启 + 核心 6 插件（中/英双版）
    │   ├── deploy_a7c_sd_boot.py          # 明文一键检查 / 写卡 / 安装 / 状态 / 卸载脚本（支持 --lang）
    │   ├── install_windows.bat            # Windows 双击菜单入口
    │   ├── MANUAL_INSTALL.md              # 打包随附手动安装教程副本
    │   ├── a7c_pack_lut_bundle.py         # .cube 转 ZVLOOK01 .bin 打包工具
    │   ├── a7c_sound_studio.html          # ⭐ 离线快门音效转换工坊（中文版，随 sd-boot.zip 分发）
    │   ├── a7c_sound_studio_en.html       # 🌍 离线快门音效转换工坊（英文版，PR #13，随 sd-boot-en.zip 分发）
    │   ├── MANIFEST.sha256                # 19 份预编译产物（含中/英）精确 SHA-256 锁定清单
    │   ├── vendor_usb/                    # 明文 MIT USB 通信层
    │   ├── payloads/boot_shell/           # 机身引导壳 6 件套（73,392 B）
    │   ├── sd_card_files/                 # SD 卡直拷文件夹（6 个核心中文 .mod + ZVC/a7c_extra_11.bin）
    │   └── sd_card_files_en/              # 6 个核心英文 .mod（供 all-mods-en / sd-boot-en 与 --lang en）
    └── beta-stage1-ram/                   # 备选：纯 RAM 零写入尝鲜包（v0.2.2-beta）
```

---

## 🙏 致谢与合规声明

本项目得以持续推进，离不开 Sony BIONZ X 开源社区各位先驱与协作者的研究成果与贡献——特别感谢 **`jerry`（[@jbera123](https://github.com/jbera123)）** 贡献 `zvc_fl4.ko`（根治 Issue #2）与 `OpenGate32.mod`、**[@niubima948-ctrl](https://github.com/niubima948-ctrl)** 打造社区配套工具 **[CardPick](https://github.com/niubima948-ctrl/CardPick)**、**[@reproducepark](https://github.com/reproducepark)** 贡献 `SoftSkinMenu.mod`（PR #5）与可选英文 UI / 离线英文音效工坊（PR #13）、**[@yyffqq261020-yu](https://github.com/yyffqq261020-yu)** 维护 **[FW `2.03` 社区适配版](https://github.com/yyffqq261020-yu/sony-a7c-fw203-adapter)**！谨向 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 中列出的全部上游开源仓库（`ivica00/bionz-x-research`、`harrisonzhenghanyu-web/a7c-look-picker`、`dino2048/ZV-E10-Custom-LUT`、`dino2048/zv-e10-toolkit`、`ma1co/Sony-PMCA-RE`、`nolan2628/ZVE10-Plugin`、`PCIEARIA/A6400-Extra-Menu`、`AlphaPrism-dev/prism-mods`、`751K/sony-look-bridge`、`abpy/FujifilmCameraProfiles` 等）致以诚挚谢意。

- **严格非商业用途**：依据 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)，本项目代码、文档与预编译分发包永久免费用于个人摄影师研究与非商业交流，**严禁任何收费代装、淘宝/闲鱼/付费群倒卖、软硬件捆绑或去署名再分发**。
- **风险提示**：Sony / α7C / ILCE-7C 为 Sony Corporation 注册商标，本项目与索尼公司无关。请务必严格核对固件版本 `Ver. 2.00` 并遵循安全指引。

---

## 💬 反馈问题、Bug 与讨论组

欢迎在使用或升级过程中提交故障现象、机身行为或色彩建议（提交 Bug 时建议附上机身固件版本、部署阶段与相机日志或现象描述）：

- **GitHub Issues（推荐）**：[提交问题或功能建议](https://github.com/waisiwei17/sony-a7c-open-plugin/issues)
- **作者微信号**：`wxid_otx86wdj4kxe22`（添加请备注 `a7c`）
- **微信讨论组（1 群快满，推荐新成员优先加 2 群）**：

<table>
  <tr>
    <td align="center"><strong>1 群：<code>a7c-open-plugin</code>（快满）</strong><br /><img src="docs/assets/wechat_group_qr.jpg" width="220" alt="微信讨论组 1 群 a7c-open-plugin" /></td>
    <td align="center"><strong>2 群：<code>a7c-open-plugin (2)</code>（推荐新入群）</strong><br /><img src="docs/assets/wechat_group_2_qr.jpg" width="220" alt="微信讨论组 2 群 a7c-open-plugin (2)" /></td>
  </tr>
</table>

> 提示：微信群二维码通常 7 天更新一次（当前有效期至 **12/28**）；若扫码提示过期或群已满，请先添加微信号 `wxid_otx86wdj4kxe22`（备注 `a7c`）或在 GitHub Issues 留言获取最新入群方式。
