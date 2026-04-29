---
name: pendev
description: Pencil .pen 文件开发规范。用于创建、编辑和修复 .pen 文件时遵循正确的 schema 格式，并结合众安 DESIGN.md 设计系统输出正确的颜色、圆角、字体、组件风格。当用户要求生成、修改或修复 .pen 文件时使用此 skill。
metadata:
  author: OpenClaw
  version: "1.0"
---

# Pencil .pen 开发规范

Pencil (.pen) 是 JSON 格式的 UI 设计文件。必须严格遵循以下 schema，否则文件无法在 Pencil 中打开。

**颜色、圆角、字体、组件风格必须同时遵循项目 DESIGN.md（众安内部产品设计规范），详见第 8 节。**

## 1. 顶层结构

```json
{
  "version": "2.11",
  "children": [ ... ]
}
```

- **`version`** 必须存在，当前版本 `"2.11"`
- **`children`** 是根节点数组

## 2. 通用节点规则

**每个节点（frame/text）必须有：**

| 属性 | 类型 | 说明 |
|------|------|------|
| `type` | string | `"frame"` 或 `"text"` |
| `id` | string | 唯一标识符，如 `"bi8Au"`，**必须有** |
| `name` | string | 有意义的名称 |

缺少 `id` 或 `version` 会导致文件无法打开。

## 3. Frame 节点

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
  "stroke": {
    "thickness": 1,
    "fill": "#CBD5E1"
  },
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

### 布局模式

| `layout` 值 | 子元素定位 | 可用属性 |
|-------------|-----------|---------|
| `"none"` | `x` / `y` 绝对定位 | 无 gap/padding |
| `"vertical"` | 垂直自动排列 | `gap`, `padding`, `alignItems`, `justifyContent` |

- **没有 `"horizontal"` 布局** — 横向排列需要嵌套 frame 或使用 `justifyContent` 在 vertical 中处理
- `clip: true` 可选：裁剪超出边界的子元素

### 间距属性

- **`padding`**: 单值数字 `"padding": 10`，**不要**用数组 `[top, right, bottom, left]`
- **`gap`**: 仅 layout 为 vertical 时生效

## 4. Text 节点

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

### 字体

- **`fontFamily`**: 必须有，常用 `"Inter"`
- **`fontSize`**: 数字，单位 pt
- **`fontWeight`**: 字符串，仅支持 `"bold"` 和 `"normal"`

| 设计意图 | fontWeight 值 |
|---------|--------------|
| 400 Regular | `"normal"` |
| 500 Medium | `"normal"`（Pencil 没有 medium） |
| 600 Semibold | `"bold"` |
| 700 Bold | `"bold"` |

## 5. 字段映射表（错误 → 正确）

| ❌ 错误字段（CSS风格） | ✅ 正确字段（Pencil schema） |
|----------------------|--------------------------|
| `"text": "..."` | `"content": "..."` |
| `"color": "#xxx"` | `"fill": "#xxx"` |
| `"backgroundColor": "#xxx"` | `"fill": "#xxx"` |
| `"border": "1px solid #xxx"` | `"stroke": { "thickness": 1, "fill": "#xxx" }` |
| `"borderRadius": 6 | `"cornerRadius": 6` |
| `"fontWeight": 500` | `"fontWeight": "normal"` 或 `"bold"` |
| `"fontWeight": 400` | `"fontWeight": "normal"` |
| `"fontWeight": 600` | `"fontWeight": "bold"` |
| `"textGrowth": "fixed-width"` | **删除此属性** |
| `"lineHeight": 1.6` | **删除此属性** |
| `"padding": [8, 12, 8, 12]` | `"padding": 10`（单值） |
| `"layout": "horizontal"` | **不存在**，用嵌套 frame 实现 |

## 6. 检查清单

创建/编辑 .pen 文件后，检查：

- [ ] 顶层有 `"version": "2.11"`
- [ ] 每个节点有唯一 `id`（短字符串如 `"bi8Au"`）
- [ ] 文字节点用 `"content"` 不是 `"text"`
- [ ] 颜色用 `"fill"` 不是 `"color"` / `"backgroundColor"`
- [ ] 边框用 `"stroke": { "thickness", "fill" }` 对象
- [ ] 圆角用 `"cornerRadius"`
- [ ] 字重用 `"bold"` / `"normal"` 字符串
- [ ] 有 `"fontFamily": "Inter"`
- [ ] `padding` 用单值数字
- [ ] 没有 `"layout": "horizontal"`
- [ ] 没有 `textGrowth` / `lineHeight` 等不存在的属性

## 7. ID 生成规则

使用随机字母数字组合，6-8 位即可，如：`"bi8Au"`, `"UFhGG"`, `"e28RS"`。不要使用序号或可预测的 ID。

---

## 8. 众安 DESIGN.md 设计系统

**所有 .pen 文件的颜色、圆角、字体、组件风格必须遵循以下设计系统，不得自行引入规范外数值。**

### 8.1 品牌色

| 角色 | 色值 | Pencil 用途 |
|------|------|------------|
| 品牌主色 `color.main` | `#0ED398` | 主按钮 fill、选中态、关键交互 |
| 品牌 hover `color.main.hover` | `#0BBF87` | 按钮 hover 态 |
| 品牌浅底 `color.main.subtle` | `#E6FBF4` | 成功标签背景、选中行底色 |
| 强调色 `color.sub` | `#FF5E13` | badge、次级 CTA、收集类卡片 |
| 强调浅底 `color.sub.subtle` | `#FFF0EA` | 警告/必填标签背景 |

