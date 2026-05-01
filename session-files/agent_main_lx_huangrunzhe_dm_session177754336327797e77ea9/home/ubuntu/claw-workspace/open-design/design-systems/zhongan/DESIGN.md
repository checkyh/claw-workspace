# Design System Inspired by Zhongan

> Category: Internal Enterprise & SaaS
> Enterprise internal product. Light-tech, high-density data, restrained brand green accent.

## 1. Visual Theme & Atmosphere

众安内部产品设计系统是一套面向企业级中后台、运营平台、管理台和数据看板的设计语言。整体气质是：**干净骨架 + 品牌绿关键交互 + 企业级克制现代感**。

视觉第一印象不是营销页，也不是花哨展示型产品。页面以浅灰底（`#F6F6F6`）铺开，白色卡片承载内容，品牌绿（`#0ED398`）只在关键交互处出现——主按钮、选中态、关键操作入口。橙色（`#FF5E13`）仅用于次级 CTA、特殊标记和 badge。整体信息密度偏高但有呼吸感，克制而不拥挤，稳定而不沉闷。

这是给内部专业人员用的工具，不是给消费者看的官网。设计系统服务于效率、可维护性和长期一致性，而非视觉惊艳。

**Key Characteristics:**
- 浅灰底 `#F6F6F6` + 白卡片 `#FFFFFF` 为主骨架，不做高饱和色铺面
- 品牌绿 `#0ED398` 为唯一主交互色，用于主按钮、选中态、关键操作
- 橙色 `#FF5E13` 为次级强调色，仅用于 badge、特殊标记、次级 CTA
- 字号正文 13px，信息密度偏高但留白明确
- 三档圆角（4px / 6px / 9999px）严格统一
- 字体族：`'PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif`
- 以 v2 列表页样稿为视觉基准

## 2. Color Palette & Roles

### Brand & Accent
- **Brand Green — Token** (`#0ED398`): `--color.main`. The only primary brand color. Used for primary buttons, selected states, key interactions.
- **Brand Green — Hover** (`#0BBF87`): `--color.main.hover`. Hover state for brand green elements.
- **Brand Green — Active** (`#09A874`): `--color.main.active`. Active/pressed state.
- **Brand Green — Subtle** (`#E6FBF4`): `--color.main.subtle`. Light green background for selected rows, highlighted areas.
- **Sub Orange** (`#FF5E13`): `--color.sub`. Secondary accent — badges, special markers, secondary CTAs.
- **Sub Orange — Subtle** (`#FFF0EA`): `--color.sub.subtle`. Light orange background for warning tags.

### Background & Surface
- **Page BG** (`#F6F6F6`): `--color.bg.page`. Page background — the structural light grey canvas.
- **Container** (`#FFFFFF`): `--color.bg.container`. Card and panel surfaces.
- **Subtle** (`#F0F0F0`): `--color.bg.subtle`. Ultra-light background for subtle sections.

### Text
- **Font 1 / Primary** (`#333333`): `--color.font1`. Headings, core titles, primary content.
- **Font 2 / Secondary** (`#666666`): `--color.font2`. Subtitles, descriptions, secondary text.
- **Font 3 / Muted** (`#909090`): `--color.font3`. Placeholders, disabled states, captions, timestamps.

### Border
- **Border Default** (`#E0E0E0`): `--border.default`. Standard component borders.
- **Border Light** (`#EBEBEB`): `--border.light`. Subtle dividers, table lines.
- **Border Focus** (`#0ED398`): `--border.focus`. Focus ring color for inputs.

### Semantic
- **Success** (`#0ED398`): `--state.success`. Same as brand green.
- **Warning** (`#FF5E13`): `--state.warning`. Same as sub orange.
- **Error** (`#D63A49`): `--state.error`. Error/danger states.
- **Info** (`#3B82F6`): `--state.info`. Informational states.

### Dark Mode
Not currently targeted. The system is designed light-mode-first for internal enterprise environments.

## 3. Typography Rules

### Font Family
```
'PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif
```

Numbers/amounts should use tabular figures where available.

### Hierarchy

