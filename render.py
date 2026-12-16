#!/usr/bin/env python3
"""one-word-photo「一字。」照片体渲染器（多语言）。

一张日常照片，正中压一个霓虹词 + 空心圆环句号：草。楼。犬。dog。Stadt。
قارب。पहाड़。개。——任何语言都一样：一个类目名词，郑重其事地说一句废话。

用法:
    python3 render.py photo.jpg 犬                 # 中文单字，颜色自适应
    python3 render.py photo.jpg dog --scene animal # 英文一个词
    python3 render.py photo.jpg Stadt --scene architecture  # 德语，衬线
    python3 render.py photo.jpg قارب --scene old   # 阿拉伯语，RTL 自动排版
    python3 render.py photo.jpg 山 --font serif --color 绿
    python3 render.py photo.jpg 食 --avoid 青,绿    # 批量时避开上一张的颜色

多语言支持：自动识别文字系统（汉字/假名/谚文/拉丁/西里尔/希腊/阿拉伯/
希伯来/天城文/孟加拉/泰米尔/泰文/亚美尼亚/格鲁吉亚等全部 Unicode 常用
文字），按文字系统选对应 Noto 粗体（衬线/无衬线两档），复杂文字靠
libraqm 整形（阿拉伯连写、天城文合字、泰文声调符号），RTL 语言圆环
自动落在词的左侧（句尾侧）。词长自适应缩放：单字占 16%，长词等比缩小
到版心内，不许溢出、不许小成水印。

分工：选哪个词、衬线还是无衬线，是语义审美判断，由调用方（人或 Agent）
按 SKILL.md 的决策规则（含各语言选词表）决定；颜色由本脚本按「与画面
对撞」算法自动选，保证可读且不与画面和谐——和谐了，这张图就死了。
"""
import argparse
import colorsys
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# 霓虹色板：纯度拉满的屏幕色。名字 -> (hex, 色相°)
PALETTE = {
    "品红": ("#FF0090", 326),
    "红": ("#FF2A00", 10),
    "黄": ("#FFE600", 55),
    "绿": ("#00E600", 120),
    "青": ("#00E5E5", 180),
    "蓝": ("#0047FF", 220),
}
ALIASES = {"magenta": "品红", "pink": "品红", "red": "红", "yellow": "黄",
           "green": "绿", "cyan": "青", "blue": "蓝"}

# 潘通历年年度色（2000-2025）：名字 -> hex（近似色值）
PANTONE = {
    "2025摩卡慕斯": "#A47864", "2024柔和桃": "#FFBE98", "2023非凡洋红": "#BE3455",
    "2022长春花蓝": "#6667AB", "2021亮丽黄": "#F5DF4D", "2021极致灰": "#939597",
    "2020经典蓝": "#0F4C81", "2019活珊瑚": "#FF6F61", "2018紫外光": "#5F4B8B",
    "2017草木绿": "#88B04B", "2016粉晶": "#F7CAC9", "2016静谧蓝": "#92A8D1",
    "2015玛萨拉酒红": "#955251", "2014兰花紫": "#B565A7", "2013翡翠绿": "#009473",
    "2012探戈橘": "#DD4124", "2011忍冬红": "#D65076", "2010绿松石": "#45B5AA",
    "2009含羞草黄": "#F0C05A", "2008蓝鸢尾": "#5A5B9F", "2007辣椒红": "#9B1B30",
    "2006沙丘色": "#DECDBE", "2005蓝绿松": "#53B0AE", "2004虎百合": "#E2583E",
    "2003水天蓝": "#7BC4C4", "2002真红": "#BF1932", "2001紫红玫瑰": "#C74375",
    "2000蔚蓝": "#9BB7D4",
}
# 历史经典色：中国传统色 + 世界经典色
CLASSIC = {
    "朱红": "#FF4C00", "胭脂": "#9D2933", "黛蓝": "#426666", "竹青": "#789262",
    "藤黄": "#FFC90E", "群青": "#4C8DAE", "藕荷": "#E4C6D0", "月白": "#D6ECF0",
    "玄青": "#3D3B4F", "檀木": "#B36D61", "克莱因蓝": "#002FA7",
    "蒂芙尼蓝": "#0ABAB5", "爱马仕橙": "#F37021", "英伦赛车绿": "#004225",
    "勃艮第红": "#800020", "普鲁士蓝": "#003153", "威尼斯红": "#C80815",
    "那不勒斯黄": "#FADA5E", "凡戴克棕": "#664228", "孔雀蓝": "#005F6B",
}
PALETTES = {"neon": None, "pantone": PANTONE, "classic": CLASSIC}

# 场景 -> 字体。衬线给山水/建筑/旧物（有「碑刻感」），无衬线给日常/现代/活物。
SERIF_SCENES = {"nature", "architecture", "old", "landscape", "city-old"}
SANS_SCENES = {"food", "animal", "tech", "street", "modern", "object",
               "people", "drink", "city"}

