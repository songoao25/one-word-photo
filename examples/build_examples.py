#!/usr/bin/env python3
"""重建 README 示例图。

底图全部来自公开图库（Lorem Picsum / Unsplash 摄影师作品，署名见 CREDITS.md），
不含任何私人照片。每张的字与场景按 SKILL.md 决策树选定，颜色由 render.py
--color auto 自适应选出，并自动避开前两张用过的颜色以保证成组轮换。
"""
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "src")
os.makedirs(SRC, exist_ok=True)

# (picsum id, 字, scene, 说明) —— 覆盖城/机/船/果/犬/山/鸟/海/楼/饮十个类目
EXAMPLES = [
    (164, "城", "architecture", "运河古镇→城，建筑走衬线"),
    (180, "机", "tech", "笔记本电脑→机，科技走无衬线"),
    (211, "船", "old", "老帆船→船，旧物走衬线"),
    (429, "果", "food", "覆盆子→果，食物走无衬线"),
    (659, "犬", "animal", "哈士奇→犬（书面化），活物走无衬线"),
    (1016, "山", "nature", "峡谷→山，山水走衬线"),
    (1024, "鸟", "animal", "鹰→鸟（类目名而非具体名）"),
    (1050, "海", "nature", "海岸→海，山水走衬线"),
    (1067, "楼", "architecture", "城市天际线→楼，建筑走衬线"),
    (1060, "饮", "drink", "手冲咖啡→饮，饮品走无衬线"),
]


# 多语言示例：同一批公开底图，十种语言/文字系统各一张
# (picsum id, 词, scene, 语言)
MULTILINGUAL = [
    (164, "Stadt", "architecture", "德语（拉丁，名词大写）"),
    (180, "máquina", "tech", "西班牙语（拉丁带重音符）"),
    (211, "قارب", "old", "阿拉伯语（RTL，连写整形）"),
    (429, "ผลไม้", "food", "泰语（声调符号整形）"),
    (659, "개", "animal", "韩语（谚文）"),
    (1016, "पहाड़", "nature", "印地语（天城文合字）"),
    (1024, "птица", "animal", "俄语（西里尔）"),
    (1050, "mer", "nature", "法语（拉丁短词放大）"),
    (1067, "町", "architecture", "日语（汉字）"),
    (1060, "drink", "drink", "英语（拉丁）"),
]


def build(items, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    recent = []
    for i, (pid, word, scene, _note) in enumerate(items, 1):
        src = os.path.join(SRC, f"{pid}.jpg")
        if not os.path.exists(src):
            urllib.request.urlretrieve(
                f"https://picsum.photos/id/{pid}/1000/1000", src)
        out = os.path.join(out_dir, f"{i:02d}-{word}.jpg")
        cmd = [sys.executable, os.path.join(ROOT, "render.py"), src, word,
               "--scene", scene, "--out", out]
        if recent:
            cmd += ["--avoid", ",".join(recent[-2:])]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(result.stdout.strip())
        m = re.search(r"颜色=(\S+)", result.stdout)
        if m:
            recent.append(m.group(1))


def main():
    build(EXAMPLES, HERE)
    build(MULTILINGUAL, os.path.join(HERE, "multilingual"))


if __name__ == "__main__":
    main()