| Role | Size | Weight | Line Height | Notes |
|------|------|--------|-------------|-------|
| T1 — Numbers | 24px | Bold 700 | — | Key figures, amounts, totals (numbers only) |
| T2 — Special Headline | 22px | SemiBold 600 | — | Banner titles, amount displays |
| T3 — Navbar Title | 17px | Medium 500 | — | Navigation bar labels |
| T4 — Headline | 16px | Medium 500 | — | Page-level headings, module titles |
| T5 — Body | 13px | Regular 400 | — | Default body text, table content |
| T6 — Caption | 10px | Regular 400 | — | Supplementary notes, timestamps, labels |

### Weight Definition
- `700` — Bold: numeric display only
- `600` — SemiBold: section headings, large titles
- `500` — Medium: navigation, labels, headings
- `400` — Regular: body, descriptions, captions

### Principles
- **Numbers: T1 (24px Bold)** for amounts and totals — the primary data callout size
- **Body: T5 (13px Regular)** as default for information density in enterprise tables
- **T6 (10px Caption)** for auxiliary text only — never for core information
- **Tabular figures** preferred for aligned numeric columns

## 4. Component Stylings

### Buttons

**Primary Button**
- Background: `#0ED398`
- Text: `#FFFFFF`, weight 500
- Radius: `4px` (standard) or `9999px` (pill/capsule)
- No heavy shadow
- Hover: `#0BBF87`

**Secondary Button**
- Background: `#FFFFFF`
- Border: `1px solid #E0E0E0`
- Text: `#333333` / `#666666`
- Radius: `4px`
- Hover: `#F0F0F0` or `#E6FBF4` background

**Sub-accent Button**
- Background: `#FF5E13` (secondary CTA only — not for primary actions)
- Text: `#FFFFFF`
- Radius: `4px`
- Use: special emphasis badges, not default primary

**Danger Button**
- Danger operations use `#D63A49`, not brand green

**Rules:**
- One primary button per action zone
- Danger operations must not use brand green

### Cards
- Background: `#FFFFFF`
- Radius: `6px` (`radius.regular`)
- Shadow: light (`0 2px 8px rgba(0,0,0,0.06)`) — subtle, not heavy
- Padding: consistent internal spacing
- Group modules by structure, not decoration

### Inputs
- Background: `#FFFFFF`
- Border: `1px solid #E0E0E0`
- Radius: `4px`
- Focus: `1px solid #0ED398` (brand green ring)
- Placeholder text: `#909090`

### Tables
- Header: `#F6F6F6` background, `#666666` text
- Dividers: `#EBEBEB` (light border)
- Row hover: very subtle grey tint
- Selected row: `#E6FBF4` (brand green subtle)
- Status column: unified label system
- Numbers: right-aligned; text: left-aligned
- Inline actions: keep minimal

### Status Tags
Unified light-background + dark-text scheme. Radius: `4px` or `9999px` (pill):

| Status | Background | Text |
|--------|-----------|------|
| Success | `#E6FBF4` | `#0ED398` |
| Warning | `#FFF0EA` | `#FF5E13` |
| Error | `#FDECED` (light red) | `#D63A49` |
| Info | `#EBF5FF` (light blue) | `#3B82F6` |
| Default | `#F6F6F6` | `#909090` |

### Navigation
- Left sidebar + top toolbar + main content area (recommended default)
- Nav background: `#FFFFFF` or slightly off-white
- Active item: brand green text + left border accent or background tint
- Page title: T4 (16px Medium)
- Section titles: T5 (13px Medium)

## 5. Layout Principles

### Page Structure
Recommended enterprise layout:
1. Page title + description (T4, 16px Medium)
2. Light overview / KPI cards (if needed)
3. Filter bar
4. Toolbar
5. Main content (table, cards, form, detail)
6. Pagination

### Spacing System
Base unit: 8px. Common stops: `4 / 8 / 12 / 16 / 24 / 32 / 48`.

### Density
**Medium-relaxed enterprise density:**
- Not traditional cramped admin console
- Not overly sparse marketing layout
- Clear breathing room, business efficiency first

### Responsive
Internal products primarily targeted at desktop. Mobile is secondary but should remain functional.

| Breakpoint | Behavior |
|------------|----------|
| Desktop | Full layout, sidebar visible |
| Tablet | Sidebar collapses or simplifies |
| Mobile | Single column, hamburger nav |

## 6. Depth & Elevation

| Level | Treatment | Use |
|-------|-----------|-----|
| Flat (0) | No shadow | Default — page background `#F6F6F6` |
| Surface (1) | White card `+ 0 2px 8px rgba(0,0,0,0.06)` | Cards, panels |
| Elevated (2) | `0 4px 16px rgba(0,0,0,0.10)` | Popovers, dropdowns, modals |