# 文字系统识别：(名称, Unicode 区间, Noto 字体后缀, 是否 RTL)
SCRIPTS = [
    ("Han", [(0x4E00, 0x9FFF), (0x3400, 0x4DBF)], "CJK", False),
    ("Hiragana", [(0x3040, 0x309F)], "CJK", False),
    ("Katakana", [(0x30A0, 0x30FF)], "CJK", False),
    ("Hangul", [(0xAC00, 0xD7AF), (0x1100, 0x11FF)], "CJK", False),
    ("Arabic", [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF)], "Arabic", True),
    ("Hebrew", [(0x0590, 0x05FF)], "Hebrew", True),
    ("Devanagari", [(0x0900, 0x097F)], "Devanagari", False),
    ("Bengali", [(0x0980, 0x09FF)], "Bengali", False),
    ("Tamil", [(0x0B80, 0x0BFF)], "Tamil", False),
    ("Telugu", [(0x0C00, 0x0C7F)], "Telugu", False),
    ("Kannada", [(0x0C80, 0x0CFF)], "Kannada", False),
    ("Malayalam", [(0x0D00, 0x0D7F)], "Malayalam", False),
    ("Gujarati", [(0x0A80, 0x0AFF)], "Gujarati", False),
    ("Gurmukhi", [(0x0A00, 0x0A7F)], "Gurmukhi", False),
    ("Thai", [(0x0E00, 0x0E7F)], "Thai", False),
    ("Lao", [(0x0E80, 0x0EFF)], "Lao", False),
    ("Khmer", [(0x1780, 0x17FF)], "Khmer", False),
    ("Myanmar", [(0x1000, 0x109F)], "Myanmar", False),
    ("Armenian", [(0x0530, 0x058F)], "Armenian", False),
    ("Georgian", [(0x10A0, 0x10FF)], "Georgian", False),
    ("Ethiopic", [(0x1200, 0x137F)], "Ethiopic", False),
    ("Mongolian", [(0x1800, 0x18AF)], "Mongolian", False),
    ("Tibetan", [(0x0F00, 0x0FFF)], "Tibetan", False),
    ("Sinhala", [(0x0D80, 0x0DFF)], "Sinhala", False),
    ("Oriya", [(0x0B00, 0x0B7F)], "Oriya", False),          # 奥里亚语（印度）
    ("Thaana", [(0x0780, 0x07BF)], "Thaana", True),         # 迪维希语（马尔代夫）
    ("Syriac", [(0x0700, 0x074F)], "Syriac", True),
    ("NKo", [(0x07C0, 0x07FF)], "NKo", True),               # 西非曼丁语
    ("Tifinagh", [(0x2D30, 0x2D7F)], "Tifinagh", False),    # 柏柏尔语
    ("Cherokee", [(0x13A0, 0x13FF)], "Cherokee", False),
    ("CanadianAboriginal", [(0x1400, 0x167F)], "CanadianAboriginal", False),
    ("Yi", [(0xA000, 0xA48F)], "Yi", False),                # 彝语
    ("Lisu", [(0xA4D0, 0xA4FF)], "Lisu", False),            # 傈僳语
    ("Greek", [(0x0370, 0x03FF)], "", False),
    ("Cyrillic", [(0x0400, 0x04FF)], "", False),
    ("Latin", [(0x0041, 0x024F), (0x1E00, 0x1EFF)], "", False),
]


def detect_script(word):
    for ch in word:
        cp = ord(ch)
        for name, ranges, suffix, rtl in SCRIPTS:
            if any(lo <= cp <= hi for lo, hi in ranges):
                return name, suffix, rtl
    return "Latin", "", False


FONT_STYLES = ["sans", "serif", "kai", "rounded", "mono"]
FONT_WEIGHTS = {"light": "Light", "regular": "Regular", "medium": "Medium",
                "semibold": "SemiBold", "bold": "Bold", "black": "Black"}


