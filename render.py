#!/usr/bin/env python3
"""one-word-photo「一字。」照片体渲染器。

一张日常照片，正中压一个霓虹单字 + 空心圆环句号，如「草。」「楼。」「犬。」。

用法:
    python3 render.py photo.jpg 犬            # 颜色自适应（默认）
    python3 render.py photo.jpg 山 --scene nature   # 字体按场景自动选
    python3 render.py photo.jpg 楼 --font serif --color 绿
    python3 render.py photo.jpg 食 --avoid 青,绿     # 批量时避开上一张的颜色

分工：选哪个字、衬线还是无衬线，是语义审美判断，由调用方（人或 Agent）
按 SKILL.md 的决策规则决定；颜色由本脚本按「与画面对撞」算法自动选，
保证可读且不与画面和谐——和谐了，这张图就死了。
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

# 场景 -> 字体。衬线给山水/建筑/旧物（有「碑刻感」），无衬线给日常/现代/活物。
SERIF_SCENES = {"nature", "architecture", "old", "landscape", "city-old"}
SANS_SCENES = {"food", "animal", "tech", "street", "modern", "object",
               "people", "drink", "city"}

FONT_CANDIDATES = {
    "sans": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",      # Linux
        "/System/Library/Fonts/PingFang.ttc",                        # macOS
        "/System/Library/Fonts/STHeiti Medium.ttc",                  # macOS
        "C:/Windows/Fonts/msyhbd.ttc",                               # Windows 微软雅黑粗
        "C:/Windows/Fonts/simhei.ttf",                               # Windows 黑体
    ],
    "serif": [
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",     # Linux
        "/System/Library/Fonts/Supplemental/Songti.ttc",             # macOS 宋体
        "/System/Library/Fonts/STSong.ttf",                          # macOS
        "C:/Windows/Fonts/simsun.ttc",                               # Windows 宋体
    ],
}


def find_font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            # Noto CJK TTC 内顺序 JP, KR, SC, TC, HK，取 SC 字形
            index = 2 if "Noto" in path and path.endswith(".ttc") else 0
            try:
                return ImageFont.truetype(path, size, index=index)
            except Exception:
                continue
    sys.exit(f"找不到{kind}中文字体，请用 --font-file 指定一个粗体中文字体文件。")


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def luminance(rgb):
    r, g, b = (c / 255 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def auto_color(im, cx, cy, avoid=(), explain=False):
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

    scores = {}
    for name, (hexval, hue) in PALETTE.items():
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
        pop = {"黄": 0.04, "品红": 0.04, "绿": 0.03, "青": 0.03,
               "红": 0.01, "蓝": 0.0}[name]  # 霓虹跳脱度：蓝最沉，只在底色亮时胜出
        score = 0.36 * clash_center + 0.24 * clash_dom + 0.40 * lum_diff \
            + pop - 0.35 * max(0.0, share - 0.18)
        scores[name] = score

    best = max(scores, key=scores.get)
    if explain:
        print(f"落点底色 RGB{center_rgb} 色相{center_hue:.0f}° 全图主色调{dom_hue:.0f}°",
              file=sys.stderr)
        for name, s in sorted(scores.items(), key=lambda kv: -kv[1]):
            print(f"  {name}: {s:.3f}", file=sys.stderr)
    return best, PALETTE[best][0]


def main():
    ap = argparse.ArgumentParser(description="一字。照片体")
    ap.add_argument("photo")
    ap.add_argument("char", help="单个汉字（选字规则见 SKILL.md）")
    ap.add_argument("--out", help="输出路径，默认 <字>.jpg")
    ap.add_argument("--color", default="auto",
                    help="auto（默认，自适应对撞）/ 品红/红/黄/绿/青/蓝 / #RRGGBB")
    ap.add_argument("--avoid", default="", help="auto 时避开的颜色，逗号分隔（批量轮换用）")
    ap.add_argument("--font", choices=["auto", "sans", "serif"], default="auto",
                    help="sans 无衬线（粗黑体）/ serif 衬线（粗宋体）/ auto 按 --scene 选")
    ap.add_argument("--scene", default="",
                    help="场景标签，--font auto 时用：nature/architecture/old 走衬线，"
                         "food/animal/tech/street/modern/object/people/drink 走无衬线")
    ap.add_argument("--font-file", help="指定字体文件，覆盖 --font")
    ap.add_argument("--x", type=float, default=0.5, help="字中心横位置 0-1")
    ap.add_argument("--y", type=float, default=0.52, help="字中心纵位置 0-1")
    ap.add_argument("--size", type=float, default=0.16, help="字宽占画面比例（甜区 0.13-0.18）")
    ap.add_argument("--crop-x", type=float, default=0.5, help="裁方横位置 0-1")
    ap.add_argument("--crop-y", type=float, default=0.5, help="裁方纵位置 0-1")
    ap.add_argument("--explain", action="store_true", help="打印自适应选色打分")
    args = ap.parse_args()

    if len(args.char) != 1:
        sys.exit("只许一个字。两个字就变标题了。")

    im = Image.open(args.photo).convert("RGB")
    w, h = im.size
    side = min(w, h)
    left = int((w - side) * args.crop_x)
    top = int((h - side) * args.crop_y)
    im = im.crop((left, top, left + side, top + side))

    # 颜色
    if args.color == "auto":
        avoid = [ALIASES.get(a.strip(), a.strip())
                 for a in args.avoid.split(",") if a.strip()]
        color_name, hexval = auto_color(im, args.x, args.y, avoid, args.explain)
    elif args.color.startswith("#"):
        color_name, hexval = args.color, args.color
    else:
        color_name = ALIASES.get(args.color, args.color)
        if color_name not in PALETTE:
            sys.exit(f"未知颜色 {args.color}，可用：auto/品红/红/黄/绿/青/蓝/#RRGGBB")
        hexval = PALETTE[color_name][0]
    color = hex_to_rgb(hexval)

    # 字体
    kind = args.font
    if kind == "auto":
        kind = "serif" if args.scene in SERIF_SCENES else "sans"
    if args.font_file:
        font = ImageFont.truetype(args.font_file, int(side * args.size))
    else:
        font = find_font(kind, int(side * args.size))

    draw = ImageDraw.Draw(im)
    cx, cy = side * args.x, side * args.y
    bbox = draw.textbbox((0, 0), args.char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]),
              args.char, font=font, fill=color)

    # 空心圆环句号：直径约字宽 1/4，贴字右下，底边与字底齐平
    d = tw * 0.27
    ring_w = max(2, int(d * 0.22))
    rx = cx + tw / 2 + d * 0.18
    ry = cy + th / 2 - d
    draw.ellipse([rx, ry, rx + d, ry + d], outline=color, width=ring_w)

    out = args.out or f"{args.char}.jpg"
    im.save(out, quality=92)
    print(f"{out}  字={args.char}。 字体={kind} 颜色={color_name} {hexval}")


if __name__ == "__main__":
    main()
