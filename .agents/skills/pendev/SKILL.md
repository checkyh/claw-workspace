---
name: pendev
description: Pencil .pen 文件设计与开发。支持两种模式：(1) CLI 模式 — 使用 pencil CLI AI agent 生成/迭代设计；(2) 手动模式 — 直接编写 .pen JSON。优先使用 CLI 模式，手动模式作为微调和兜底。所有设计必须遵循项目 DESIGN.md 设计系统。当用户要求生成、修改或修复 .pen 文件时使用此 skill。
metadata:
  author: OpenClaw
  version: "2.0"
---

# Pencil 设计开发规范

创建专业视觉设计（App 界面、网页、仪表盘、组件等），输出 `.pen` 格式文件。

**两种模式，CLI 优先：**

| 模式 | 场景 | 方式 |
|------|------|------|
| **CLI 优先** | 新建设计、迭代修改、整体布局 | `pencil --out --prompt --export` |
| **手动兜底** | 微调细节、修复 schema 错误、CLI 不可用 | 直接编辑 .pen JSON |

---

## 1. 环境准备

### 1.1 检查安装

```bash
pencil version
```

未安装则：

```bash
sudo npm install -g @pencil.dev/cli
```

### 1.2 认证状态

```bash
pencil status
```

未认证时需完成登录：

```bash
# 方式一：邮箱登录
pencil login --email you@example.com

# 方式二：环境变量（适合 CI/自动化）
export PENCIL_CLI_KEY=<your-key>
```

> ⚠️ CLI 模式需要认证 + Claude Code agent 支持。如无法认证，降级为手动模式。

### 1.3 版本检查

```bash
npm view @pencil.dev/cli version   # 最新版
pencil version                      # 已安装版
```

不一致时升级：`sudo npm install -g @pencil.dev/cli`

---

## 2. CLI 模式 — 设计生成

### 2.1 核心命令

```bash
pencil --out <output.pen> --prompt "<design description>" --export <output.png> --export-scale 2
```

**关键参数：**
- `--out, -o` — 保存 .pen 文件路径（必填）
- `--prompt, -p` — 设计描述（必填）
- `--export, -e` — 导出图片路径
- `--export-scale 2` — 2x 分辨率，确保清晰
- `--export-type` — 格式：png（默认）/ jpeg / webp / pdf
- `--in, -i` — 基于已有 .pen 文件迭代
- `--model, -m` — 指定模型（默认 Opus）

### 2.2 Prompt 策略

**直接传递用户需求**，不要自行扩展用户未说的设计细节。Pencil CLI 有自己的 AI 设计 agent 处理布局、排版、间距等创意决策。

但**项目设计系统约束必须包含在 prompt 中**，这是项目要求而非个人偏好：

```
Design a [user's request].

Design system constraints:
- Primary brand color: #0ED398 (for main buttons, selected states, key interactions)
- Secondary accent: #FF5E13 (for badges, secondary CTAs only)
- Page background: #F6F6F6, Card/container background: #FFFFFF
- Text hierarchy: #333333 (primary) / #666666 (secondary) / #909090 (tertiary)
- Border: #E0E0E0 (default) / #EBEBEB (light)
- Border radius: 4px (small controls) / 6px (cards, panels) / 9999px (pills, avatars)
- Font: Inter, sizes: 24px bold (numbers) / 16px (titles) / 13px (body) / 10px (caption)
- Style: enterprise professional, clean, modern, high information density, no marketing decoration
```

### 2.3 耗时预期

| 复杂度 | 示例 | 预计耗时 |
|--------|------|---------|
| 简单 | 单个卡片、组件 | 1-2 分钟 |
| 中等 | App 界面、Landing 页一屏 | 2-3 分钟 |
| 复杂 | 完整 Dashboard、多模块页面 | 3-5+ 分钟 |

**执行时设置超时 ≥ 600000ms（10 分钟）**，并提前告知用户等待时间。

### 2.4 生成后流程

