# Sony α7C (ILCE-7C) Open Plugin Project — `v0.5.1` SD-Boot & Stage 3 Plugins

<p align="center"><strong>简体中文</strong> | <a href="README_EN.md">English</a></p>

> **官方发布地址**：**[https://github.com/waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin)**
> **许可证**：**PolyForm Noncommercial License 1.0.0**（**严格禁止任何商业用途；引用或二次分发须保留本仓库署名，详见 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)**）
> **支持机身与固件**：**仅限 Sony α7C 一代（`ILCE-7C`）+ 原厂固件 `Ver. 2.00`**（`/version.txt == 39119_05.2021111501`）

---

## 📖 项目简介（这是什么？）

这是一个专为 **Sony α7C 一代（`ILCE-7C`，原厂固件 `Ver. 2.00`）** 打造的**开源 SD 卡脱机功能扩展套件**——在不修改相机 `/usr` 或刷写任何固件分区的前提下，为 α7C 带来一套可通过第 7 页 `Mods` 菜单或触控直接调用的现代机身能力：

- 🎨 **机内创意外观与胶片模拟（`LookPicker.mod`）**：内置 α7C 专属调校 18 档直出预设（索尼创意外观 / 富士胶片模拟 / 理光 GR）+ 6 轴微调 + `/ZVC/` `.cube` 滤镜热导入；
- 👆 **原生全菜单与弹窗触控（`MenuTouchFull.mod`）**：直接点按/滑动操作原生主菜单、`Fn` 12 宫格、左侧参数列与确认弹窗；
- 🖥️ **背屏硬件色彩校准（`ScreenCal.mod`）**：纯硬件显示管线实时矫正 α7C 背屏偏黄偏绿，提供 sRGB D65 预设与 8 轴微调，**绝不影响直出 JPG / RAW 色彩**；
- 📐 **取景构图遮罩与无损裁切（`AspectCrop.mod`）**：9 档宽银幕/中画幅取景框（含 `65:24` XPan）与机内频域无损 JPEG 裁切（输出至 `SD:/CROP/`）；
- 🔊 **自定义电子快门音（`ShutterSound.mod`）**：3 档内置音色 + 4 档不变调音量 + SD 卡 `/SOUNDS/*.bin` 热替换（配套离线浏览器音效工坊）。

> **安全边界**：零系统分区写入，支持 SD 卡根目录建 0 字节空文件 `A7C_OFF` 临时跳过回原厂，或随时运行 `--mode uninstall` 彻底卸载；拔插电池冷启即可干净切换插件态与纯原厂态。

---

## 📦 关于本版本发布形式

`v0.5.1` 在稳固 **SD 卡脱机自动加载底座（Stage 2.3）** 与 **α7C 专属机内色彩优化**的基础上，联合升级 **`ScreenCal.mod` v2.2.3**（硬件矩阵色偏修复 + sRGB D65 零压黑预设 + `[RGB]`/亮度 8 轴微调 + 75% 纯灰侧栏拖拽触控）与 **`MenuTouchFull.mod` v3.5.4**（主菜单实时模型同步 + `Fn` 12 宫格全区直触 + 拍摄/Fn 左侧列表 + 通用确认弹窗），并与 **`AspectCrop.mod` v1.0**、**`ShutterSound.mod` v2.1** 共同组成 5 模块共存套件。本阶段继续免费提供**经离线仿真与多轮真机实测验收的预编译升级包**，并保持**全部一键安装/升级/卸载脚本、USB 通信层（MIT）、SD 卡工具、`.cube` 滤镜打包工具与离线音效工坊 HTML 完全明文开源**（可逐行审计，确认绝不触碰 `/usr` 或任何原厂固件分区）。**已装过 `v0.3.x` / `v0.4.0` / `v0.5.0` 的老用户无需再连电脑或重装底座**，直接更新 SD 卡 `/mods/` 并拔电池冷启动一次即可启用全部新功能！

