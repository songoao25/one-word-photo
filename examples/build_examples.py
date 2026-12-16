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


def main():
    recent = []
    for i, (pid, char, scene, _note) in enumerate(EXAMPLES, 1):
        src = os.path.join(SRC, f"{pid}.jpg")
        if not os.path.exists(src):
            urllib.request.urlretrieve(
                f"https://picsum.photos/id/{pid}/1000/1000", src)
        out = os.path.join(HERE, f"{i:02d}-{char}.jpg")
        cmd = [sys.executable, os.path.join(ROOT, "render.py"), src, char,
               "--scene", scene, "--out", out]
        if recent:
            cmd += ["--avoid", ",".join(recent[-2:])]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(result.stdout.strip())
        m = re.search(r"颜色=(\S+)", result.stdout)
        if m:
            recent.append(m.group(1))


if __name__ == "__main__":
    main()
