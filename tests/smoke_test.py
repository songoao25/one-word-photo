"""冒烟测试：python3 tests/smoke_test.py（无网络，合成图）"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image
import render

tmp = tempfile.mkdtemp()
photo = os.path.join(tmp, "p.jpg")
Image.new("RGB", (900, 700), (90, 120, 60)).save(photo)

# 基本渲染 + 结果结构
r = render.render_one(photo, "草", out=os.path.join(tmp, "a.jpg"), scene="nature")
assert r["font"] == "serif" and r["color"] in render.PALETTE, r
assert Image.open(r["out"]).size[0] == Image.open(r["out"]).size[1]

# 多语言 + RTL + 多字体不报错（缺字体档走回退）
for word, font in [("dog", "mono"), ("قارب", "serif"), ("犬", "kai"),
                   ("개", "sans"), ("Hund", "serif")]:
    r = render.render_one(photo, word, out=os.path.join(tmp, word + ".jpg"),
                          font=font, weight="black")
    assert os.path.exists(r["out"]), r

# EXIF 方向转正、透明 PNG 垫白、尾随标点剥离
exif = Image.Exif(); exif[274] = 6
Image.new("RGB", (800, 400), (200, 100, 50)).save(
    os.path.join(tmp, "e.jpg"), exif=exif)
render.render_one(os.path.join(tmp, "e.jpg"), "山。",
                  out=os.path.join(tmp, "e-out.jpg"))
Image.new("RGBA", (600, 600), (0, 200, 0, 128)).save(os.path.join(tmp, "t.png"))
render.render_one(os.path.join(tmp, "t.png"), "草",
                  out=os.path.join(tmp, "t-out.jpg"))

# 拒绝多词
try:
    render.render_one(photo, "two words", out=os.path.join(tmp, "x.jpg"))
    raise AssertionError("should reject spaces")
except ValueError:
    pass

# 批量：颜色轮换不连撞 + 单项失败不中断
manifest = os.path.join(tmp, "m.json")
json.dump([{"photo": photo, "word": "草", "scene": "nature"},
           {"photo": photo, "word": "bad word"},
           {"photo": photo, "word": "dog", "scene": "animal"}],
          open(manifest, "w"))
out = subprocess.run([sys.executable, "render.py", "--batch", manifest,
                      "--out-dir", tmp, "--json"],
                     capture_output=True, text=True,
                     cwd=os.path.join(os.path.dirname(__file__), ".."))
results = json.loads(out.stdout)
assert len(results) == 3 and "error" in results[1], results
assert results[0]["color"] != results[2]["color"], results
print("smoke test OK")