*(注：早期纯 RAM 零写入版本 `v0.2.2-beta` 仍完整保留于历史 Tag 与 [`release/beta-stage1-ram/`](release/beta-stage1-ram/) 中，喜欢“拔电池即零痕迹”的用户可继续选用。)*

---

## ✨ `v0.5.1` 五模块全功能亮点

> [!IMPORTANT]
> **🔥 `v0.5.1` 本次核心升级速览**：本版**仅更新了 2 个核心插件**——**`ScreenCal.mod` v2.2.3**（修复硬件矩阵列主序打包导致的偏绿/偏粉、新增零压黑 sRGB D65 预设与 `[RGB]`/亮度共 8 轴调节、75% 纯中性灰侧栏支持连续拖动）与 **`MenuTouchFull.mod` v3.5.4**（修复触控切页/滑页后右列显示与弹窗跳回默认第 1 项，同步修好 Tab 1 第 4 页/空页、`Fn` 最右列与左侧列表/确认弹窗触控）。**已装 `v0.5.0` 的老用户无需重装底座，去 Releases 下载 `a7c-open-plugin-v0.5.1-update-only.zip` 解压 `mods/` 覆盖进 SD 卡即可；想要齐 5 个最新插件可下载 `a7c-open-plugin-v0.5.1-all-mods-only.zip`。**

### 📋 全量 `.mod` 插件文件名与功能对照表

> 不确定 SD 卡 `mods/` 里每个 `.mod` 文件对应什么功能，或从旧版（`v0.2.x` / `v0.3.x` / `v0.4.0` / `v0.5.0`）升级不知如何取舍时，请直接对照下表：

| 插件文件名 | 版本 / 体积 | 核心功能简介 | 分发方式 / 引入版本 |
| --- | --- | --- | --- |
| `MenuTouchFull.mod` | **`v3.5.4`** (`11.3 KiB`) | **原生全菜单触控**（主菜单/Tab 1 第 4 页/空页滑动与实时模型值同步、1,500+ 居中弹窗拖动直选、`Fn` 12 宫格全区触控、拍摄左侧列表防误触与通用确认弹窗） | 默认预装（**`v0.5.1` 重大升级**） |
| `LookPicker.mod` | `v2.2.3` (`61.6 KiB`) | 机内实时创意外观与胶片模拟（内置 α7C 专属校色 18 档 + 6 轴微调 + SD `/ZVC/` 热导入，配套 `ZVC/a7c_extra_11.bin`） | 默认预装（`v0.1+`，`v0.3.0` 重调） |
| `AspectCrop.mod` | `v1.0` (`23.8 KiB`) | 构图遮罩与机内无损 JPEG 裁切（9 档自定义画幅含 `65:24` XPan，裁切输出至 `SD:/CROP/`） | 默认预装（`v0.4.0` 新增） |
| `ShutterSound.mod` | `v2.1` (`13.4 KiB`) | 自定义电子快门音（内置 3 音色 + 4 档不变调音量 + SD `/SOUNDS/*.bin`，配套离线音效工坊 `a7c_sound_studio.html`） | 默认预装（`v0.4.0` 新增） |
| `ScreenCal.mod` | **`v2.2.3`** (`16.1 KiB`) | **硬件屏幕校色**（矩阵色偏修复 + sRGB D65 零压黑预设 + `[RGB]`/亮度 8 轴微调 + 75% 纯灰侧栏拖拽触控 + LCD/EVF 分离，绝不影响直出照片色彩） | 默认预装（`v0.5.0` 新增，**`v0.5.1` 重磅升级**） |
| `SoftSkinMenu.mod` | 社区 PR #5 (`288 B`) | 解锁相机设置 1 第 `14/14` 页原厂「柔肤效果」菜单（仅对静态拍照 JPEG 生效，移除前须先设回「关」） | **可选实验**（独立 `optional-soft-skin.zip`，不默认打入） |