1. **查看结果**：读取导出的 PNG 图片，确认视觉效果
2. **展示给用户**：始终展示图片 — 这是设计交付的核心
3. **如需修改**：使用 `--in` 迭代（见 §3）
4. **如需微调**：手动编辑 .pen JSON（见 §5）

---

## 3. CLI 模式 — 设计迭代

使用 `--in` 加载已有设计并应用修改：

```bash
pencil --in design.pen --out design-v2.pen --prompt "Make the header larger and change the accent color to green" --export design-v2.png --export-scale 2
```

**迭代命名建议：**
- 版本递增：`design.pen` → `design-v2.pen` → `design-v3.pen`
- 或覆盖：`--in design.pen --out design.pen`（直接覆盖原文件）

**Prompt 原则：** 迭代时只描述要修改的部分，不要重复完整设计描述。

---

## 4. CLI 模式 — 从现有设计生成变体

基于已有 .pen 文件创建不同变体：

```bash
# 暗色主题变体
pencil --in design.pen --out design-dark.pen --prompt "Convert to dark theme" --export design-dark.png --export-scale 2

# 不同布局变体
pencil --in design.pen --out design-sidebar.pen --prompt "Rearrange with sidebar navigation instead of top nav" --export design-sidebar.png --export-scale 2
```

---

## 5. 手动模式 — .pen JSON Schema

当 CLI 不可用、需要精确微调、或修复 schema 错误时，直接编辑 .pen JSON。

### 5.1 顶层结构

```json
{
  "version": "2.11",
  "children": [ ... ]
}
```

- **`version`** 必须存在，当前版本 `"2.11"`
- **`children`** 是根节点数组

### 5.2 通用节点规则

**每个节点（frame/text）必须有：**

| 属性 | 类型 | 说明 |
|------|------|------|
| `type` | string | `"frame"` 或 `"text"` |
| `id` | string | 唯一标识符，如 `"bi8Au"`，**必须有** |
| `name` | string | 有意义的名称 |

缺少 `id` 或 `version` 会导致文件无法打开。

### 5.3 Frame 节点

```json
{
  "type": "frame",
  "id": "UFhGG",
  "name": "Agent运行时层",
  "x": 34,
  "y": 150,
  "width": 700,
  "height": 300,
  "fill": "#F8FAFC",
  "stroke": { "thickness": 1, "fill": "#CBD5E1" },
  "cornerRadius": 8,
  "layout": "none",
  "clip": true,
  "gap": 8,
  "padding": 10,
  "alignItems": "center",
  "justifyContent": "center",
  "children": [ ... ]
}
```

### 5.4 布局模式

| `layout` 值 | 子元素定位 | 可用属性 |
|-------------|-----------|---------|
| `"none"` | `x` / `y` 绝对定位 | 无 gap/padding |
| `"vertical"` | 垂直自动排列 | `gap`, `padding`, `alignItems`, `justifyContent` |

- **没有 `"horizontal"` 布局** — 横向排列需要嵌套 frame
- `clip: true` 可选：裁剪超出边界的子元素
- **`padding`**: 单值数字 `"padding": 10`，不要用数组
- **`gap`**: 仅 layout 为 vertical 时生效

### 5.5 Text 节点

```json
{
  "type": "text",
  "id": "uyBXR",
  "name": "agentTitle",
  "x": 20,
  "y": 15,
  "content": "Agent 运行时（框架层）",
  "fill": "#1E293B",
  "fontFamily": "Inter",
  "fontSize": 14,
  "fontWeight": "bold"
}
```

- **`fontFamily`**: 必须有，常用 `"Inter"`
- **`fontSize`**: 数字，单位 pt
- **`fontWeight`**: 仅支持 `"bold"` 和 `"normal"`（无 medium/semibold）

### 5.6 字段映射表（错误 → 正确）

