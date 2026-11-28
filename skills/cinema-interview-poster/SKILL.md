---
name: cinema-interview-poster
description: 将访谈/播客视频或剧照制作成 Criterion 暗房画报（darkroom）或 A24 全出血电影海报（fullbleed）风格的高定 3:4 社交长图。采用 HTML/CSS + Headless Chrome 2x Retina 渲染，彻底告别传统字幕拼图的“百叶窗碎条”和粗黑描边。
---

# Cinema Interview Poster Skill

本 Skill 用于把访谈、播客、纪录片片段转化为 **电影级审美的 3:4 社交画报（`2160×2880` Retina PNG）**。

## 两大旗舰主题（根据素材与气质选用）

| 主题 | 气质参考 | 适用场景 | 标志元素 |
|---|---|---|---|
| `darkroom` | Criterion Collection / 35mm 暗房 | 深度人文、哲学、人物专访、需要中英双语或强档案感 | 35mm 细框画幅 + 宋体排版 + 暖金语义重音 + 真实音频声波纹 |
| `fullbleed` | A24 纪录片官方海报 | 强沉浸感全出血人像、情绪张力极强的金句独白 | 无缝亮度自适应暗角（Luminance Scrim）+ 零描边居中字幕 + 播放进度条 |

## 标准工作流

1. **环境检查**
   ```bash
   python3 -m cinema_poster.cli check-env
   ```
2. **挑情绪落点帧（视频素材）**
   用 `sample` 生成候选帧总览图，优先挑选 **说完金句后 0.3–0.5 秒的微表情/停顿/眼神光帧**，避开张大嘴或运动模糊帧：
   ```bash
   python3 -m cinema_poster.cli sample VIDEO.mp4 --start 30 --end 42 --interval 0.5 -o samples.jpg
   ```
3. **撰写 JSON 排版规格**
   - 用 `~铺垫句~`（或 `"role": "lead"`）降权背景引入句；
   - 用 `==核心题眼==` 标出 1～2 处最关键的 2–6 字隐喻或情绪落点（严禁整句标黄）；
   - 如源图底部带烧录字幕，设 `"crop_bottom": 0.36` 自动裁净；
   - 填写完整的 `show`、`episode`、`speaker`、`speaker_role`、`start_time`、`end_time`，让引擎自动生成档案时间码与真实音频声波。
4. **渲染 2x Retina 成图并目测质检**
   ```bash
   python3 -m cinema_poster.cli render spec.json --output-dir ./out
   ```
   详细排版与构图质检规范见 [references/aesthetic-guide.md](references/aesthetic-guide.md)。