### 0. `v0.5.1` 联合升级 & 阶段 3 插件：`ScreenCal.mod` v2.2.3、`MenuTouchFull.mod` v3.5.4、`AspectCrop.mod` v1.0 & `ShutterSound.mod` v2.1
- **`ScreenCal` v2.2.3（硬件矩阵色偏修复 + `[RGB]` 8 轴微调 + 连续触控）**：
  - **硬件矩阵色偏彻底修复**：修正 VPH 3×3 矩阵硬件寄存器列主序打包问题，彻底消除调节饱和度时偏绿/偏洋红以及内置预设白墙偏粉的色偏现象，白平衡在饱和度调整全区间保持中性准确（纯内存运行，**绝不修改 `/setting/Backup.bin`，绝不改变直出 JPG / RAW 成片色彩**，拔电池冷启动即恢复原厂）；
  - **全新 sRGB D65 基准预设（不压黑不过亮）**：内置预设全面采用减法白平衡，首开默认切换为 **`01 sRGB 标准`**（纯平 LUT 零暗部压死），新增 **`02 sRGB 柔和`**（温和色域收敛感 + 柔和低反差）与不压黑版 **`03 通透自然`** / **`04 户外强光`**，另保留 **`00 原厂默认`** 与一键 `[原屏 A/B]` 对比、`[重置]`；
  - **新增 `[RGB]` 独立三通道与 `亮度`（共 8 轴精细微调）**：`[微调]` 扩展为 `冷暖 / 绿品 / 饱和`（各 `-10..+10`）与细腻 `反差`（`-8..+8`）；顶栏新增第 3 页 **`[RGB]`**，提供 **`红 R / 绿 G / 蓝 B`（`-15..+15`）** 及 **`亮度`（`-10..+10`，负值匀降不过暗、正值提亮不溢高光）**，按左键可从预设页一键直达，支持取景与相册回放双场景及全三通道矩阵/LUT 自愈监视；
  - **75% 透明纯灰窄浮层 + 连续触控顺滑升级**：菜单重构为无偏色纯灰 ~75% 透视悬浮窄栏，去除了冗余暗底与微绿色调；整栏左移 `18 px`、增高顶栏页签并支持滑条行内按住左右连续拖动调节，彻底解决右边缘 `[RGB]` 页签难按与快点丢点问题；默认 `仅背屏` 生效，凑近 EVF 自动还原原厂态。
- **`MenuTouchFull` v3.5.4（主菜单实时模型同步 + `Fn` / 二级列表 / 确认弹窗全触控）**：
  - **主菜单选项值同步与防跳变**：补全触控切页签/滑页/点页点时原生菜单模型同步链与跨页签模式预备，彻底解决此前切页后右列显示值及二级弹窗高亮项停留在默认第 1 项的问题，同时修复 Tab 1 第 4 页与空「我的菜单」页滑页，并加入异步写入窗口与忙态守卫；
  - **`Fn` 12 宫格右列死角修复 + 拍摄左侧列表 + 通用确认弹窗**：扩展 `Fn` 网格热区解决最右列（右上/右下）难按问题，并完整支持 `ISO` / 白平衡 / 对焦等左侧竖列（防重叠抢触、拖动滚动、轻点进入）及回放删除/重置/格式化/警告弹窗安全二次确认（兄弟浮层展开时自动让出触控）。
