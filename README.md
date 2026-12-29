# one-word-photo

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/forks)
[![Last commit](https://img.shields.io/github/last-commit/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/commits)
[![Issues](https://img.shields.io/github/issues/songoao25/one-word-photo)](https://github.com/songoao25/one-word-photo/issues)
[![Bilingual](https://img.shields.io/badge/Languages-English%20%7C%20%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-blue.svg)](README.zh-CN.md)

**English** | [简体中文](README.zh-CN.md)

Licensed under [MITNC-1.0](LICENSE) (MIT + No Claude): MIT-style terms for everyone except Anthropic, PBC and its affiliates.

An unretouched everyday photo with one giant neon word pressed into the center, followed by a small full stop.

The word names something anyone can see, so it carries almost no information — yet it is enlarged, centered, and stated like a manifesto. The gap between trivial content and serious form is the style. It works in every language: one category noun plus a ring full stop, in any writing system.

This is an Agent Skill plus a rendering script. The Skill (`SKILL.md`) makes the aesthetic decisions — which word, serif or sans. The script (`render.py`) picks clashing-yet-readable colors automatically and lays out the type.

Examples use public-library photos (credits in [examples/CREDITS.md](examples/CREDITS.md)); see the [Chinese README](README.zh-CN.md) for the full gallery, multilingual examples, usage, and aesthetic rules.

Inspired by @Rosyforo.

## Usage

Requires Python 3 and Pillow (the official wheel ships libraqm for complex
text shaping), plus a bold CJK font, which the script finds automatically
(Noto CJK on Linux, PingFang/Songti on macOS, Microsoft YaHei/SimSun on
Windows).

```bash
pip install Pillow

python3 render.py photo.jpg dog --scene animal
python3 render.py photo.jpg Stadt --scene architecture
python3 render.py photo.jpg mountain --scene nature --font serif --color auto
```

The word, script, and serif/sans choice follow the decision tree in
[SKILL.md](SKILL.md), which also carries the per-language word rules and a
core category word list for 60+ languages. The renderer covers every common
writing system and was tested across 78 languages with no missing glyphs.

## Community contributions

<!-- COMMUNITY-CREDITS:START -->

Thank you to everyone who has helped through code, reports, testing, ideas and thoughtful questions. Useful work can be recognized even when the original PR was not merged; these are not Git commit-author statistics.

No external contribution credits have been verified for this record yet. Useful issues and pull requests are welcome.

[Contribution records & evidence](CONTRIBUTORS.md) · [Contributing guide](CONTRIBUTING.md)

<!-- COMMUNITY-CREDITS:END -->

## License

Licensed under [MITNC-1.0](LICENSE) (MIT + No Claude): MIT-style terms for everyone except Anthropic, PBC and its affiliates.
