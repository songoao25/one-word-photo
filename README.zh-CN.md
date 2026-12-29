# one-word-photo「一字。」

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/forks)
[![Last commit](https://img.shields.io/github/last-commit/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/commits)
[![Issues](https://img.shields.io/github/issues/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/issues)
[![Bilingual](https://img.shields.io/badge/Languages-English%20%7C%20%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-blue.svg)](README.md)

[English](README.md) | **简体中文**

一张没修过的日常照片，正中央压一个巨大的霓虹色词，后面跟一个小小的「。」

草。楼。食。犬。dog。Stadt。قارب。पहाड़。——词说的是人人看得见的东西，
信息量为零，却被放大居中、用宣言的姿态说出来。内容越废，形式越认真，
落差就是风格。**支持所有语言**：一个类目名词 + 圆环句号，任何文字系统都成立。

这是一个 **Agent Skill + 渲染脚本**：Skill（`SKILL.md`）负责审美决策——
自动配什么字、衬线还是无衬线；脚本（`render.py`）负责自适应配色和落版——
颜色按「与画面对撞」算法自动选，保证打架且可读。

## 示例

底图全部来自公开图库（署名见 [examples/CREDITS.md](examples/CREDITS.md)），
字与字体按 Skill 决策树选定，颜色全部由 `--color auto` 自适应选出
（成组时自动避开前两张的颜色轮换）。

| | | | | |
|---|---|---|---|---|
| ![城](examples/01-城.jpg) | ![机](examples/02-机.jpg) | ![船](examples/03-船.jpg) | ![果](examples/04-果.jpg) | ![犬](examples/05-犬.jpg) |
| 城。衬线·蓝 | 机。无衬线·青 | 船。衬线·绿 | 果。无衬线·黄 | 犬。无衬线·青 |
| ![山](examples/06-山.jpg) | ![鸟](examples/07-鸟.jpg) | ![海](examples/08-海.jpg) | ![楼](examples/09-楼.jpg) | ![饮](examples/10-饮.jpg) |
| 山。衬线·绿 | 鸟。无衬线·蓝 | 海。衬线·黄 | 楼。衬线·青 | 饮。无衬线·品红 |

选字示例：哈士奇→**犬**（书面化，不说狗），鹰→**鸟**（类目名，不说具体名），
笔记本电脑→**机**，手冲咖啡→**饮**。字体示例：山水/建筑/旧物走衬线（粗宋体，
碑刻感），食物/活物/科技走无衬线（粗黑体，标签感），一组里衬线占 1/4–1/3。

### 多语言示例

同一批底图，十种语言/文字系统：德语、西班牙语、阿拉伯语（RTL）、泰语、
韩语、印地语（天城文）、俄语（西里尔）、法语、日语、英语。
自动识别文字系统选字体，复杂文字整形（阿拉伯连写、天城文合字、泰文声调），
RTL 圆环自动落句尾侧，词长自适应缩放。

| | | | | |
|---|---|---|---|---|
| ![Stadt](examples/multilingual/01-Stadt.jpg) | ![máquina](examples/multilingual/02-máquina.jpg) | ![قارب](examples/multilingual/03-قارب.jpg) | ![ผลไม้](examples/multilingual/04-ผลไม้.jpg) | ![개](examples/multilingual/05-개.jpg) |
| Stadt。德语·衬线 | máquina。西语 | قارب。阿拉伯语·RTL | ผลไม้。泰语 | 개。韩语 |
| ![पहाड़](examples/multilingual/06-पहाड़.jpg) | ![птица](examples/multilingual/07-птица.jpg) | ![mer](examples/multilingual/08-mer.jpg) | ![町](examples/multilingual/09-町.jpg) | ![drink](examples/multilingual/10-drink.jpg) |
| पहाड़。印地语·衬线 | птица。俄语 | mer。法语·衬线 | 町。日语·衬线 | drink。英语 |

各语言选词规则（去冠词、类目名、母语文字不转写、德语名词大写其余小写）
与 60+ 种语言核心类目词表见 [SKILL.md](SKILL.md) 多语言一节。
渲染层覆盖全部常用文字系统，已用 78 种语言逐一实测通过、无缺字。

## 用法

依赖：Python 3 + Pillow，一个粗体中文字体（脚本自动找系统字体：
Linux Noto CJK / macOS 苹方·宋体 / Windows 微软雅黑·宋体）。

```bash
pip install Pillow   # 复杂文字整形需 Pillow 带 libraqm（官方 wheel 默认带）

# 单张：选词看 SKILL.md 决策树，颜色默认自适应
python3 render.py photo.jpg 犬 --scene animal --out 犬.jpg
python3 render.py photo.jpg 山 --scene nature --out 山.jpg

# 任何语言：自动识别文字系统、选字体、整形、RTL 排版
python3 render.py photo.jpg dog --scene animal
python3 render.py photo.jpg Stadt --scene architecture
python3 render.py photo.jpg قارب --scene old
python3 render.py photo.jpg पहाड़ --scene nature

# 指定字体 / 颜色（多字体：sans 黑体 / serif 宋体 / kai 楷体 / rounded 圆体 / mono 等宽）
python3 render.py photo.jpg 楼 --font serif --color 绿
python3 render.py photo.jpg 食 --font sans          # 颜色 auto
python3 render.py photo.jpg 城 --font kai           # 楷体（CJK）
python3 render.py photo.jpg dog --font mono         # 等宽
python3 render.py photo.jpg 山 --weight black       # 字重 light..black
python3 render.py photo.jpg 犬 --font-family "LXGW WenKai"  # 按字体名
python3 render.py --list-fonts 犬                   # 查本机可用风格×字重

# 变体：拉伸 / 空心 / 扭曲 / 缩放 / 自由位置
python3 render.py photo.jpg 咪 --stretch-y 1.7 --x 0.38
python3 render.py photo.jpg 幸 --outline --size 0.24
python3 render.py photo.jpg 犬 --warp twist        # wave/bulge/pinch/twist

# 实况照片与动画：字弹簧弹入
python3 render.py photo.jpg 犬 --live              # JPG+MOV 配对（同 ContentIdentifier）
python3 render.py photo.jpg 犬 --anim mp4          # 或 gif/webp

# 批量成组：JSON 清单一次跑完，颜色自动避开前两张轮换，--json 结构化返回
python3 render.py --batch manifest.json --out-dir out --json

# 看自适应选色的打分过程
python3 render.py photo.jpg 城 --scene architecture --explain
```

参数：`--font auto|sans|serif|kai|rounded|mono`、`--weight
light|regular|medium|semibold|bold|black`、`--font-family` 按字体名、
`--scene` 场景标签（nature/architecture/old
走衬线，food/animal/tech/street/modern/object/people/drink 走无衬线）、
`--color auto|品红|红|黄|绿|青|蓝|#RRGGBB`、`--avoid` 避开的颜色、
`--x/--y` 字中心位置、`--size` 字宽占比（甜区 0.13–0.18）、
`--crop-x/--crop-y` 裁方位置、`--font-file` 指定字体文件、
`--batch/--out-dir/--json/--list-fonts` 批量与自检。

## 审美规则（摘要，完整版见 SKILL.md）

- **一个字**，类目名、书面化：犬不说狗，食不说饭。两个字立刻变标题。
- **笔画与画面复杂度反比**：画面越杂字越简，画面越空字可越繁。
- **颜色只负责打架**：六个霓虹色（品红/红/黄/绿/青/蓝），自适应算法按
  落点色相对撞 + 全图主色调对撞 + 明度差打分，颜色已在画面里占比高时扣分。
  和谐了，这张图就死了。
- **「。」不能省**：空心圆环贴字右下，把标签变成「一句话说完了」。
- **照片不许动**：不调色、不去杂物、不加滤镜，只裁方。图形层粗暴，
  照片层原生态，反差即质感。
- 无描边、无阴影、无渐变。看不清时换颜色，不加描边。

## 作为 Agent Skill 使用

```bash
# 装进你的 Agent skills 目录（按你的 Agent 换路径）
git clone https://github.com/songoao25/one-word-photo ~/.claude/skills/one-word-photo
```

之后发照片说「做成一字。风格」或「配个字」即可：Agent 按决策树自动配字、
定字体、调脚本自适应配色，批量时自动轮换颜色并控制衬线比例，不追问细节。

自检：`python3 tests/smoke_test.py`（无网络，合成图冒烟测试）。

## 重建示例

```bash
python3 examples/build_examples.py   # 从 Lorem Picsum 拉公开底图并重渲染
```

## 灵感来源与致谢

「单字句号」这个玩法——日常照片上压一个字、带一个句号，严肃地给日常
编目——灵感来自抖音创作者 **[@Rosyforo](https://www.douyin.com/search/Rosyforo)**
的「严肃进入单字句号时代」系列。她的审美和玩法（字可以拉伸、空心、
自由挪位置）是这个项目的起点，本仓库是受她启发做的开源工具：
完全免费、没有任何收费，所有人都可以用。谢谢她。

### 社区贡献

<!-- COMMUNITY-CREDITS:START -->

感谢每一位通过代码、报告、测试、建议和有价值的问题帮助项目的人。未直接合并的 PR 也可以获得如实致谢；这不是 Git 提交作者统计。

目前尚无核实的外部贡献记录。欢迎通过 Issue 或 PR 分享你的发现。

[贡献依据与记录](CONTRIBUTORS.md) · [贡献指南](CONTRIBUTING.md)

<!-- COMMUNITY-CREDITS:END -->

## License

采用 [MITNC-1.0](LICENSE)（MIT + No Claude）许可：除 Anthropic, PBC 及其关联方外，任何人均可按 MIT 式条款使用。
示例底图为 Unsplash 摄影师作品，经 Lorem Picsum 获取，版权归原摄影师，
署名与链接见 [examples/CREDITS.md](examples/CREDITS.md)。