def font_candidates(kind, suffix, weight="bold"):
    """按风格×文字系统×字重生成字体候选：Linux Noto 优先，macOS/Windows 兜底。

    风格：sans 黑体 / serif 宋体 / kai 楷体（CJK）/ rounded 圆体 / mono 等宽。
    字重：light/regular/medium/semibold/bold/black，缺档时自动回退 bold→regular。
    """
    w = FONT_WEIGHTS.get(weight, "Bold")
    weights = [w] + [x for x in ("Bold", "Regular") if x != w]
    home = os.path.expanduser("~")
    paths = []
    if kind == "kai":
        paths += [f"{home}/.fonts/LXGWWenKai-Medium.ttf",
                  f"{home}/.fonts/LXGWWenKai-Regular.ttf",
                  "/System/Library/Fonts/Supplemental/STKaiti.ttf",
                  "/System/Library/Fonts/STKaiti.ttf",
                  "C:/Windows/Fonts/simkai.ttf"]
        return paths
    if kind == "rounded":
        paths += ["/System/Library/Fonts/Supplemental/Arial Rounded MT Bold.ttf",
                  "/System/Library/Fonts/Hiragino Maru Gothic ProN.ttc",
                  "C:/Windows/Fonts/arialrounded.ttf"]
        # Linux 上找名字带 Rounded 的字体
        for d in ("/usr/share/fonts", f"{home}/.fonts"):
            for root, _dirs, files in os.walk(d):
                for fn in files:
                    if "Rounded" in fn and fn.lower().endswith((".ttf", ".otf", ".ttc")):
                        paths.append(os.path.join(root, fn))
        return paths
    if kind == "mono":
        for ww in weights:
            paths += [f"/usr/share/fonts/truetype/noto/NotoSansMono-{ww}.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
                      "/System/Library/Fonts/Menlo.ttc",
                      "C:/Windows/Fonts/consolab.ttf"]
        return paths
    family = "NotoSans" if kind == "sans" else "NotoSerif"
    for ww in weights:
        if suffix == "CJK":
            paths += [f"/usr/share/fonts/opentype/noto/{family}CJK-{ww}.ttc",
                      f"/usr/share/fonts/truetype/noto/{family}CJK-{ww}.ttc"]
        elif suffix:
            paths += [f"/usr/share/fonts/truetype/noto/{family}{suffix}-{ww}.ttf",
                      f"/usr/share/fonts/opentype/noto/{family}{suffix}-{ww}.ttf"]
            if suffix == "Arabic" and kind == "serif":
                # 阿拉伯语的「衬线位」是 Naskh 体（碑刻感），Kufi 是几何无衬线位
                paths.insert(0, f"/usr/share/fonts/truetype/noto/NotoNaskhArabic-{ww}.ttf")
            if suffix == "Arabic" and kind == "sans":
                paths.insert(0, f"/usr/share/fonts/truetype/noto/NotoKufiArabic-{ww}.ttf")
        else:  # 拉丁/西里尔/希腊：Noto Sans/Serif 本体即覆盖
            paths += [f"/usr/share/fonts/truetype/noto/{family}-{ww}.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    # macOS / Windows 兜底（多文字覆盖的系统字体）
    if kind == "sans":
        paths += ["/System/Library/Fonts/PingFang.ttc",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/arialbd.ttf"]
    else:
        paths += ["/System/Library/Fonts/Supplemental/Songti.ttc",
                  "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
                  "C:/Windows/Fonts/simsun.ttc", "C:/Windows/Fonts/georgiab.ttf"]
    return paths


def find_font(kind, suffix, size, weight="bold"):
    for path in font_candidates(kind, suffix, weight):
        if os.path.exists(path):
            # Noto CJK TTC 内顺序 JP, KR, SC, TC, HK，取 SC 字形
            index = 2 if "CJK" in path and path.endswith(".ttc") else 0
            try:
                return ImageFont.truetype(path, size, index=index), path
            except Exception:
                continue
    return None, None


def resolve_family(family, weight="bold"):
    """按字体名找文件：先 fc-match（Linux），再扫字体目录文件名。"""
    import subprocess
    wnum = {"light": 300, "regular": 400, "medium": 500,
            "semibold": 600, "bold": 700, "black": 900}[weight]
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}\t%{family}", f"{family}:weight={wnum}"],
            capture_output=True, text=True, timeout=10)
        path, fam = out.stdout.split("\t", 1)
        if os.path.exists(path) and family.split()[0].lower() in fam.lower():
            return path
    except Exception:
        pass
    needle = family.replace(" ", "").lower()
    home = os.path.expanduser("~")
    for d in (f"{home}/.fonts", "/usr/share/fonts",
              "/System/Library/Fonts", "C:/Windows/Fonts"):
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if needle in fn.replace(" ", "").replace("-", "").lower() \
                        and fn.lower().endswith((".ttf", ".otf", ".ttc")):
                    return os.path.join(root, fn)
    return None


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def luminance(rgb):
    r, g, b = (c / 255 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def auto_color(im, cx, cy, avoid=(), explain=False, palette="neon"):
    """按「对撞」打分选霓虹色。

    三个信号：
    1. 与字落点区域（画面中部）的主色色相距离——字压在哪，就和哪打架；
    2. 与全图饱和像素主色调的色相距离——和整张照片的氛围打架；
    3. 与落点区域的明度差——保证一眼可读（不靠描边救场）。
    惩罚项：该色相在画面里占比已经很高时扣分（颜色已在场，再压同色不算冲突）。
    """
    small = im.resize((120, 120))
    px = list(small.getdata())

    # 落点区域：字中心 ±14% 的方框
    box = im.crop((int(im.width * (cx - 0.14)), int(im.height * (cy - 0.14)),
                   int(im.width * (cx + 0.14)), int(im.height * (cy + 0.14))))
    box_px = list(box.resize((40, 40)).getdata())
    center_rgb = tuple(sum(c[i] for c in box_px) // len(box_px) for i in range(3))
    ch, cs, _ = colorsys.rgb_to_hsv(*(c / 255 for c in center_rgb))
    center_hue, center_sat = ch * 360, cs
    center_lum = luminance(center_rgb)

    # 全图饱和像素的色相分布（12 桶）
    buckets = [0] * 12
    sat_total = 0
    for r, g, b in px:
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > 0.35 and v > 0.15:
            buckets[int(h * 360 // 30) % 12] += 1
            sat_total += 1
    if sat_total:
        dom_bucket = max(range(12), key=lambda i: buckets[i])
        dom_hue = dom_bucket * 30 + 15
    else:
        dom_hue = center_hue

    if palette == "neon":
        entries = {n: v for n, v in PALETTE.items()}
    else:
        entries = {}
        for n, hexval in PALETTES[palette].items():
            h, _s, _v = colorsys.rgb_to_hsv(
                *(c / 255 for c in hex_to_rgb(hexval)))
            entries[n] = (hexval, h * 360)
    scores = {}
    for name, (hexval, hue) in entries.items():
        if name in avoid:
            continue
        # 落点饱和度低（灰/白/黑底）时色相对撞无意义，权重转给明度差。
        # 色相距离封顶 130°：超过即算「足够对撞」，不再奖励严格互补色——
        # 否则暖调照片永远选出蓝/青，成组单调；封顶后由明度差和跳脱度决胜。
        clash_center = min(hue_dist(hue, center_hue), 130) / 130 \
            * (0.25 + 0.75 * center_sat)
        clash_dom = min(hue_dist(hue, dom_hue), 130) / 130
        lum_diff = abs(luminance(hex_to_rgb(hexval)) - center_lum)
        share = 0
        if sat_total:
            near = sum(buckets[i] for i in range(12)
                       if hue_dist(i * 30 + 15, hue) <= 30)
            share = near / sat_total
        if palette == "neon":
            pop = {"黄": 0.04, "品红": 0.04, "绿": 0.03, "青": 0.03,
                   "红": 0.01, "蓝": 0.0}[name]  # 霓虹跳脱度
            score = 0.36 * clash_center + 0.24 * clash_dom + 0.40 * lum_diff \
                + pop - 0.35 * max(0.0, share - 0.18)
        else:
            # 潘通/经典色走「有品味的呼应」：色相距离在 90-150° 最佳
            # （既不撞色打架、也不同色糊掉），明度差保可读，饱和度适中加分。
            dist = hue_dist(hue, center_hue)
            harmony = max(0.0, 1 - abs(dist - 120) / 120) * (0.3 + 0.7 * center_sat)
            _h, sat, _v = colorsys.rgb_to_hsv(
                *(c / 255 for c in hex_to_rgb(hexval)))
            sat_bonus = 0.08 * (1 - abs(sat - 0.55))
            score = 0.42 * harmony + 0.46 * lum_diff + sat_bonus \
                - 0.25 * max(0.0, share - 0.25)
        scores[name] = score

    best = max(scores, key=scores.get)
    if explain:
        print(f"落点底色 RGB{center_rgb} 色相{center_hue:.0f}° 全图主色调{dom_hue:.0f}°",
              file=sys.stderr)
        for name, s in sorted(scores.items(), key=lambda kv: -kv[1]):
            print(f"  {name}: {s:.3f}", file=sys.stderr)
    return best, entries[best][0]

def warp_layer(layer, mode, strength=1.0):
    """字层扭曲：wave 波浪 / bulge 膨胀 / pinch 收缩 / twist 旋扭。"""
    import numpy as np
    arr = np.asarray(layer).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy) / max(cx, cy)
    if mode == "wave":
        sx = xx + np.sin(yy / h * 6.28 * 2) * w * 0.04 * strength
        sy = yy + np.cos(xx / w * 6.28 * 2) * h * 0.02 * strength
    elif mode in ("bulge", "pinch"):
        k = (0.45 if mode == "bulge" else -0.45) * strength
        scale = 1 + k * np.exp(-r * r * 2.2)
        sx, sy = cx + dx / scale, cy + dy / scale
    elif mode == "twist":
        ang = (0.55 * strength) * np.exp(-r * r * 1.6)
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        sx = cx + dx * cos_a - dy * sin_a
        sy = cy + dx * sin_a + dy * cos_a
    else:
        raise ValueError(f"未知扭曲 {mode}，可用 wave/bulge/pinch/twist")
    # 双线性采样
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 1)
    y0 = np.clip(np.floor(sy).astype(int), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    fx = np.clip(sx - x0, 0, 1)[..., None]
    fy = np.clip(sy - y0, 0, 1)[..., None]
    out = (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x1] * fx * (1 - fy)
           + arr[y1, x0] * (1 - fx) * fy + arr[y1, x1] * fx * fy)
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGBA")


def _apple_makernote(uuid_str):
    """Apple MakerNote（与真机结构一致）：'Apple iOS\\0'+0x0001+'MM'+IFD+UUID，
    tag 0x0011 = ContentIdentifier，值偏移相对 MakerNote 起点（0x20）。"""
    import struct
    uid = uuid_str.encode() + b"\x00"
    header = b"Apple iOS\x00" + struct.pack(">H", 1) + b"MM"
    ifd = struct.pack(">H", 1)
    ifd += struct.pack(">HHI", 0x0011, 2, len(uid))
    ifd += struct.pack(">I", 0x20)
    ifd += struct.pack(">I", 0)
    return header + ifd + uid


def _box(box_type, payload):
    import struct
    return struct.pack(">I", len(payload) + 8) + box_type + payload


def patch_mov_meta(path, uid):
    """把 Live Photo 元数据写进 moov/meta（mdta），不是 ffmpeg 的 moov/udta/meta
    ——后者 AVFoundation 不读、配对会静默失败（已实证的坑）。"""
    import struct
    data = open(path, "rb").read()

    def boxes(buf, start, end):
        pos = start
        while pos + 8 <= end:
            size = struct.unpack(">I", buf[pos:pos + 4])[0]
            btype = buf[pos + 4:pos + 8]
            if size == 1:
                size = struct.unpack(">Q", buf[pos + 8:pos + 16])[0]
            elif size == 0:
                size = end - pos
            yield pos, size, btype
            pos += size

    moov = next((p, sz) for p, sz, t in boxes(data, 0, len(data)) if t == b"moov")
    moov_pos, moov_size = moov
    # 构造 meta 盒
    hdlr = _box(b"hdlr", struct.pack(">I", 0) + struct.pack(">I", 0)
                + b"mdta" + b"\x00" * 12 + b"\x00")
    key_names = [b"com.android.version",
                 b"com.apple.quicktime.content.identifier",
                 b"com.apple.quicktime.live-photo.auto",
                 b"com.apple.quicktime.full-frame-rate-playback-intent"]
    keys_payload = struct.pack(">II", 0, len(key_names))
    for name in key_names:
        keys_payload += _box(b"mdta", name)
    keys = _box(b"keys", keys_payload)

    def data_box(type_id, value):
        return _box(b"data", struct.pack(">II", type_id, 0) + value)

    values = [data_box(1, b"16"), data_box(1, uid.encode()),
              data_box(21, b"\x01"), data_box(21, struct.pack(">q", 1))]
    ilst_payload = b""
    for i, val in enumerate(values, 1):
        ilst_payload += _box(struct.pack(">I", i), val)
    meta = _box(b"meta", hdlr + keys + _box(b"ilst", ilst_payload))

    # 替换 moov 内已有 meta，或追加到 moov 末尾
    children = list(boxes(data, moov_pos + 8, moov_pos + moov_size))
    existing = [c for c in children if c[2] == b"meta"]
    if existing:
        p, sz, _ = existing[0]
        new_data = data[:p] + meta + data[p + sz:]
        delta = len(meta) - sz
    else:
        insert_at = moov_pos + moov_size
        new_data = data[:insert_at] + meta + data[insert_at:]
        delta = len(meta)
    # 更新 moov 大小
    new_data = (new_data[:moov_pos]
                + struct.pack(">I", moov_size + delta)
                + new_data[moov_pos + 4:])
    # moov 在 mdat 之前时，chunk 偏移需平移
    mdat = next((p for p, sz, t in boxes(data, 0, len(data)) if t == b"mdat"), None)
    if mdat is not None and moov_pos < mdat and delta:
        buf = bytearray(new_data)
        for p, sz, t in boxes(bytes(buf), moov_pos + 8, moov_pos + moov_size + delta):
            pass
        # 递归找 stco/co64 并平移
        def walk(start, end):
            for p, sz, t in boxes(bytes(buf), start, end):
                if t in (b"stco", b"co64"):
                    count = struct.unpack(">I", buf[p + 12:p + 16])[0]
                    fmt, step = (">I", 4) if t == b"stco" else (">Q", 8)
                    for i in range(count):
                        off_pos = p + 16 + i * step
                        val = struct.unpack(fmt, buf[off_pos:off_pos + step])[0]
                        struct.pack_into(fmt, buf, off_pos, val + delta)
                elif t in (b"trak", b"mdia", b"minf", b"stbl", b"edts", b"dinf"):
                    walk(p + 8, p + sz)
        walk(moov_pos + 8, moov_pos + moov_size + delta)
        new_data = bytes(buf)
    with open(path, "wb") as f:
        f.write(new_data)


def _jpeg_with_content_id(jpeg_bytes, uuid_str):
    """给 JPEG 注入 EXIF MakerNote（ContentIdentifier），Live Photo 配对用。"""
    import struct
    note = _apple_makernote(uuid_str)
    # EXIF TIFF（小端）：IFD0 只放 MakerNote(0x927C, UNDEFINED)
    tiff = b"II*\x00\x08\x00\x00\x00"
    ifd = struct.pack("<H", 1)
    ifd += struct.pack("<HHI", 0x927C, 7, len(note))
    ifd += struct.pack("<I", 8 + 2 + 12 + 4)
    ifd += struct.pack("<I", 0)
    app1 = b"Exif\x00\x00" + tiff + ifd + note
    segment = b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1
    assert jpeg_bytes[:2] == b"\xff\xd8"
    return jpeg_bytes[:2] + segment + jpeg_bytes[2:]


def render_live(photo, word, out_base, anim="live", duration=2.4, fps=60,
                **opts):
    """输出实况/动画：live=JPG+MOV 配对（同 ContentIdentifier），
    gif/mp4/webp=单文件动画。字以 bouncy 弹簧弹入、圆环随字落定。"""
    import io
    import math
    import subprocess
    import uuid as uuid_mod
    result = render_one(photo, word, out=out_base + ".jpg", _parts=True, **opts)
    base, layer, cx, cy = result.pop("_parts")
    side = base.size[0]
    if side > 1080:
        base = base.resize((1080, 1080), Image.LANCZOS)
        layer = layer.resize((int(layer.size[0] * 1080 / side),
                              int(layer.size[1] * 1080 / side)), Image.LANCZOS)
        cx, cy, side = cx * 1080 / side, cy * 1080 / side, 1080

    # 苹果式弹簧（apple-motion 三弹簧，mass=1）：真实物理积分，不是缓动曲线。
    # 字缩放/位移走 snappy（ζ0.85，微过冲），透明度走 smooth（ζ1.0，无过冲）。
    def spring_series(k, c, x0, target, times):
        x, v, out, prev = x0, 0.0, [], 0.0
        for t in times:
            steps = max(1, int((t - prev) * 480))
            dt = (t - prev) / steps if t > prev else 0
            for _ in range(steps):
                v += (-k * (x - target) - c * v) * dt
                x += v * dt
            out.append(x)
            prev = t
        return out

    n = int(duration * fps)
    times = [i / fps for i in range(n)]
    scales = spring_series(157.91, 21.36, 0.86, 1.0, times)   # snappy
    alphas = spring_series(157.9, 25.13, 0.0, 1.0, times)     # smooth
    yoffs = spring_series(157.91, 21.36, side * 0.018, 0.0, times)
    rots = spring_series(157.91, 21.36, -1.2, 0.0, times)

    # 字层放进整幅透明层，用仿射变换做亚像素缩放/位移/旋转，避免逐帧
    # resize + 整数粘贴的机械抖动；2x 超采样后缩小，边缘平滑。
    overlay = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    overlay.paste(layer, (int(cx - layer.size[0] / 2),
                          int(cy - layer.size[1] / 2)), mask=layer.split()[-1])
    overlay2 = overlay

    def frame(i):
        s = scales[i]
        a = max(0.0, min(1.0, alphas[i]))
        # 逆映射：以 (cx,cy) 为中心缩放 s、纵移 yoffs、旋转 rots 度
        import math
        th = math.radians(rots[i])
        cos_t, sin_t = math.cos(th) / s, math.sin(th) / s
        # 输出坐标 (x,y) -> 源坐标（2x 层）：先平移回中心，再逆旋转缩放
        cx2, cy2 = cx, cy
        yo = yoffs[i]
        m = (cos_t, sin_t, cx2 - cos_t * cx2 - sin_t * (cy2 + yo),
             -sin_t, cos_t, cy2 + sin_t * cx2 - cos_t * (cy2 + yo))
        warped = overlay2.transform((side, side), Image.AFFINE, m,
                                    resample=Image.BICUBIC)
        if a < 1.0:
            alpha = warped.split()[-1].point(lambda v: int(v * a))
            warped.putalpha(alpha)
        im = base.copy()
        im.paste(warped, (0, 0), mask=warped.split()[-1])
        return im

    n = int(duration * fps)
    unique = min(n, int(1.3 * fps))  # 弹簧约 0.85s 落定，之后静帧复用
    frames = [frame(i) for i in range(unique)]
    frames += [frames[-1]] * (n - unique)
    outputs = {}
    if anim == "gif":
        path = out_base + ".gif"
        frames[0].save(path, save_all=True, append_images=frames[1:],
                       duration=int(1000 / fps), loop=0)
        outputs["gif"] = path
        return {**result, **outputs}
    ext = "mov" if anim == "live" else anim
    path = f"{out_base}.{ext}"
    uid = str(uuid_mod.uuid4()).upper()
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{side}x{side}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18"]
    if anim == "live":
        pass  # meta 盒在编码后由 patch_mov_meta 写入 moov/meta
    cmd.append(path)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for fr in frames:
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg 编码失败")
    if anim == "live":
        patch_mov_meta(path, uid)
    outputs[ext] = path
    if anim == "live":
        # 静帧 JPG 注入同一 ContentIdentifier，与 MOV 配对
        buf = io.BytesIO()
        frames[-1].save(buf, "JPEG", quality=92)
        with open(out_base + ".jpg", "wb") as f:
            f.write(_jpeg_with_content_id(buf.getvalue(), uid))
        outputs["jpg"] = out_base + ".jpg"
        outputs["content_id"] = uid
    return {**result, **outputs}



def overlay_live(mov_in, word, out_base, to_video=False, **opts):
    """实况照片输入：字静止锚定、照片本身在动（案例效果）。
    输出实况配对（JPG+MOV）或转成视频（MP4）。保留原视频运动与声音。"""
    import io
    import json as _json
    import subprocess
    import tempfile
    import uuid as uuid_mod
    probe = subprocess.run(
        ["ffprobe", "-v", "quiet", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate,duration",
         "-show_entries", "format_tags=com.apple.quicktime.content.identifier",
         "-of", "json", mov_in], capture_output=True, text=True)
    info = _json.loads(probe.stdout)
    stream = info["streams"][0]
    vw, vh = stream["width"], stream["height"]
    uid = (info.get("format", {}).get("tags", {})
           .get("com.apple.quicktime.content.identifier")
           or str(uuid_mod.uuid4()).upper())
    with tempfile.TemporaryDirectory() as tmp:
        key = f"{tmp}/key.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mov_in,
                        "-vf", "thumbnail", "-frames:v", "1", key], check=True)
        result = render_one(key, word, out=f"{tmp}/still.jpg",
                            _parts=True, **opts)
        _base, layer, cx, cy = result.pop("_parts")
        # 字层按短边缩放，锚定到原画幅的相对位置
        side = min(vw, vh)
        scale = side / _base.size[0]
        layer = layer.resize((int(layer.size[0] * scale),
                              int(layer.size[1] * scale)), Image.LANCZOS)
        overlay = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
        overlay.paste(layer, (int(opts.get("x", 0.5) * vw - layer.size[0] / 2),
                              int(opts.get("y", 0.52) * vh - layer.size[1] / 2)),
                      mask=layer.split()[-1])
        overlay_path = f"{tmp}/overlay.png"
        overlay.save(overlay_path)
        ext = "mp4" if to_video else "mov"
        out_video = f"{out_base}.{ext}"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", mov_in, "-i", overlay_path,
               "-filter_complex", "[0:v][1:v]overlay=0:0",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
               "-c:a", "copy"]
        if not to_video:
            pass
        cmd.append(out_video)
        subprocess.run(cmd, check=True)
        if not to_video:
            patch_mov_meta(out_video, uid)
        outputs = {ext: out_video, "content_id": uid}
        if not to_video:
            still = Image.open(key).convert("RGB")
            still.paste(overlay, (0, 0), mask=overlay.split()[-1])
            buf = io.BytesIO()
            still.save(buf, "JPEG", quality=92)
            with open(out_base + ".jpg", "wb") as f:
                f.write(_jpeg_with_content_id(buf.getvalue(), uid))
            outputs["jpg"] = out_base + ".jpg"
        return {**result, **outputs}