- **`AspectCrop` v1.0（构图遮罩与机内无损裁切）**：
  - **9 档自定义构图比例**：内置 `17:6`、`65:24`（哈苏 XPan，默认）、`2.39:1`、`2.35:1`、`21:9`、`7:6`、`5:4`、`4:5`、`9:16`（已剔除机身自带 `3:2/4:3/16:9/1:1`），支持 `45% / 70% / 全黑 / 仅线框` 4 种遮幅样式、`无 / 构图框 / 三分线` 3 种辅助线与 `去底栏 / 全屏` 2 种显示区域；
  - **取景联动与零残留**：开启遮罩时纯内存自动隐藏索尼原生九宫格（关闭自动还原，绝不修改 `Backup.bin`）；进入菜单、`Fn` 或回放时自动隐藏，退出自动恢复；完整自适应电子取景器（EVF）与背面屏幕（LCD）；
  - **触控 + 物理按键协同**：侧栏打开时支持方向键上下、后拨轮切换比例，中键（OK）确认收起，MENU 键关闭；面板收起后按键 100% 交还相机原厂功能；
  - **SD 卡目录要求与机内真·无损裁切（可选）**：仅用构图遮罩无需额外建目录；**如需开启「`自动裁切`」或点击「`[裁最新]`」，请提前在 SD 卡根目录手动新建全大写空文件夹 `CROP`（`SD:/CROP/`）**。插件会以频域 MCU 级无损方式直出裁剪后 JPG 至 `SD:/CROP/` 并更新 EXIF 宽高与清除未裁缩略图；**绝不修改 `DCIM/` 原图、`.ARW` RAW 文件与机身照片数据库（安全零损库设计）**（裁剪图请用读卡器查看，不会出现在相机回放相册里）；
  - **为什么裁切需要几秒到十余秒（并非相机卡死）**：α7C 的嵌入式 ARM Cortex-A5 处理器没有开放给插件调用的硬件 JPEG 裁切加速器，插件必须在 CPU 上对 24MP 原图做**纯软件频域位流无损重组**并写回 SD 卡；为保证取景不掉帧、不触发异常重启，插件**故意以每帧约 8 ms CPU 时间片在后台低负载分片运行**，且开启「自动裁切」时拍完后会先等待约 1–2 秒确认原图落盘。因此单张通常需要 **数秒至十余秒**，**屏幕左上角会持续显示百分比进度（`无损裁切 XX%` / `裁切中 XX%` → `已存 CROP/DSCxxxxx.JPG`），属于正常后台处理，请勿误以为卡死或中途关机/拔卡**；建议使用 U3/V30+ 高速卡，连拍时关闭自动裁切。
- **`ShutterSound` v2.1（自定义电子快门音 + 离线音效工坊）**：
  - **3 档截然不同的内置音色 + SD 卡热加载**：内置「原厂默认 / 机械咔嚓 / 轻快点按」3 种明显区分音色，并自动扫描 SD 卡 **`\SOUNDS\*.bin`** 显示真实文件名；
  - **灰黑白极简悬浮卡交互**：精简为 `模块开关`、`快门音效`、`音效音量`（25/50/75/100% Sony SDS ADPCM 无损移位线性缩放，调音量不变调）、`防抖间隔`（25–300 ms）4 行；`◀▶`/拨盘静默切换，按 `OK` 或点触音效/音量行即时试听，按 `MENU` 或点卡片外退出；
  - **随包离线转换工具（`a7c_sound_studio.html`）**：浏览器本地打开即可零上传将 MP3/WAV/M4A/OGG/FLAC 转换为相机原生 **Sony 24 kHz SDS ADPCM `.bin`**，支持波形选区、1 kHz 测试音与实机音质预听。

### 1. 告别每次连电脑：SD 卡脱机自动加载
- **一次配置，插卡即用**：在机身安装轻量化引导壳（`62.6 KiB`，零 `/usr` 与系统分区写入），此后插着带 `/mods/` 的 SD 卡开机，静待约 **10～20 秒**即可自动出现第 7 页 **`Mods`**；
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

*(同步保留 `MenuTouchFull` v3.5.4 全菜单与 `Fn` / 左侧列表 / 弹窗触控，以及 `LookPicker` v2.2.3 全中文玻璃侧栏、6 轴纯内存硬件实时微调与 `.cube` 自助打包工具；5 模块同卡共仅 `126.2 KiB`，互不冲突。)*

---