### 8.2 背景色

| 角色 | 色值 | Pencil 用途 |
|------|------|------------|
| 页面背景 `color.bg.page` | `#F6F6F6` | 页面大背景 fill |
| 容器白底 `color.bg.container` | `#FFFFFF` | 卡片/面板 fill |
| 极浅底色 `color.bg.subtle` | `#F0F0F0` | 可选/禁用态背景 |

### 8.3 文本色

| 角色 | 色值 | Pencil 用途 |
|------|------|------------|
| 主文本 `color.font1` | `#333333` | 标题、核心正文 fill |
| 次文本 `color.font2` | `#666666` | 副标题、辅助说明 fill |
| 三级文本 `color.font3` | `#909090` | 占位符、时间戳、说明 fill |

### 8.4 边框色

| 角色 | 色值 | Pencil 用途 |
|------|------|------------|
| 默认 `border.default` | `#E0E0E0` | stroke fill |
| 轻量 `border.light` | `#EBEBEB` | 分隔线 fill |
| 聚焦 `border.focus` | `#0ED398` | 输入框 focus stroke |

### 8.5 状态色

| 状态 | 色值 | 用途 |
|------|------|------|
| 成功 `state.success` | `#0ED398` | 正向状态文字/图标 |
| 警告 `state.warning` | `#FF5E13` | 警告文字 |
| 失败 `state.error` | `#D63A49` | 错误文字 |
| 信息 `state.info` | `#3B82F6` | 信息类文字 |

### 8.6 圆角规范（严格三档）

| Token | 值 | Pencil `cornerRadius` | 适用场景 |
|-------|-----|---------------------|---------|
| `radius.small` | `4px` | `4` | 按钮、输入框、标签、小型控件 |
| `radius.regular` | `6px` | `6` | 卡片、面板、弹窗 |
| `radius.full` | `9999px` | `9999` | pill 标签、头像、胶囊按钮 |

> ⚠️ 不使用 8px/12px/20px/24px 等规范外圆角。

### 8.7 字阶规范

| 层级 | 字号 | Pencil `fontWeight` | 用途 |
|------|------|---------------------|------|
| T1 Numbers | 24px | `"bold"` | 金额、关键数字 |
| T2 Headline | 22px | `"bold"` | 大标题、Banner |
| T3 NavbarTitle | 17px | `"normal"` | 导航标题 |
| T4 Headline | 16px | `"normal"` | 模块标题 |
| T5 Body | 13px | `"normal"` | 正文、表格文字（默认） |
| T6 Caption | 10px | `"normal"` | 时间戳、辅助说明 |

> Pencil 不支持 `600/500` 字重，标题用 `"bold"` + 较小字号区分层级。

### 8.8 字体

```
fontFamily: "Inter"
中文字体族: "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif
```

### 8.9 设计风格关键词

- 企业级中后台 + 轻科技感 + 高信息效率 + 审慎品牌表达
- 专业 Professional / 清晰 Clear / 稳定 Reliable / 现代 Modern / 高效 Efficient
- **不做营销页、不做过度花哨、不用夸张渐变、不过度圆润卡通**
- 以 v2 样稿方向为视觉基线
- 页面使用中等偏宽松的企业级信息密度

### 8.10 状态标签

| 类型 | 背景 fill | 文字 fill | 圆角 |
|------|----------|----------|------|
| 成功 | `#E6FBF4` | `#0ED398` | `4` 或 `9999` |
| 警告 | `#FFF0EA` | `#FF5E13` | `4` 或 `9999` |
| 失败 | `#FFF5F5` | `#D63A49` | `4` 或 `9999` |
| 信息 | `#DBEAFE` | `#3B82F6` | `4` 或 `9999` |
| 默认 | `#F6F6F6` | `#909090` | `4` 或 `9999` |

---

## 9. .pen 文件设计检查清单（完整版）

创建/编辑 .pen 文件后，必须检查：

### Schema 检查（必须通过，否则文件打不开）
- [ ] 顶层有 `"version": "2.11"`
- [ ] 每个节点有唯一 `id`
- [ ] 文字节点用 `"content"`
- [ ] 颜色用 `"fill"`
- [ ] 边框用 `"stroke": { "thickness", "fill" }`
- [ ] 圆角用 `"cornerRadius"`
- [ ] 字重用 `"bold"` / `"normal"`
- [ ] 有 `"fontFamily"`
- [ ] `padding` 用单值数字
- [ ] 没有 `"layout": "horizontal"`

### 设计规范检查（遵循 DESIGN.md）
- [ ] 颜色严格使用 DESIGN.md 定义的 token 值，不引入新色
- [ ] 圆角仅使用 4 / 6 / 9999 三档
- [ ] 字号使用 T1-T6 字阶体系
- [ ] 品牌绿 `#0ED398` 仅用于主交互和成功状态
- [ ] 橙色 `#FF5E13` 仅用于次级强调和警告
- [ ] 页面背景使用 `#F6F6F6`
- [ ] 卡片白底使用 `#FFFFFF`
- [ ] 状态标签使用浅底 + 深色字方案
