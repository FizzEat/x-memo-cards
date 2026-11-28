# X Memo Cards & Cinema Interview Poster

> 一套专为 **X (Twitter) 与访谈/播客内容传播** 打造的 2x Retina 视觉排版引擎 + Agent Skills 套件（支持 **Antigravity / Codex / Claude Code** 一键安装）。
>
> All-in-one visual content suite for X & interview creators: **High-Density 2-Page Memo Cards** (`x-memo`) + **Cinema-Grade Interview Quote Posters** (`cinema-poster`).

---

## 两大核心模块（一套仓库，一键全装）

### 1. `x-memo` — 高密度双页 X 笔记图（吃透停留时长与书签收藏）

上传 2 张 4:5 竖版图到 X 自动左右并排展示，内置**动态规划双页高度平衡**、6 种荧光笔配色与 3 种纸面质感，支持 Markdown / JSON 直出及 `yt-dlp` 视频字幕一键提取。

<p align="center">
  <img src="assets/preview-dario-zh.jpg" alt="Anthropic CEO 谈下一代 UI — 薰衣草紫高亮双页预览" width="880" />
</p>

<p align="center">
  <img src="assets/preview-starlink-zh.jpg" alt="星链上车 — 经典黄荧光笔双页预览" width="435" />
  <img src="assets/preview-granola-en.jpg" alt="Granola AEO Playbook — English 2-page Memo Preview" width="435" />
</p>

### 2. `cinema-poster` — 电影感访谈金句画报（告别“百叶窗碎条”与粗黑描边）

基于 **HTML/CSS/SVG + Headless Chrome 2x Retina（`2160×2880`）** 渲染，内置两套旗舰电影主题：
- **`darkroom`（Criterion 35mm 电影暗房风）**：35mm 细框人像 + 胶片颗粒暗角 + 宋体暖金语义重音 + **真实音频 RMS 声波纹** + 档案时间码；
- **`fullbleed`（A24 全出血电影海报风）**：3:4 全出血人像 + **亮度自适应电影渐层暗角（Luminance-aware Scrim）** + 零描边居中字幕 + 播放进度条。

<p align="center">
  <img src="assets/preview-cinema-darkroom.jpg" alt="Cinema Darkroom 35mm 电影暗房风" width="420" />
  <img src="assets/preview-cinema-fullbleed.jpg" alt="A24 Full-Bleed 全出血无缝海报风" width="420" />
</p>

---

## 一键安装（Antigravity / Codex / Claude Code）

```bash
git clone https://github.com/FizzEat/x-memo-cards.git
cd x-memo-cards
./install.sh
```

`install.sh` 会自动完成：
1. 安装两个全局 CLI：`x-memo` 和 `cinema-poster`；
2. 将 `skills/x-memo-cards/` 与 `skills/cinema-interview-poster/` 同时安装到本机已存在的 **Antigravity** (`~/.gemini/config/skills/`)、**Codex** (`~/.codex/skills/`) 与 **Claude Code** (`~/.claude/skills/`)；
3. 自动自检 Google Chrome/Chromium、`ffmpeg`、`ffprobe` 与可选的 `yt-dlp`。

---

## 快速上手

### 模式一：高密度双页 X 笔记 (`x-memo`)

```bash
# 1. 从视频链接提取干净文字稿（免下载大视频）
x-memo fetch-transcript "https://www.youtube.com/watch?v=..." -o ./work

# 2. 用 Markdown 渲染双页 2x Retina 成图（2160×2700）+ X 并排预览图
x-memo render examples/dario-next-ai-ui.md --output-dir ./out
x-memo render examples/starlink-on-tesla.md --highlight yellow --paper white --output-dir ./out
x-memo render examples/granola-aeo-en.md --highlight lavender --paper ivory --output-dir ./out
```

Markdown 语法极简，支持 `==荧光笔高亮==` 与 `**加粗**`：
- `--highlight`：`yellow` / `lavender` / `mint` / `sky` / `coral` / `amber`
- `--paper`：`white` / `ivory` / `dark`

### 模式二：电影感访谈金句画报 (`cinema-poster`)

```bash
# 1. 从本地访谈视频抽候选帧总览，挑最有情绪张力的微表情帧
cinema-poster sample interview.mp4 --start 20 --end 50 --interval 0.5 -o samples.jpg

# 2. 渲染 Criterion 暗房风 或 A24 全出血海报（2160×2880）
cinema-poster render examples/cinema/rick-rubin-darkroom.json --output-dir ./out
cinema-poster render examples/cinema/rick-rubin-fullbleed.json --output-dir ./out

# 一键切换黑白大师滤镜或现代无衬线体
cinema-poster render examples/cinema/rick-rubin-darkroom.json --look ilford-hp5 --font sans --output-dir ./out
```

内置 4 套电影胶片预设（`--look`）：`kodak-500t`（默认）、`portra-400`、`ilford-hp5`（黑白高反差）、`neutral`。

---

## License

[MIT](LICENSE)