## 🚀 快速开始（支持 AI 一键部署 & 手动安装 & 四类用户升级）

### 方式一：让 AI Agent 照着手册帮你零失误部署 / 升级（推荐最省心）
下载 [**Releases**](https://github.com/waisiwei17/sony-a7c-open-plugin/releases) 中的 **`a7c-open-plugin-v0.5.1-sd-boot.zip`**（或直接拉取本仓库 `release/v0.3-sd-boot/`），对你的 AI 助手发送：
> **「请阅读 `DEPLOY_FOR_AGENT.md`，先确认我的相机属于哪一类用户，严格照步骤用 `deploy_a7c_sd_boot.py` 帮我安全写卡、校验并安装/升级 Sony α7C (FW 2.00) v0.5.1。」**

👉 新版 AI 部署手册：**[`DEPLOY_FOR_AGENT.md`](DEPLOY_FOR_AGENT.md)**
👉 用户升级路径 & 常见问答：**[`docs/UPGRADE_AND_FAQ.md`](docs/UPGRADE_AND_FAQ.md)**

### 用户升级速查表

| 你的当前状态 | 操作要点 |
| --- | --- |
| **`0. 已安装过本项目 v0.3.x / v0.4.0 / v0.5.0 SD 自启版`** | ✅ **无需连电脑 / 无需重装底座！** 在 Releases 下载对应精简包（`v0.5.0` 老用户仅需更新本次改动可下 **`a7c-open-plugin-v0.5.1-update-only.zip`**；想一次同步全部 5 个核心插件可下 **`a7c-open-plugin-v0.5.1-all-mods-only.zip`**，解压直接就是 `mods/` 文件夹）：<br>① 关机取出 SD 卡，把包内的 `mods/*.mod` 复制覆盖进 **`SD:/mods/`**；<br>② 如需用机内无损裁切请在卡根目录新建空文件夹 **`CROP`**（`SD:/CROP/`），如需自定义快门音可建 **`SOUNDS`**（`SD:/SOUNDS/`）；<br>③ 插回相机并**拔电池静置 30 秒以上冷启动**，开机等 10–20 秒后即可使用 |
| **1. 全新用户（从未装过）** | 准备 α7C 一代 FW `2.00` + 蓝牙开/飞行模式关 → 用 `prepare-sd` 或读卡器复制 `sd_card_files/`（`mods/` + `ZVC/`）到 SD 卡 → 走两阶段 Zadig 驱动运行一次 `install` → 拔电池 30 秒冷启 |
| **2. 本项目旧版纯 RAM 用户（`v0.1.x` / `v0.2.x`）** | 无需卸驱动！拔电池清旧内存 → 用 `prepare-sd` 写入 `mods/` 与扩展包（原 `/ZVC/` 滤镜自动保留）→ 连线跑一次 `install` 升级为脱机自启 |
| **3. 装过其它第三方持久自启版的用户** | ⚠️ **务必先按原项目方法彻底卸载干净并拔电池重启确认回原厂**！新版部署器检测到未知预加载项会自动**安全拦截拒绝安装（退出码 `3`）**，防止钩子冲突 |

### 方式二：自己手动安装（Windows 双击菜单 / macOS / Linux）
不想借助 AI Agent、希望自己一步步手动安装的摄影师，请直接阅读手把手分步教程：

👉 **完整手动安装指南（含两阶段 Zadig 图解步骤、macOS/Linux 命令与常见报错速查）**：**[`docs/MANUAL_INSTALL.md`](docs/MANUAL_INSTALL.md)**

- 下载并解压 `a7c-open-plugin-v0.5.1-sd-boot.zip` 后，Windows 用户直接双击 **`install_windows.bat`**，按 `[1] 离线自检 → [2] 写 SD 卡 → [3] 连线体检/绑驱动 → [4] 安装` 即可完成；macOS / Linux 命令行步骤亦已附在 [`docs/MANUAL_INSTALL.md`](docs/MANUAL_INSTALL.md) 第三节。
- *(注：`v0.3.1` 已修复旧版 `v0.3.0` 误导入 `axmlparserpy`/`typeconstants` 冗余依赖的问题，Python `3.10`–`3.15` 仅需 `requirements.txt` 中的 3 个最小依赖即可运行。)*

### 方式三：自制 SD 卡 `.cube` LUT 滤镜包
👉 打包与实机导入指南：**[`docs/LUT_IMPORT_GUIDE.md`](docs/LUT_IMPORT_GUIDE.md)**（内置零依赖工具 [`release/v0.3-sd-boot/a7c_pack_lut_bundle.py`](release/v0.3-sd-boot/a7c_pack_lut_bundle.py)）
👉 色彩调校思路与拍摄设置建议：**[`docs/COLOR_OPTIMIZATION.md`](docs/COLOR_OPTIMIZATION.md)**

---

## 🧩 可选社区实验插件（不默认安装，按需自选）

- **`SoftSkinMenu.mod`（α7C FW `2.00` 柔肤菜单解锁，社区 PR #5 `@reproducepark` 贡献）**：
  - **按需单独下载（不默认打包）**：该模块**未包含**在默认 `sd-boot.zip` / `update-only.zip` / `all-mods-only.zip` 安装包中。如需体验，可在 [**Releases**](https://github.com/waisiwei17/sony-a7c-open-plugin/releases) 页面最下方下载独立可选压缩包 **`a7c-open-plugin-v0.5.1-optional-soft-skin.zip`**（解压后将 `mods/SoftSkinMenu.mod` 拷入 `SD:/mods/` 并拔电池冷启），或前往 [`experimental/soft_skin_menu_fw200/`](experimental/soft_skin_menu_fw200/README.md) 查看源码、离线检查脚本与详细说明；
  - **机制与实拍边界**：纯内存修改索尼隐藏的菜单项计数（相机设置 1 第 `14/14` 页），显示原厂「柔肤效果」入口；**仅影响静态照片 JPEG（实时取景与录像预览均未观察到效果）**；
  - **⚠️ 两条必看使用注意**：① 首次在 `Mods` 页开启 `Soft Skin Menu` 后，请**按 `MENU` 退回取景再重开一次 `MENU`**，第 `14/14` 页第 4 项才会正常显示；② 柔肤等级由索尼写入机身持久设置（关闭或删除插件只会隐藏菜单、**不会**自动关闭柔肤），**移除或禁用本插件前务必先在原厂菜单里把柔肤效果设回「关」**。

---

## 📱 社区配套工具：CardPick

- **开源仓库**：[niubima948-ctrl/CardPick](https://github.com/niubima948-ctrl/CardPick)（PolyForm Noncommercial 1.0.0，严格非商用，保留本项目署名）
- **简介**：面向 Sony α7C 等微单摄影师的原生 Android 读卡选片与 SD 卡插件管理工具，支持手机直连读卡器高速选片导入与 `AspectCrop` 无损裁切图预览，并支持 α7C 开源插件的一键校验更新（纯 SHA-256 版本比对、备份回滚、SMOD/ZVC/SOUNDS 格式与硬上限校验）、手机素材库批量导入与在线滤镜包管理。

---

## 📁 仓库目录概览

```text
.
├── README.md                              # 项目主页（本文件）
├── DEPLOY_FOR_AGENT.md                    # ⭐ AI Agent 零失误安装/升级/卸载手册
├── LICENSE                                # PolyForm Noncommercial License 1.0.0
├── NOTICE                                 # 非商业用途与强制署名声明
├── THIRD_PARTY_NOTICES.md                 # 上游开源项目致谢与原始许可声明
├── docs/
│   ├── COLOR_OPTIMIZATION.md              # 色彩优化说明、对比图与自助适配思路
│   ├── LUT_IMPORT_GUIDE.md                # .cube 转 .bin 打包与 SD 卡导入指南
│   ├── MANUAL_INSTALL.md                  # ⭐ 手动安装全流程指南（Windows 双击 / Zadig / macOS / Linux）
│   ├── UPGRADE_AND_FAQ.md                 # 四类用户升级路径、日常切卡口诀与 FAQ
│   └── assets/                            # 3 张实拍新老对比图（已剥离全部 EXIF/ICC）
├── experimental/
│   └── soft_skin_menu_fw200/              # 🧩 可选社区实验插件：柔肤菜单源码、说明与 .mod（不默认安装）
└── release/
    ├── v0.3-sd-boot/                      # ⭐ 主力推荐：SD 卡脱机自启 + 全套 5 插件发行包
    │   ├── deploy_a7c_sd_boot.py          # 明文一键检查 / 写卡 / 安装 / 状态 / 卸载脚本
    │   ├── install_windows.bat            # Windows 双击菜单入口
    │   ├── MANUAL_INSTALL.md              # 打包随附手动安装教程副本
    │   ├── a7c_pack_lut_bundle.py         # .cube 转 ZVLOOK01 .bin 打包工具
    │   ├── a7c_sound_studio.html          # ⭐ 离线快门音效转换工坊（MP3/WAV -> Sony SDS ADPCM .bin）
    │   ├── MANIFEST.sha256                # 12 份预编译产物的精确 SHA-256 锁定清单
    │   ├── vendor_usb/                    # 明文 MIT USB 通信层
    │   ├── payloads/boot_shell/           # 机身引导壳 6 件套（64,088 B）
    │   └── sd_card_files/                 # SD 卡直拷文件夹（5 个 .mod + ZVC/a7c_extra_11.bin）
    └── beta-stage1-ram/                   # 备选：纯 RAM 零写入尝鲜包（v0.2.2-beta）
```

---

## 🙏 致谢与合规声明

本项目得以持续推进，离不开 Sony BIONZ X 开源社区各位先驱的研究成果与公开项目，谨向 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 中列出的全部上游开源仓库（`ivica00/bionz-x-research`、`harrisonzhenghanyu-web/a7c-look-picker`、`dino2048/ZV-E10-Custom-LUT`、`dino2048/zv-e10-toolkit`、`ma1co/Sony-PMCA-RE`、`nolan2628/ZVE10-Plugin`、`PCIEARIA/A6400-Extra-Menu`、`751K/sony-look-bridge`、`abpy/FujifilmCameraProfiles` 等）致以诚挚谢意。

- **严格非商业用途**：依据 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)，本项目代码、文档与预编译分发包永久免费用于个人摄影师研究与非商业交流，**严禁任何收费代装、淘宝/闲鱼/付费群倒卖、软硬件捆绑或去署名再分发**。
- **风险提示**：Sony / α7C / ILCE-7C 为 Sony Corporation 注册商标，本项目与索尼公司无关。请务必严格核对固件版本 `Ver. 2.00` 并遵循安全指引。

---

## 💬 反馈问题、Bug 与讨论组

欢迎在使用或升级过程中提交故障现象、机身行为或色彩建议（提交 Bug 时建议附上机身固件版本、部署阶段与相机日志或现象描述）：

- **GitHub Issues（推荐）**：[提交问题或功能建议](https://github.com/waisiwei17/sony-a7c-open-plugin/issues)
- **作者微信号**：`wxid_otx86wdj4kxe22`（添加请备注 `a7c`）
- **微信讨论组（`a7c-open-plugin`）**：

<p align="left">
  <img src="docs/assets/wechat_group_qr.jpg" width="240" alt="微信讨论组 a7c-open-plugin" />
</p>

> 提示：微信群二维码通常 7 天更新一次；若扫码提示过期，请先添加微信号 `wxid_otx86wdj4kxe22`（备注 `a7c`）或在 GitHub Issues 留言获取最新入群方式。
