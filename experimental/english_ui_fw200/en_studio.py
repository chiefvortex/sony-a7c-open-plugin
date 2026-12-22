"""Translate the offline v1.0 Sound Studio, leaving its audio code intact.

Source: https://github.com/waisiwei17/sony-a7c-open-plugin
See LICENSE and NOTICE.
"""

import hashlib
import re

SOURCE_SHA256 = "57e6456cd919f6e4754e99ef0ce56483c064867126c2b216d296cdf795d0f86f"

TEXT = (
    ('<html lang="zh-CN">', '<html lang="en">'),
    (
        "Sony α7C 自定义快门音效转换工坊 (离线版)",
        "Sony α7C Shutter Sound Studio · Offline",
    ),
    ("Sony α7C 自定义快门音效转换工坊", "Sony α7C Shutter Sound Studio"),
    (
        "纯本地浏览器离线运行（支持 MP3 / WAV / M4A / OGG / FLAC），零上传、直接导出相机 <code>.bin</code>",
        "Convert audio to a camera-ready <code>.bin</code> file. Your audio stays in this browser.",
    ),
    ("点击选择或拖拽上传 MP3 / 音频文件", "Choose an audio file or drop it here"),
    (
        "自动跳过片头静音，支持可视化拖拽选取快门声片段（最长 ~1188 ms / 29,440 B）",
        "MP3, WAV, M4A, OGG or FLAC. Leading silence is skipped. Drag to set the start. Up to 1.18 seconds at 24 kHz.",
    ),
    (
        "尚未加载音频文件（也可点击右侧生成 1kHz 校准音体验）",
        "No file selected. Try the test tone to get started.",
    ),
    ("生成 1kHz 校准音", "Generate 1 kHz tone"),
    ("试听原片段", "Play original"),
    ("试听相机实机音质 (SDS ADPCM 24kHz)", "Preview camera sound"),
    ("起始位置 (点击波形可调)", "Clip start"),
    ("截取时长 (上限 ~1188ms)", "Clip length"),
    ("标准化峰值", "Peak level"),
    ("结尾淡出 (防爆音)", "Fade out"),
    ("目标硬件采样率", "Sample rate"),
    ("24000 Hz (默认/实证)", "24000 Hz (default)"),
    ("兼容保护", "Compatibility"),
    ("32B 对齐", "32-byte blocks"),
    ("避开 512 字节整数倍", "Avoid multiples of 512 bytes"),
    ("SD 音效 1 (前缀 01_)", "Sound 1 (01_)"),
    ("SD 音效 2 (前缀 02_)", "Sound 2 (02_)"),
    ("SD 音效 3 (前缀 03_)", "Sound 3 (03_)"),
    (
        'placeholder="输出文件名 (仅限英文/数字/下划线 .bin)"',
        'aria-label="Output filename" placeholder="Filename (letters, digits, hyphens or underscores).bin"',
    ),
    ("导出自定义音效 (.bin)", "Save sound (.bin)"),
    ("输出体积:", "File size"),
    ("实际时长:", "Duration"),
    ("等待导入音频", "Waiting for audio"),
    ("上机存放目录与用法：", "Use the sound on your camera"),
    (
        r"将导出的 Sony SDS ADPCM <code>.bin</code> 放入相机 SD 卡根目录下的 <code>\SOUNDS\</code> 文件夹（例如 <code>E:\SOUNDS\01_leica_m6.bin</code>，支持多文件按字母排序识别）。",
        "Copy the exported <code>.bin</code> file to <code>SOUNDS/</code> in the root of the SD card. "
        "The camera lists files alphabetically. Use a prefix like <code>01_</code> to set the order.",
    ),
    (
        r"把 <code>ShutterSound.mod</code> 放入 <code>\mods\</code> 后，插回相机<b>拔电池冷启动一次</b>，在 <code>菜单 ★ → 快门音效</code> 用 <code>◀▶</code> 选择音效/音量、按 <code>OK</code> 即时试听。",
        "With <code>ShutterSound.mod</code> in <code>mods/</code> and SD-Boot installed, insert the card while the camera is off. "
        "Remove the battery for 30 seconds, put it back and turn the camera on. "
        "Open <code>Mods → Shutter Sound</code>. Use <code>◀ ▶</code> to change the sound or volume and press <code>OK</code> to preview it."
        '<br />English edition based on the <a href="https://github.com/waisiwei17/sony-a7c-open-plugin">Sony α7C Open Plugin Project</a>.',
    ),
    ("${frames} 帧", "${frames} frames"),
    (
        "超出相机上限 (${MAX_BYTES} B)，请缩短截取时长",
        "Over the ${MAX_BYTES.toLocaleString()} B limit. Shorten the clip.",
    ),
    (
        r"就绪 (Sony SDS ADPCM · 可直接拷贝至 SD 卡 \\SOUNDS\\)",
        "Ready to save · Copy to SOUNDS/ on the SD card",
    ),
    (
        "已加载: ${file.name} (${app.srcRate} Hz, ${decoded.numberOfChannels} 声道, ${totalMs} ms)",
        "Loaded ${file.name} (${app.srcRate} Hz, ${decoded.numberOfChannels} ch, ${totalMs} ms)",
    ),
    (
        "已生成 1 kHz 采样率校准音 (${rate} Hz, 300 ms)",
        "Generated a 1 kHz test tone (${rate} Hz, 300 ms)",
    ),
)