| ❌ 错误字段 | ✅ 正确字段 |
|------------|-----------|
| `"text": "..."` | `"content": "..."` |
| `"color": "#xxx"` | `"fill": "#xxx"` |
| `"backgroundColor": "#xxx"` | `"fill": "#xxx"` |
| `"border": "1px solid #xxx"` | `"stroke": { "thickness": 1, "fill": "#xxx" }` |
| `"borderRadius": 6` | `"cornerRadius": 6` |
| `"fontWeight": 500` | `"fontWeight": "normal"` 或 `"bold"` |
| `"textGrowth": "fixed-width"` | 删除此属性 |
| `"lineHeight": 1.6` | 删除此属性 |
| `"padding": [8, 12, 8, 12]` | `"padding": 10`（单值） |
| `"layout": "horizontal"` | 不存在，用嵌套 frame 实现 |

### 5.7 ID 生成规则

随机字母数字组合，6-8 位：`"bi8Au"`, `"UFhGG"`, `"e28RS"`。不用序号或可预测 ID。

---

## 6. DESIGN.md 设计系统

**所有设计（CLI 或手动）必须遵循以下设计系统，不得引入规范外数值。**

### 6.1 品牌色

| 角色 | 色值 | 用途 |
|------|------|------|
| 品牌主色 | `#0ED398` | 主按钮 fill、选中态、关键交互 |
| 品牌 hover | `#0BBF87` | 按钮 hover 态 |
| 品牌浅底 | `#E6FBF4` | 成功标签背景、选中行底色 |
| 强调色 | `#FF5E13` | badge、次级 CTA、收集类卡片 |
| 强调浅底 | `#FFF0EA` | 警告/必填标签背景 |

### 6.2 背景色

| 角色 | 色值 | 用途 |
|------|------|------|
| 页面背景 | `#F6F6F6` | 页面大背景 fill |
| 容器白底 | `#FFFFFF` | 卡片/面板 fill |
| 极浅底色 | `#F0F0F0` | 可选/禁用态背景 |

### 6.3 文本色

| 角色 | 色值 | 用途 |
|------|------|------|
| 主文本 | `#333333` | 标题、核心正文 fill |
| 次文本 | `#666666` | 副标题、辅助说明 fill |
| 三级文本 | `#909090` | 占位符、时间戳、说明 fill |

### 6.4 边框色

| 角色 | 色值 | 用途 |
|------|------|------|
| 默认 | `#E0E0E0` | stroke fill |
| 轻量 | `#EBEBEB` | 分隔线 fill |
| 聚焦 | `#0ED398` | 输入框 focus stroke |

### 6.5 状态色

| 状态 | 色值 | 用途 |
|------|------|------|
| 成功 | `#0ED398` | 正向状态文字/图标 |
| 警告 | `#FF5E13` | 警告文字 |
| 失败 | `#D63A49` | 错误文字 |
| 信息 | `#3B82F6` | 信息类文字 |

### 6.6 圆角规范（严格三档）

| Token | 值 | `cornerRadius` | 适用场景 |
|-------|-----|----------------|---------|
| small | 4px | `4` | 按钮、输入框、标签、小型控件 |
| regular | 6px | `6` | 卡片、面板、弹窗 |
| full | 9999px | `9999` | pill 标签、头像、胶囊按钮 |

> ⚠️ 不使用 8px/12px/20px/24px 等规范外圆角。

### 6.7 字阶规范

| 层级 | 字号 | `fontWeight` | 用途 |
|------|------|-------------|------|
| T1 Numbers | 24px | `"bold"` | 金额、关键数字 |
| T2 Headline | 22px | `"bold"` | 大标题、Banner |
| T3 NavbarTitle | 17px | `"normal"` | 导航标题 |
| T4 Headline | 16px | `"normal"` | 模块标题 |
| T5 Body | 13px | `"normal"` | 正文、表格文字（默认） |
| T6 Caption | 10px | `"normal"` | 时间戳、辅助说明 |

> Pencil 不支持 600/500 字重，标题用 `"bold"` + 较小字号区分层级。

### 6.8 字体

```
fontFamily: "Inter"
中文字体族: "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif
```

### 6.9 设计风格

- 企业级中后台 + 轻科技感 + 高信息效率 + 审慎品牌表达
- **不做营销页、不做过度花哨、不用夸张渐变、不过度圆润卡通**
- 以 v2 样稿方向为视觉基线
- 页面使用中等偏宽松的企业级信息密度

