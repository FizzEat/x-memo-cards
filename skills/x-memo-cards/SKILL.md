---
name: x-memo-cards
description: 将视频字幕、访谈文字稿或用户提供的文案，提炼并渲染为 X (Twitter) 算法高推荐的「双页高密度笔记/备忘录图」（2 张 4:5 竖版并排展示，荧光笔高亮主标题 + 结构化高密度要点），最大化停留时长与收藏率。
---

# X Memo Cards Skill

专为 **X (Twitter) 信息流停留时长（Dwell Time）与收藏率（Bookmark Rate）** 设计的高密度笔记卡片生成技能。

## 为什么这种格式吃透 X 算法？
- 上传 **2 张 4:5 竖版图** 时，X 会把两张图**左右并排**展示，像摊开的创始人备忘录或复习清单；
- 信息密度高、纯白/米白纸面克制干净，读者会下意识点击放大、逐条阅读 30–60 秒并点 **Bookmark**；
- 极度克制的设计（零花哨图标、零营销海报感）反而让用户觉得是“一手高价值内部笔记”。

## 标准工作流

1. **获取素材**
   - 若用户提供视频链接（如 YouTube/播客）：
     ```bash
     python3 -m x_memo.cli fetch-transcript "VIDEO_URL" -o ./work
     ```
   - 若用户直接给文字稿、文章或粗纲，直接进入提炼步骤。
2. **提炼为高密度 Markdown 备忘录**
   - **主标题（`#`）**：一句话说清“谁 + 怎么做到什么结果”，用 `==关键短语==` 标出唯一荧光笔高亮区；
   - **章节数**：推荐 **8–10 个小节（`##`）**，引擎会自动按视觉高度通过动态规划平衡到 Page 1 和 Page 2；
   - **每节要点**：3–4 条精炼 bullet，保留**具体数字、动作动词、反常识判断**，删掉一切连接废话；
   - **配色选择**：`highlight` 可选 `yellow`（默认经典）、`lavender`（科技/SaaS）、`mint`、`sky`、`coral`；`paper` 可选 `white`（X 原生感最强）、`ivory`、`dark`。
3. **渲染 2x Retina 成品与 X 并排预览图**
   ```bash
   python3 -m x_memo.cli render memo.md --output-dir ./out
   ```
   会同时产出 `memo_page_01.png`、`memo_page_02.png`（直接上传到 X 的 2 张图）以及 `memo_x_preview.png`（模拟 X 信息流双图并排效果，方便发前目测质检）。
   详细密度与提炼准则见 [references/density-guide.md](references/density-guide.md)。