# The original canvas has an intrinsic width of 880px. Let English labels
# wrap, and keep both it and the guide inside the screen on narrow devices.
STYLE = """
    #name-tip { display:block; font-size:12px; color:var(--muted); margin-top:6px; }
    #name-tip.long { color:#ffbc78; }
    .sub, .guide { overflow-wrap:anywhere; }
    .btn-row, .toolbar > div, .stats > span { min-width:0; max-width:100%; }
    .slot-btn { white-space:normal; }    .wrap, .card, .header > div, .field, .wave-wrap { min-width: 0; }
    .card { overflow-wrap: anywhere; }
    .field label { gap: 6px; flex-wrap: wrap; }
    .field label b { white-space: nowrap; }
    .guide a { color: var(--cyan); }
    .dropzone span { line-height: 1.5; }
    button.primary { color: #160b04; }
    @media (max-width: 480px) {
      body { padding: 12px 10px 24px; }
      .card { padding: 14px; }
      .dropzone { padding: 16px 10px; }
      .grid { grid-template-columns: 1fr; }
      .slots { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .slot-btn { padding: 8px 3px; }
      #btn-export { width: 100%; }
    }
"""


# Keep 03 + a space + a full xxxxx.bin filename within the camera's
# 137.5-unit sound column. Users may still type a longer filename.
NAME_LOGIC = r"""
    function showNameTip() {
      let name = ($("out-name").value || "01_fx.bin").trim().replace(/[^A-Za-z0-9_.-]+/g, "_");
      if (!name.toLowerCase().endsWith(".bin")) name += ".bin";
      const long = name.length > 9;
      $("name-tip").classList.toggle("long", long);
      $("name-tip").textContent = long
        ? "The name may be cut off on the camera. Use up to five characters before .bin."
        : "Use letters, numbers, hyphens or underscores. Choose a different name for each sound.";
    }
    $("out-name").addEventListener("input", showNameTip);
    showNameTip();
"""


def translate_studio(source: bytes) -> bytes:
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("Unsupported Sound Studio input")
    html = source.decode("utf-8")
    for old, new in TEXT:
        if html.count(old) != 1:
            raise ValueError(f"Unexpected Sound Studio label: {old!r}")
        html = html.replace(old, new)
    for field in ("start", "dur", "gain", "fade", "rate"):
        control = "sel-rate" if field == "rate" else "rng-" + field
        html = html.replace("<label><span>", f'<label for="{control}"><span>', 1)
    html = html.replace("  </style>", STYLE + "  </style>")
    if html.count("01_shutter.bin") != 2:
        raise ValueError("Unexpected Sound Studio filename")
    html = html.replace("01_shutter.bin", "01_fx.bin")
    html = html.replace(
        'aria-label="Output filename"',
        'aria-label="Output filename" aria-describedby="name-tip"',
    )
    line = next(v for v in html.splitlines() if 'id="out-name"' in v)
    html = html.replace(
        line, line + '\n          <small id="name-tip" aria-live="polite"></small>'
    )
    old = '      $("out-name").value = `${app.slotPrefix}${stem}.bin`;'
    if html.count(old) != 1:
        raise ValueError("Unexpected output name handler")
    html = html.replace(
        old,
        """      const tag = stem === "shutter" ? "fx" : stem === "1khz_cal" ? "1k" : stem.slice(0, 2);
      $("out-name").value = `${app.slotPrefix}${tag}.bin`;
      showNameTip();""",
    )
    html = html.replace("  </script>", NAME_LOGIC + "  </script>")
    if re.search(r"[\u3400-\u9fff]", html):
        raise ValueError("Untranslated Sound Studio text")
    return html.encode()