### 6.10 状态标签

| 类型 | 背景 fill | 文字 fill | 圆角 |
|------|----------|----------|------|
| 成功 | `#E6FBF4` | `#0ED398` | `4` 或 `9999` |
| 警告 | `#FFF0EA` | `#FF5E13` | `4` 或 `9999` |
| 失败 | `#FFF5F5` | `#D63A49` | `4` 或 `9999` |
| 信息 | `#DBEAFE` | `#3B82F6` | `4` 或 `9999` |
| 默认 | `#F6F6F6` | `#909090` | `4` 或 `9999` |

---

## 7. 完整工作流

### 7.1 新建设计（推荐流程）

```
1. 确认 pencil CLI 可用（pencil version + pencil status）
   └─ 不可用 → 手动模式（§5）

2. 构造 prompt = 用户需求 + 设计系统约束（§2.2）

3. 执行生成（超时 ≥ 600s）
   pencil --out designs/xxx.pen --prompt "..." --export designs/xxx.png --export-scale 2

4. 读取并展示 PNG 图片给用户

5. 用户需要修改？
   ├─ 大改动 → CLI 迭代（--in）
   └─ 小微调 → 手动编辑 .pen JSON（§5）

6. 手动编辑后验证（§8 检查清单）
```

### 7.2 迭代设计

```
1. 确认有上一版 .pen 文件

2. 构造迭代 prompt（只描述变更）

3. 执行迭代
   pencil --in design.pen --out design-v2.pen --prompt "..." --export design-v2.png --export-scale 2

4. 读取并展示新 PNG

5. 重复迭代直到满意
```

### 7.3 纯手动（CLI 不可用时）

```
1. 按 §5 schema 规范编写 .pen JSON
2. 按 §6 设计系统填入正确的颜色/圆角/字号
3. 按 §8 检查清单验证
4. 保存文件，告知用户在 Pencil 中打开查看
```

---

## 8. 检查清单

### Schema 检查（文件能否打开）

- [ ] 顶层有 `"version": "2.11"`
- [ ] 每个节点有唯一 `id`
- [ ] 文字节点用 `"content"` 不是 `"text"`
- [ ] 颜色用 `"fill"` 不是 `"color"` / `"backgroundColor"`
- [ ] 边框用 `"stroke": { "thickness", "fill" }` 对象
- [ ] 圆角用 `"cornerRadius"`
- [ ] 字重用 `"bold"` / `"normal"` 字符串
- [ ] 有 `"fontFamily"`
- [ ] `padding` 用单值数字
- [ ] 没有 `"layout": "horizontal"`
- [ ] 没有 `textGrowth` / `lineHeight` 等不存在的属性

### 设计规范检查（是否符合 DESIGN.md）

- [ ] 颜色严格使用 token 值，不引入新色
- [ ] 圆角仅使用 4 / 6 / 9999 三档
- [ ] 字号使用 T1-T6 字阶体系
- [ ] 品牌绿 `#0ED398` 仅用于主交互和成功状态
- [ ] 橙色 `#FF5E13` 仅用于次级强调和警告
- [ ] 页面背景使用 `#F6F6F6`
- [ ] 卡片白底使用 `#FFFFFF`
- [ ] 状态标签使用浅底 + 深色字方案

---

## 9. 工作目录

设计文件保存在用户工作目录或 `designs/` 子目录下，不要使用临时目录 — 用户需要找到并迭代这些文件。

---

## 10. CLI 常见问题

| 问题 | 解决 |
|------|------|
| `pencil: command not found` | `sudo npm install -g @pencil.dev/cli` |
| `Not authenticated` | `pencil login --email ...` 或设置 `PENCIL_CLI_KEY` |
| 生成超时 | 增加超时至 600s+，复杂设计需要更多时间 |
| 导出失败 | 检查输出路径是否有写权限 |
| 设计不符合规范 | 在 prompt 中更明确地包含设计系统约束，或手动微调 .pen JSON |