**Shadow Philosophy**: Light and restrained. Shadows are structural separators, not decorative. Heavy shadows are prohibited.

## 7. Do's and Don'ts

### Do
- ✅ Use `#F6F6F6` as page background — clean, neutral canvas
- ✅ Use brand green `#0ED398` for primary buttons, selected states, key interactive emphasis
- ✅ Use 3-tier radius system strictly: 4px / 6px / 9999px
- ✅ Use T5 (13px Regular) as default body size for data-dense tables
- ✅ Use T1 (24px Bold) for key numeric figures — amounts, totals, KPI
- ✅ Use light shadows on white cards for depth — `0 2px 8px rgba(0,0,0,0.06)`
- ✅ Use status tag system with light-background + dark-text (4px radius or pill)
- ✅ Use left sidebar + top toolbar + content area as standard page structure
- ✅ Keep the overall feel: professional, modern, restrained, long-term maintainable

### Don't
- ❌ Don't use high-saturation green backgrounds on large areas — accent only
- ❌ Don't use strong marketing gradients as hero visuals
- ❌ Don't use non-standard radius values (e.g. 20px, 24px — prohibited)
- ❌ Don't make pages look like generic template admin dashboards
- ❌ Don't pile heavy shadows
- ❌ Don't use brand green for danger/destructive actions
- ❌ Don't use orange `#FF5E13` as a primary button color — it's secondary accent only
- ❌ Don't use pure black `#000000` for body text — `#333333` is the darkest

## 8. Responsive Behavior

Internal products primarily designed for desktop. Responsive is secondary but must not break core workflows.

| Breakpoint | Key Changes |
|------------|-------------|
| Desktop (≥1024px) | Full layout, sidebar visible |
| Tablet (768–1024px) | Sidebar collapses, content adapts |
| Mobile (<768px) | Single column, hamburger menu, simplified table |

### Type at Mobile
- Body sizes: do not shrink below 13px
- Caption: 10px remains unchanged

## 9. Agent Prompt Guide

### Quick Color Reference
- Brand green: `#0ED398`
- Brand green subtle: `#E6FBF4`
- Sub orange: `#FF5E13`
- Page bg: `#F6F6F6`
- Container: `#FFFFFF`
- Font1 (title): `#333333`
- Font2 (secondary): `#666666`
- Font3 (muted): `#909090`
- Border: `#E0E0E0`
- Focus: `#0ED398`

### Typography Quick Ref
- Numeric display (T1): `24px Bold`, numbers only
- Special headline (T2): `22px SemiBold`
- Navbar title (T3): `17px Medium`
- Page heading (T4): `16px Medium`
- Body (T5): `13px Regular`
- Caption (T6): `10px Regular`
- Font family: `'PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif`

### Component One-Liners
- Primary button: `background: #0ED398; color: #FFF; border-radius: 4px; padding: 8px 16px; font-weight: 500;`
- Secondary button: `background: #FFF; border: 1px solid #E0E0E0; color: #333333; border-radius: 4px;`
- Card: `background: #FFF; border-radius: 6px; box-shadow: 0 2px 8px rgba(0,0,0,0.06);`
- Input: `background: #FFF; border: 1px solid #E0E0E0; border-radius: 4px; focus: border-color: #0ED398;`
- Table header: `background: #F6F6F6; color: #666666; font-size: 13px;`
- Status tag (success): `background: #E6FBF4; color: #0ED398; border-radius: 4px; padding: 2px 8px;`
- Status tag (warning): `background: #FFF0EA; color: #FF5E13; border-radius: 4px; padding: 2px 8px;`
- Status tag (error): `background: #FDECED; color: #D63A49; border-radius: 4px; padding: 2px 8px;`

### Iteration Guide
1. Start from the page skeleton — page bg (`#F6F6F6`) then white container cards
2. Brand green is the only primary accent — use it for one thing per screen maximum
3. Orange is secondary accent only — badges and secondary markers
4. Radius: 4px for inputs/tags, 6px for cards, 9999px for pills/avatars
5. Body text at 13px Regular — density is a feature, not a bug
6. Numbers at 24px Bold for KPI/totals — make them scannable
7. Never gradient a primary button — solid `#0ED398` only
8. Shadow stays light: `0 2px 8px rgba(0,0,0,0.06)` — never heavy
