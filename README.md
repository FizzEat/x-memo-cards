# X Memo Cards

> 把访谈视频、播客字幕或任意文案，一键排版为 **X (Twitter) 算法高推荐的双页高密度笔记图**（2× 4:5 竖版并排展示，荧光笔高亮主标题 + 动态规划自动平衡双页密度 + 2x Retina 渲染）。
>
> Turn any interview video, podcast transcript, or Markdown note into **high-density 2-page X (Twitter) memo cards** engineered for dwell time and bookmarks.

<p align="center">
  <img src="assets/preview-dario-zh.jpg" alt="Anthropic CEO 谈下一代 UI — 薰衣草紫高亮双页预览" width="880" />
</p>

<p align="center">
  <img src="assets/preview-starlink-zh.jpg" alt="星链上车 — 经典黄荧光笔双页预览" width="435" />
  <img src="assets/preview-granola-en.jpg" alt="Granola AEO Playbook — English 2-page Memo Preview" width="435" />
</p>

---

## 为什么这种格式吃透 X 推荐算法？

- **双图 4:5 并排展开**：在 X 信息流上传 2 张 4:5 竖版图会自动左右并排，像摊开的创始人内部备忘录或复习清单。
- **高信息密度 = 高停留时长 + 高收藏率**：极度克制的纯白/米白纸面 + 唯一荧光笔题眼，天然激发读者**点击放大、逐条读完并点 Bookmark**。
- **零溢出动态平衡**：内置动态规划分页器（`balance_sections_across_pages`），把 Page 1 主标题高度纳入计算，自动让左右两页视觉高度高度对称，绝不头重脚轻。

---

## 一键安装（支持 Antigravity / Claude Code / Codex）

```bash
git clone https://github.com/Nicebeaf/x-memo-cards.git
cd x-memo-cards
./install.sh
```

`install.sh` 会自动完成：
1. 以可编辑模式安装 Python CLI（`x-memo`）；
2. 自动把 `skills/x-memo-cards/` 安装到本机已存在的 **Antigravity** (`~/.gemini/config/skills/`)、**Claude Code** (`~/.claude/skills/`) 与 **Codex** (`~/.codex/skills/`) 全局目录；
3. 运行 `check-env` 校验本机 Chrome/Chromium 与可选的 `yt-dlp`。

> **依赖说明**：仅需 `Python 3.10+`、`Pillow` 和本机已安装的 `Google Chrome / Chromium`（使用 Headless Chrome 2x Retina 渲染，输出 `2160×2700` 高清 PNG）；如需从 YouTube/播客链接拉字幕，可选安装 `yt-dlp`。

---

## 快速上手

### 1. 写一份极简 Markdown 备忘录

支持 `==荧光笔高亮==` 和 `**加粗**`：

```markdown
---
highlight: lavender
paper: white
pages: 2
aspect: 4:5
footer: "Anthropic CEO 访谈拆解 · 建议收藏"
---

# Anthropic CEO 谈下一代 UI：==Chat 只是过渡==

## 现状诊断：我们今天还没有真正的「AI 原生 UI」
- 今天和 AI 交互依然是在文本框里打字——本质上和 **1970 年代的终端** 没区别，只是加了圆角。
- 底层智能已经发生代际跃迁，但前端交互外壳几乎原地踏步。

## 终局判断：这是决定下一波胜负的「界面问题」
- 目前市场上还没有任何一款产品真正解决“后台托管 vs 一键深潜排错”的矛盾。
```

### 2. 一键渲染 2x Retina 成图 + X 并排预览

```bash
# 渲染自带示例
x-memo render examples/dario-next-ai-ui.md --output-dir ./out
x-memo render examples/starlink-on-tesla.md --output-dir ./out
x-memo render examples/granola-aeo-en.md --output-dir ./out

# 命令行随时切换荧光笔配色与纸面质感
x-memo render examples/dario-next-ai-ui.md --highlight yellow --paper ivory --output-dir ./out
```

输出文件：
- `*_page_01.png`、`*_page_02.png`：`2160×2700`（4:5 2x Retina），直接上传到 X 发帖；
- `*_x_preview.png`：模拟 X 信息流双图并排效果，发前一眼质检。

### 3. 从视频链接直接提取文字稿

```bash
x-memo fetch-transcript "https://www.youtube.com/watch?v=..." -o ./work
```

免下载大视频，直接用 `yt-dlp` 拉取并清洗出干净的 `transcript.txt` + `source_meta.json`，交给你的 Agent 按 `SKILL.md` 提炼成 Markdown 后直接出图。

---

## 配色与主题参数

| 参数 | 可选值 | 说明 |
|---|---|---|
| `--highlight` | `yellow` / `lavender` / `mint` / `sky` / `coral` / `amber` | 主标题荧光笔高亮色 |
| `--paper` | `white` / `ivory` / `dark` | 纸面质感（默认 X 原生纯白） |
| `--pages` | `1` / `2` / `3` / `4` | 自动平衡页数（X 推荐 `2`） |
| `--aspect` | `4:5` / `3:4` | 卡片比例（默认 `4:5`） |
| `--scale` | `1` / `2` / `3` | Retina 缩放倍率（默认 `2`） |

## License

[MIT](LICENSE)