def render_one(photo, word, out=None, scene="", lang="", color="auto",
               avoid=(), font="auto", weight="bold", font_file=None,
               font_family=None, x=0.5, y=0.52, size=0.16,
               crop_x=0.5, crop_y=0.5, explain=False, max_size=2048,
               stretch_x=1.0, stretch_y=1.0, outline=False, rotate=0.0,
               warp="none", warp_strength=1.0, palette="neon", _parts=False):
    """渲染一张，返回结果 dict（供 CLI / --json / --batch 共用）。"""
    word = word.strip().rstrip("。．.!！?？…")
    if not word or " " in word or len(word) > 14:
        raise ValueError("只许一个词。中文一个字，其他语言一个名词；带空格或太长就变标题了。")
    script, suffix, rtl = detect_script(word)

    # 手机照片带 EXIF 方向标记，不转正会横躺；透明图垫白底；超大图限边长
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(photo))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if max(im.size) > max_size:
        im.thumbnail((max_size, max_size), Image.LANCZOS)
    w, h = im.size
    side = min(w, h)
    left = int((w - side) * crop_x)
    top = int((h - side) * crop_y)
    im = im.crop((left, top, left + side, top + side))

    # 颜色
    if color == "auto":
        avoid_names = [ALIASES.get(a.strip(), a.strip()) for a in avoid if a.strip()]
        color_name, hexval = auto_color(im, x, y, avoid_names, explain, palette)
    elif color.startswith("#"):
        color_name, hexval = color, color
    else:
        color_name = ALIASES.get(color, color)
        if color_name in PALETTE:
            hexval = PALETTE[color_name][0]
        elif color_name in PANTONE:
            hexval = PANTONE[color_name]
        elif color_name in CLASSIC:
            hexval = CLASSIC[color_name]
        else:
            raise ValueError(f"未知颜色 {color}，可用：auto/霓虹六色/潘通年度色名/经典色名/#RRGGBB")
    rgb = hex_to_rgb(hexval)

    # 字体风格：auto 按场景定衬线/无衬线；kai/rounded/mono 为可选风格档
    kind = font
    if kind == "auto":
        kind = "serif" if scene in SERIF_SCENES else "sans"

    def load_font(font_size):
        if font_file:
            return ImageFont.truetype(font_file, font_size), f"file:{font_file}"
        if font_family:
            path = resolve_family(font_family, weight)
            if path:
                return ImageFont.truetype(path, font_size), f"family:{font_family}"
            raise ValueError(f"找不到字体 {font_family}，可用 --list-fonts 查看本机可用风格。")
        fnt, _ = find_font(kind, suffix, font_size, weight)
        if fnt is not None:
            return fnt, kind
        # 该风格/文字系统无此档（如藏文无无衬线、非 CJK 无楷体），回退顺序：
        for fallback in ("serif", "sans"):
            if fallback == kind:
                continue
            fnt, _ = find_font(fallback, suffix, font_size, weight)
            if fnt is not None:
                return fnt, f"{fallback}(fallback from {kind})"
        raise ValueError(f"找不到 {script} 文字系统的字体，请用 --font-file 指定。")

    draw = ImageDraw.Draw(im)
    text_kw = {"direction": "rtl" if rtl else "ltr"}
    if lang:
        text_kw["language"] = lang

    # 词长自适应：单字（汉字/假名/谚文）按 size 占宽；多字母词缩放进版心
    # （词宽上限 46% 画面、字号上限 20%），短词放大、长词缩小，视觉重量恒定。
    font_size = int(side * size)
    for _ in range(3):
        fnt, kind_used = load_font(font_size)
        bbox = draw.textbbox((0, 0), word, font=fnt, **text_kw)
        tw = bbox[2] - bbox[0]
        if len(word) == 1 and script in ("Han", "Hiragana", "Katakana", "Hangul"):
            break
        target_w = side * 0.46
        if tw <= target_w and font_size >= side * 0.20:
            break
        new_size = int(font_size * target_w / max(tw, 1))
        new_size = max(int(side * 0.07), min(new_size, int(side * 0.20)))
        if new_size == font_size:
            break
        font_size = new_size
    fnt, kind_used = load_font(font_size)
    bbox = draw.textbbox((0, 0), word, font=fnt, **text_kw)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    # 字与圆环先画在透明层上，再整体拉伸/旋转/定位——原创作者的玩法：
    # 字可以纵向拉长、横向压扁、空心描边、自由挪位置，不必永远正中实心。
    d = side * size * 0.27
    ring_w = max(2, int(d * 0.22))
    pad = int(d * 1.5) + 4
    layer = Image.new("RGBA", (int(tw + pad * 2 + d), int(th + pad * 2)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    if outline:
        # 空心描边字：只留轮廓，照片从字里透出来
        ld.text((pad - bbox[0], pad - bbox[1]), word, font=fnt,
                fill=(0, 0, 0, 0), stroke_width=max(2, int(font_size * 0.04)),
                stroke_fill=rgb + (255,), **text_kw)
    else:
        ld.text((pad - bbox[0], pad - bbox[1]), word, font=fnt,
                fill=rgb + (255,), **text_kw)
    # 空心圆环句号：所有语言统一用圆环（品牌记号），贴词的句尾侧下角，
    # LTR 在右、RTL 在左；直径与单字版一致，不随词长变。
    rx = pad - d * 1.18 if rtl else pad + tw + d * 0.18
    ry = pad + th - d
    ld.ellipse([rx, ry, rx + d, ry + d], outline=rgb + (255,), width=ring_w)
    if stretch_x != 1.0 or stretch_y != 1.0:
        layer = layer.resize(
            (max(1, int(layer.size[0] * stretch_x)),
             max(1, int(layer.size[1] * stretch_y))), Image.LANCZOS)
    if warp != "none":
        layer = warp_layer(layer, warp, warp_strength)
    if rotate:
        layer = layer.rotate(rotate, expand=True, resample=Image.BICUBIC)
    cx, cy = side * x, side * y
    base = im.copy()
    im.paste(layer, (int(cx - layer.size[0] / 2), int(cy - layer.size[1] / 2)),
             mask=layer.split()[-1])

    out = out or f"{word}.jpg"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    im.save(out, quality=92)
    result = {"out": out, "word": word, "script": script, "font": kind_used,
              "weight": weight, "color": color_name, "hex": hexval}
    if _parts:
        result["_parts"] = (base, layer, cx, cy)
    return result


def main():
    ap = argparse.ArgumentParser(description="一字。照片体（多语言·多字体）")
    ap.add_argument("photo", nargs="?", help="照片路径（--batch/--list-fonts 时可省）")
    ap.add_argument("word", nargs="?",
                    help="一个词：中文单字，或任何语言的一个名词（选词规则见 SKILL.md）")
    ap.add_argument("--lang", default="", help="语言代码提示（如 ar/hi/th），默认按文字系统自动识别")
    ap.add_argument("--out", help="输出路径，默认 <词>.jpg")
    ap.add_argument("--color", default="auto",
                    help="auto（默认，自适应对撞）/ 品红/红/黄/绿/青/蓝 / #RRGGBB")
    ap.add_argument("--avoid", default="", help="auto 时避开的颜色，逗号分隔（批量轮换用）")
    ap.add_argument("--font", choices=["auto"] + FONT_STYLES, default="auto",
                    help="auto 按 --scene 选衬线/无衬线；sans 黑体 / serif 宋体 / "
                         "kai 楷体 / rounded 圆体 / mono 等宽")
    ap.add_argument("--weight", choices=list(FONT_WEIGHTS), default="bold",
                    help="字重 light/regular/medium/semibold/bold/black，默认 bold")
    ap.add_argument("--font-family", help="按字体名指定（如 'LXGW WenKai'、'Georgia'）")
    ap.add_argument("--font-file", help="指定字体文件，覆盖 --font/--font-family")
    ap.add_argument("--scene", default="",
                    help="场景标签，--font auto 时用：nature/architecture/old 走衬线，"
                         "food/animal/tech/street/modern/object/people/drink 走无衬线")
    ap.add_argument("--x", type=float, default=0.5, help="字中心横位置 0-1")
    ap.add_argument("--y", type=float, default=0.52, help="字中心纵位置 0-1")
    ap.add_argument("--size", type=float, default=0.16,
                    help="单字字宽占画面比例（甜区 0.13-0.18）；多字母词按此字号起步自适应缩放")
    ap.add_argument("--crop-x", type=float, default=0.5, help="裁方横位置 0-1")
    ap.add_argument("--crop-y", type=float, default=0.5, help="裁方纵位置 0-1")
    ap.add_argument("--stretch-x", type=float, default=1.0,
                    help="字横向拉伸倍数（<1 压扁，>1 拉宽）")
    ap.add_argument("--stretch-y", type=float, default=1.0,
                    help="字纵向拉伸倍数（原创玩法：1.3-1.8 拉成长字）")
    ap.add_argument("--outline", action="store_true",
                    help="空心描边字，照片从字里透出来")
    ap.add_argument("--rotate", type=float, default=0.0, help="字旋转角度（度）")
    ap.add_argument("--palette", choices=["neon","pantone","classic"],
                    default="neon",
                    help="配色体系：neon 霓虹对撞（默认）/ pantone 潘通历年年度色 / classic 历史经典色")
    ap.add_argument("--warp", choices=["none","wave","bulge","pinch","twist"],
                    default="none", help="扭曲：wave 波浪/bulge 膨胀/pinch 收缩/twist 旋扭")
    ap.add_argument("--warp-strength", type=float, default=1.0, help="扭曲强度")
    ap.add_argument("--to-video", action="store_true",
                    help="实况照片转视频（输入为 MOV 时，输出带字的 MP4）")
    ap.add_argument("--live", action="store_true",
                    help="输出 Live Photo 配对（JPG+MOV，字弹簧弹入）")
    ap.add_argument("--anim", choices=["gif","mp4","webp"],
                    help="输出动画文件（字弹簧弹入）")
    ap.add_argument("--max-size", type=int, default=2048,
                    help="输出最长边上限（默认 2048，0=不限）")
    ap.add_argument("--explain", action="store_true", help="打印自适应选色打分")
    ap.add_argument("--json", action="store_true",
                    help="以 JSON 输出结果（Agent 调用时用，免解析文本）")
    ap.add_argument("--batch", metavar="MANIFEST.json",
                    help="批量：JSON 清单 [{photo,word,scene,lang,font,weight,color,out},...]，"
                         "颜色 auto 时自动避开前两张轮换")
    ap.add_argument("--out-dir", default=".", help="--batch 输出目录")
    ap.add_argument("--list-fonts", action="store_true",
                    help="列出本机对该词文字系统可用的字体风格×字重（word 可省，默认汉字）")
    args = ap.parse_args()

    if args.list_fonts:
        script, suffix, _rtl = detect_script(args.word or args.photo or "犬")
        print(f"文字系统: {script}（✓=本机有该档，△=回退相邻字重/风格可用，✗=无）")
        for style in FONT_STYLES:
            row = []
            for weight, wname in FONT_WEIGHTS.items():
                exact = any(os.path.exists(p) and wname in os.path.basename(p)
                            for p in font_candidates(style, suffix, weight))
                fnt, _ = find_font(style, suffix, 40, weight)
                row.append(f"{weight}={'✓' if exact else ('△' if fnt else '✗')}")
            print(f"  {style:8s} " + " ".join(row))
        return

    if args.batch:
        import json
        with open(args.batch, encoding="utf-8") as f:
            items = json.load(f)
        results, recent = [], []
        for i, item in enumerate(items, 1):
            opts = {k: item[k] for k in
                    ("scene", "lang", "color", "font", "weight", "font_file",
                     "font_family", "x", "y", "size", "crop_x", "crop_y", "max_size",
                     "stretch_x", "stretch_y", "outline", "rotate", "palette", "warp", "warp_strength")
                    if k in item}
            if opts.get("color", "auto") == "auto" and recent:
                opts["avoid"] = recent[-2:]
            out = item.get("out") or os.path.join(
                args.out_dir, f"{i:02d}-{item['word']}.jpg")
            try:
                result = render_one(item["photo"], item["word"], out=out, **opts)
            except Exception as e:
                result = {"out": out, "word": item.get("word"), "error": str(e)}
                results.append(result)
                if not args.json:
                    print(f"✗ {out}  {e}")
                continue
            results.append(result)
            recent.append(result["color"])
            if not args.json:
                print(f"{result['out']}  词={result['word']}。 文字={result['script']} "
                      f"字体={result['font']}/{result['weight']} "
                      f"颜色={result['color']} {result['hex']}")
        if args.json:
            import json as _json
            print(_json.dumps(results, ensure_ascii=False, indent=1))
        return

    if not args.photo or not args.word:
        ap.error("需要 photo 和 word，或用 --batch / --list-fonts")
    if args.photo and args.photo.lower().endswith((".mov", ".mp4")):
        out_base = (args.out or args.word).rsplit(".", 1)[0]
        result = overlay_live(
            args.photo, args.word, out_base, to_video=args.to_video,
            scene=args.scene, lang=args.lang, color=args.color,
            font=args.font, weight=args.weight, font_file=args.font_file,
            font_family=args.font_family, x=args.x, y=args.y, size=args.size,
            crop_x=args.crop_x, crop_y=args.crop_y,
            stretch_x=args.stretch_x, stretch_y=args.stretch_y,
            outline=args.outline, rotate=args.rotate,
            warp=args.warp, warp_strength=args.warp_strength,
            palette=args.palette)
        print(result)
        return
    if args.live or args.anim:
        out_base = (args.out or args.word).rsplit(".", 1)[0]
        result = render_live(
            args.photo, args.word, out_base,
            anim="live" if args.live else args.anim,
            fps=30 if args.live else 60,
            scene=args.scene, lang=args.lang, color=args.color,
            font=args.font, weight=args.weight, font_file=args.font_file,
            font_family=args.font_family, x=args.x, y=args.y, size=args.size,
            crop_x=args.crop_x, crop_y=args.crop_y,
            stretch_x=args.stretch_x, stretch_y=args.stretch_y,
            outline=args.outline, rotate=args.rotate,
            warp=args.warp, warp_strength=args.warp_strength,
            palette=args.palette)
        print(result)
        return
    try:
        result = render_one(
            args.photo, args.word, out=args.out, scene=args.scene,
            lang=args.lang, color=args.color,
            avoid=[a for a in args.avoid.split(",") if a.strip()],
            font=args.font, weight=args.weight, font_file=args.font_file,
            font_family=args.font_family, x=args.x, y=args.y, size=args.size,
            crop_x=args.crop_x, crop_y=args.crop_y, explain=args.explain,
            max_size=args.max_size or 10**9, stretch_x=args.stretch_x,
            stretch_y=args.stretch_y, outline=args.outline, rotate=args.rotate,
            warp=args.warp, warp_strength=args.warp_strength,
            palette=args.palette)
    except ValueError as e:
        sys.exit(str(e))
    if args.json:
        import json
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(f"{result['out']}  词={result['word']}。 文字={result['script']} "
              f"字体={result['font']}/{result['weight']} "
              f"颜色={result['color']} {result['hex']}")


if __name__ == "__main__":
    main()
