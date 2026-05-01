# 工单方案 Agent 设计方案

> 版本：v1.1 | 日期：2026-04-30
> 设计系统：众安内部产品设计系统（`open-design/design-systems/zhongan/DESIGN.md`）

---

## 0. 背景

### 0.1 业务场景

保险退保业务中，客服人员需要在工单处理台上处理大量退保工单。每个工单的方案内容差异极大——取决于客户情绪、保单条款、销售环节是否存在误导、是否涉及投诉升级等多重因素。当前工单处理台仅提供固定 SOP 步骤和原始信息展示，方案生成依赖人工经验判断，存在以下问题：

- **方案质量参差不齐**：新人不知道怎么出方案，老员工凭经验操作缺乏一致性
- **信息分散**：工单字段、操作历史、航海图数据、客户画像各自独立，需人工综合判断
- **金额计算复杂**：一个工单关联多个保单，每张保单的退保额度受多层条件约束，且部分条件尚未确定时金额是一个区间而非定值
- **条件依赖未被管理**：销售误导认定、特批审批等前置条件未解决时，方案无法推进，但当前系统没有"条件推动"的机制

### 0.2 目标

设计一个方案生成 Agent，能够：

1. 自动从工单上下文中提取关键决策信息
2. 检索业务文档（SOP、条款、判例、话术）作为方案依据
3. 在信息不完全的情况下，生成**可执行、可收敛**的方案
4. 输出结构化的方案卡片、步骤序列和实体明细，供操作员确认后执行

### 0.3 设计原则

| 原则 | 说明 |
|------|------|
| **Copilot 优先** | Agent 生成方案作为建议，操作员审核确认后执行，逐步过渡到低风险场景的自动执行 |
| **确定性计算不碰 LLM** | 金额计算由规则引擎完成，Agent 只消费计算结果并解释 |
| **合规硬约束不可绕过** | `is_hard_constraint=true` 的规则在任何输出中不可被选项绕过 |
| **判例仅供参考** | 历史判例在输出中标注"参考"，与"依据条款"严格区分 |
| **方案可收敛** | 初始方案可能基于部分确定信息，随条件逐步解决而收敛为最终方案 |
| **视觉统一** | 所有输出组件严格遵循众安设计系统，品牌绿 `#0ED398` 为唯一主交互色 |

---

## 1. 执行逻辑：五阶段管线

```
┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
│  1.感知  │ →  │  2.检索  │ →  │  3.判断  │ →  │  4.编排  │ →  │  5.输出  │
│ Perceive │    │ Retrieve │    │ Assess   │    │ Compose │    │ Render  │
└─────────┘    └─────────┘    └─────────┘    └─────────┘    └─────────┘
```

### 1.1 Stage 1：感知（Perceive）

从工单原始数据中提取结构化上下文。不是把所有字段丢给 LLM，而是按业务语义分桶提取：

```json
{
  "identity": {
    "ticket_id": "65578",
    "type": "退保",
    "urgency": "紧急",
    "timeout": "未超时"
  },

  "entities": [
    {
      "entity_id": "IH1100416194546078",
      "type": "保单",
      "attributes": {
        "product": "健康险",
        "status": "有效",
        "payment_years": 3,
        "cash_value": 7560,
        "premium_paid": 10200
      },
      "pending_conditions": [
        {
          "condition": "sales_misleading_confirmed",
          "status": "pending",
          "source": "质检组",
          "impact_on_output": "ceiling +2640"
        },
        {
          "condition": "special_approval",
          "status": "not_requested",
          "source": "组长审批",
          "impact_on_output": "ceiling +1000"
        }
      ]
    },
    {
      "entity_id": "PA2024032100001",
      "type": "保单",
      "attributes": {
        "product": "意外险",
        "cash_value": 2850,
        "pending_claim": 200
      },
      "pending_conditions": []
    }
  ],

  "history": {
    "actions": [
      { "time": "2026-04-25 09:23", "operator": "客服张敏", "action": "客户首次进线，情绪激动，要求全额退保", "type": "情绪" },
      { "time": "2026-04-25 10:30", "operator": "客服张敏", "action": "转办至质检组核查销售录音", "type": "转办" },
      { "time": "2026-04-25 14:10", "operator": "质检李敏", "action": "调取双录录音，发现销售话术存在模糊表述", "type": "分析" },
      { "time": "2026-04-26 10:05", "operator": "工单处理员王强", "action": "尝试联系客户未果，发送短信告知处理进度", "type": "沟通" },
      { "time": "2026-04-26 15:20", "operator": "王强", "action": "转办至健康险满期退保工单组进一步处理", "type": "转办" }
    ],
    "current_handler": "健康险满期退保工单组",
    "key_findings": [
      "双录录音发现销售话术模糊",
      "客户情绪激动，催办4次"
    ]
  },

  "customer": {
    "posture": "强势",
    "tags": ["不挽留", "健康险 VIP"],
    "risk_level": "C3"
  }
}
```

**执行规则：**

- 字段映射是确定的（工单字段 → Context Object），不走 LLM
- `pending_conditions` 和 `key_findings` 需要语义理解，由 LLM 从操作历史中提取
- 输出是一个确定性的 JSON，不是自然语言

---

### 1.2 Stage 2：检索（Retrieve）

不是一轮 RAG，而是**分类路由 + 分层检索**：

```
执行逻辑：

1. 路由判断
   Context.identity.type → 确定主文档类（退保/续保/理赔...）
   Context.entities[].attributes → 确定适用产品条款
   Context.customer.tags → 确定是否命中特殊人群规则

2. 分层检索
   ├── 必检层：必须查的（流程类 + 条款类）—— 不依赖语义，按 type + product 直接命中
   ├── 条件层：根据 pending_conditions 查的 —— 语义检索"该条件成立时的处理规则"
   └── 补充层：根据 key_findings 查的 —— 语义检索"相似判例"

3. 裁剪
   按相关性排序 → 截断到 token 预算内
   但必检层结果不可裁剪
```

**输出：带标注的文档片段集合**

```json
{
  "retrieved": [
    {
      "category": "process",
      "doc_id": "SOP-003",
      "relevance": "required",
      "content": "有损退保标准流程：1.确认退保意愿 2.计算现金价值 3.评估误导/投诉条件 4.提出方案 5.确认金额 6.提交"
    },
    {
      "category": "rule",
      "doc_id": "TERM-IH-012",
      "relevance": "required",
      "content": "健康险产品IH系列退保规则：犹豫期外退保金额=现金价值-未结理赔-保单贷款"
    },
    {
      "category": "rule",
      "doc_id": "RULE-误导-001",
      "relevance": "conditional",
      "trigger": "sales_misleading_confirmed",
      "is_hard_constraint": false,
      "content": "销售误导认定成立时，退保上限可提升至所缴保费金额，需质检组出具认定报告"
    },
    {
      "category": "rule",
      "doc_id": "RULE-CAP-001",
      "relevance": "required",
      "is_hard_constraint": true,
      "content": "任何情况下退保金额不得超过所缴保费总额"
    },
    {
      "category": "precedent",
      "doc_id": "CASE-2026-0142",
      "relevance": "supplementary",
      "similarity": 0.92,
      "content": "工单65432：销售误导成立+健康险VIP客户，走有损退保+补偿，最终按所缴保费80%结案，客户接受"
    },
    {
      "category": "script",
      "doc_id": "SCRIPT-INIT-003",
      "relevance": "on_demand",
      "stage": "initial_consultation",
      "customer_posture": "强势",
      "content": "XX女士您好，关于您的退保申请，我们已经核查了相关环节的记录，目前为您申请的退保金额为..."
    }
  ]
}
```

---

### 1.3 Stage 3：判断（Assess）

核心阶段，回答三个问题：

**Q1: 当前确定度如何？**

看 `pending_conditions` 中有多少是 pending 状态：

- `fully_determined`：所有实体额度确定，可直接出方案
- `partially_determined`：部分实体有待决条件，方案有分支
- `undetermined`：关键条件均未确定，需先推条件

**Q2: 方案空间是什么？**

根据 `pending_conditions` 的不同组合，枚举可能的方案分支：

```json
{
  "determination_level": "partially_determined",
  "determined_ratio": "1/2 entities fully determined",

  "branches": [
    {
      "id": "branch_A",
      "label": "误导成立 + 特批通过",
      "conditions": { "sales_misleading": true, "special_approval": true },
      "outcome": { "floor": 10410, "ceiling": 14050, "steps": 4 },
      "probability": "medium",
      "prerequisites": ["质检组出具认定", "组长审批"]
    },
    {
      "id": "branch_B",
      "label": "误导成立 + 无特批",
      "conditions": { "sales_misleading": true, "special_approval": false },
      "outcome": { "floor": 10410, "ceiling": 13050, "steps": 3 },
      "probability": "high",
      "prerequisites": ["质检组出具认定"]
    },
    {
      "id": "branch_C",
      "label": "误导不成立（保底）",
      "conditions": { "sales_misleading": false },
      "outcome": { "floor": 10410, "ceiling": 10410, "steps": 2 },
      "probability": "low"
    }
  ],

  "recommended_branch": "branch_B",
  "recommendation_reason": "误导线索明确（双录异常），特批非必要可后续追加，先推认定快速收敛"
}
```

**Q3: 推荐哪条路径？**

结合客户画像 + 历史判例接受率 + 合规风险，输出推荐路径及理由。

**判断抽象为决策树：**

```
                    当前状态
                       │
            ┌──────────┼──────────┐
            │          │          │
        全确定      部分确定     未确定
            │          │          │
        直接出方案   枚举分支    先推条件
            │          │          │
            │     ┌────┼────┐    │
            │   分支A 分支B 分支C  │
            │     │     │     │   │
            │   推荐? 推荐?  ...  │
            │     │                │
            ↓     ↓                ↓
         方案空间收敛
```

---

### 1.4 Stage 4：编排（Compose）

拿 Assessment 的推荐分支，展开为有步骤、有条件、有回退的执行计划。

**编排规则：**

1. **步骤生成**：每个步骤对应一个明确的 action（外呼/查询/提交/转办），步骤间可以是顺序/条件分支/并行
2. **条件门控**：某些步骤执行前需要条件满足，条件未满足时步骤标记为 `blocked` 并显示等待原因
3. **回退路径**：每个步骤都有 fallback（客户拒绝怎么办、条件不成立怎么办），fallback 指向另一个分支
4. **动态性**：不是一次性编完所有步骤，已确定的步骤标记 `executable`，待决的标记 `pending_on_condition`

```json
{
  "plan": {
    "base_branch": "branch_B",
    "steps": [
      {
        "order": 1,
        "action": "push_condition",
        "target": "质检组",
        "objective": "推动销售误导认定",
        "status": "executable",
        "expected_outcome": "48h内出具认定结论",
        "fallback": { "if_timeout": "按保底方案先联系客户" }
      },
      {
        "order": 2,
        "action": "call_customer",
        "objective": "告知保底金额，管理预期",
        "status": "executable",
        "script_key": "SCRIPT-INIT-003",
        "fallback": { "if_refuse": "短信告知+标记待二次跟进" }
      },
      {
        "order": 3,
        "action": "propose_plan",
        "objective": "根据认定结果提出最终方案",
        "status": "pending_on_condition",
        "condition": "质检认定出具",
        "branch_map": {
          "confirmed": "按分支B出方案，金额¥10,410~¥13,050",
          "denied": "按分支C出方案，金额¥10,410"
        }
      },
      {
        "order": 4,
        "action": "confirm_and_submit",
        "objective": "确认金额并完成退保",
        "status": "blocked",
        "blocked_by": "step_3"
      }
    ]
  }
}
```

---

### 1.5 Stage 5：输出（Render）

将编排结果翻译为前端组件可消费的结构。详见第 3 部分。

---

### 1.6 阶段与管线的关系总结

| 阶段 | 输入 | 核心动作 | 输出 |
|------|------|----------|------|
| 1.感知 | 工单原始数据 | 字段映射 + LLM 提取关键发现 | Context Object |
| 2.检索 | Context Object + 知识库 | 分类路由 + 分层检索 | 文档片段集合 |
| 3.判断 | Context + 检索结果 | 确定度评估 + 分支枚举 + 推荐 | Assessment（决策树） |
| 4.编排 | Assessment | 步骤生成 + 条件门控 + 回退设计 | 执行计划 |
| 5.输出 | 执行计划 | 结构化映射为 UI 数据 | PlanCard + StepSequence + EntityBreakdown |

---

## 2. 文档分类：四大类 + 元数据规范

### 2.1 总览

```
📚 知识库分类体系
│
├── 📋 流程类（Process）    —— 定义"该怎么做"，是步骤的来源
├── 📑 规则类（Rule）       —— 定义"能退多少/能不能做"，是约束的来源
├── 📊 判例类（Precedent）  —— 定义"以前怎么做的"，是参考的来源
└── 💬 话术类（Script）     —— 定义"怎么说"，是沟通的来源
```

---

### 2.2 流程类（Process）

**定义"该怎么做"，是步骤的来源。**

```
├── 子类
│   ├── 标准 SOP        → 退保标准流程、投诉升级流程
│   ├── 特殊通道        → 绿色通道、特批流程
│   └── 变体流程        → 节假日/高峰期变体
│
├── 元数据
│   { type, applicable_ticket_type, applicable_product, version, effective_date }
│
└── 特征
    步骤明确，前后顺序固定
    检索方式：type + applicable_ticket_type 直接命中
    不可被语义相似度裁剪
```

---

### 2.3 规则类（Rule）

**定义"能退多少/能不能做"，是约束的来源。**

```
├── 子类
│   ├── 产品条款        → 犹豫期规则、现金价值公式、手续费
│   ├── 条件规则        → 误导成立时的额度调整规则、投诉成立时的补偿规则
│   └── 合规红线        → 法定上限、监管时限、不可逾越
│
├── 元数据
│   { type, product_code, condition_trigger, priority, is_hard_constraint }
│
└── 特征
    逻辑确定，可形式化为 if-then
    检索方式：product_code + condition_trigger 匹配
    ⭐ is_hard_constraint=true 的规则不可被 Agent 绕过，在输出中不可被选项绕过
    不可被语义相似度裁剪
```

---

### 2.4 判例类（Precedent）

**定义"以前怎么做的"，是参考的来源。**

```
├── 子类
│   ├── 成功判例        → 客户接受、顺利结案
│   ├── 失败判例        → 客户投诉升级、方案被拒
│   └── 异常判例        → 舆情、监管介入
│
├── 元数据
│   { similarity_key: [ticket_type, entity_type, condition_set],
│     outcome, acceptance_rate, operator_id }
│
└── 特征
    语义检索，按相似度排序
    仅供参考不作为依据
    ⭐ Agent 输出必须标注"参考判例"vs"依据条款"
```

---

### 2.5 话术类（Script）

**定义"怎么说"，是沟通的来源。**

```
├── 子类
│   ├── 阶段话术        → 首访/方案说明/金额协商/结案
│   ├── 情绪话术        → 安抚/降温/共情
│   └── 应对话术        → 客户常见抗拒点的回应
│
├── 元数据
│   { stage, customer_posture, trigger_scenario }
│
└── 特征
    按 stage + posture 组合命中
    Agent 选用但不强制，操作员可编辑
    可被裁剪（优先级最低）
```

---

### 2.6 四类文档在管线中的流转

| 管线阶段 | 流程类 | 规则类 | 判例类 | 话术类 |
|---------|--------|--------|--------|--------|
| 1.感知 | — | — | — | — |
| 2.检索 | 必检 | 必检/条件检 | 补检 | 按需 |
| 3.判断 | 定义路径 | 定义约束 | 参考决策 | — |
| 4.编排 | 定义步骤 | 门控条件 | — | 填充脚本 |
| 5.输出 | → 步骤序列 | → 实体明细 | → 方案卡片(选项标注) | → 步骤卡片(话术字段) |

---

## 3. 输出约束设计

> 以下所有组件规格、颜色、圆角、字号、阴影均严格遵循众安设计系统。
> 色彩主令牌：品牌绿 `#0ED398` / 页面底 `#F6F6F6` / 容器 `#FFFFFF` / 次强调 `#FF5E13`
> 圆角令牌：`4px`（输入/标签）/ `6px`（卡片）/ `9999px`（pill/badge/头像）
> 字号令牌：T1 `24px Bold` / T2 `22px SemiBold` / T4 `16px Medium` / T5 `13px Regular` / T6 `10px Regular`
> 阴影令牌：Surface `0 2px 8px rgba(0,0,0,0.06)` / Elevated `0 4px 16px rgba(0,0,0,0.10)`

### 3.1 输出三层结构

```
方案输出 = 方案卡片 + 步骤序列 + 实体明细

┌─────────────────────────────────────────────┐
│  📋 方案卡片（PlanCard）                      │
│  一眼看到全局：什么路径、什么范围、什么状态     │
│─────────────────────────────────────────────│
│  📝 步骤序列（StepSequence）                  │
│  可执行的步骤列表，每步有状态和选项             │
│─────────────────────────────────────────────│
│  📊 实体明细（EntityBreakdown）               │
│  每个关联实体（保单）的额度计算和条件           │
└─────────────────────────────────────────────┘
```

---

### 3.2 方案卡片（PlanCard）

用户看到的第一个区块，决定方案的整体认知。

#### 数据结构

```typescript
interface PlanCard {
  // 方案标识
  plan_id: string
  plan_label: string           // "有损退保（销售误导待认定）"
  branch_id: string            // 对应 Assessment 中的分支
  confidence: 'high' | 'medium' | 'low'

  // 核心摘要
  summary: string              // 一句话说明方案核心
  determination: 'fully_determined' | 'partially_determined' | 'undetermined'

  // 金额概览（工单级汇总）
  amount_overview: {
    floor: number              // 保底金额
    ceiling: number | null     // 上限（null = 无上限或未确定）
    hard_cap: number           // 合规红线
    display_range: string      // "¥10,410 ~ ¥14,050"
  }

  // 条件状态
  pending_conditions: {
    total: number
    resolved: number
    items: PendingConditionItem[]
  }

  // 方案选项 —— 核心交互点
  options: PlanOption[]
}

interface PendingConditionItem {
  condition: string            // "销售误导认定"
  status: 'pending' | 'in_progress' | 'resolved' | 'not_requested'
  source: string               // "质检组"
  impact: string               // "认定成立 → 上限+¥2,640"
}

interface PlanOption {
  option_id: string
  label: string                // "先推认定再出方案"
  description: string          // "等认定后一次性给方案"
  impact: string               // "认定后可追加金额，客户需二次确认"
  branch_target: string        // 选中后走哪个分支
  recommended: boolean         // Agent 是否推荐
  risk_level: 'low' | 'medium' | 'high'
  risk_detail?: string         // 风险说明
}
```

#### 组件规格

| 属性 | 值 | 令牌来源 |
|------|-----|---------|
| 容器背景 | `#FFFFFF` | `--color.bg.container` |
| 容器圆角 | `6px` | `radius.regular` |
| 容器阴影 | `0 2px 8px rgba(0,0,0,0.06)` | Surface elevation |
| 页面底色 | `#F6F6F6` | `--color.bg.page` |
| 方案标题字 | `16px / Medium 500 / #333333` | T4 + Font1 |
| 金额数字字 | `24px / Bold 700 / #0ED398` | T1 + Brand Green |
| 合规红线字 | `13px / Regular 400 / #D63A49` | T5 + Error |
| 待决条件标签 | `bg: #FFF0EA; color: #FF5E13; radius: 4px; padding: 2px 8px` | Warning tag |
| 已确定标签 | `bg: #E6FBF4; color: #0ED398; radius: 4px; padding: 2px 8px` | Success tag |
| 推荐标记 | `bg: #E6FBF4; color: #0ED398; radius: 9999px; padding: 2px 8px` | Success pill |
| 风险标记（高） | `bg: #FDECED; color: #D63A49; radius: 4px; padding: 2px 8px` | Error tag |
| 风险标记（中） | `bg: #FFF0EA; color: #FF5E13; radius: 4px; padding: 2px 8px` | Warning tag |
| 风险标记（低） | `bg: #E6FBF4; color: #0ED398; radius: 4px; padding: 2px 8px` | Success tag |
| 选项卡片边框 | `1px solid #E0E0E0` | `--border.default` |
| 选项卡片 hover | `border-color: #0ED398; bg: #E6FBF4` | Brand Green subtle |
| 主按钮 | `bg: #0ED398; color: #FFF; radius: 4px; weight: 500` | Primary button |
| 次按钮 | `bg: #FFF; border: 1px solid #E0E0E0; color: #333; radius: 4px` | Secondary button |
| 分隔线 | `1px solid #E0E0E0` | `--border.default` |

#### 渲染示例

```
┌──────────────────────────────────────────────────────┐
│  bg: #FFFFFF  radius: 6px  shadow: Surface           │
│                                                        │
│  有损退保（销售误导待认定）           置信度：中       │
│  T4 16px Medium #333               tag: Warning      │
│                                                        │
│  退保金额                                            │
│  ¥10,410 ~ ¥14,050          T1 24px Bold #0ED398    │
│  （合规上限：¥15,450）       T5 13px #D63A49         │
│                                                        │
│  待决条件：2/2 未确定                                  │
│  ┌────────────────────────────────────────────┐       │
│  │ ● 销售误导认定   ⏳待质检组出具  Warning tag│       │
│  │ ● 特批审批       🔒未发起       Warning tag│       │
│  └────────────────────────────────────────────┘       │
│                                                        │
│  ┌──────────────────────┐  ┌──────────────────────┐  │
│  │ ★ A. 先推认定再出方案  │  │ B. 按保底先联系客户    │  │
│  │ border: #0ED398       │  │ border: #E0E0E0       │  │
│  │ bg: #E6FBF4           │  │ bg: #FFFFFF           │  │
│  │                        │  │                        │  │
│  │ 等认定后一次性给方案    │  │ 先沟通保底金额        │  │
│  │ 周期：2-3天            │  │ 认定后追加            │  │
│  │ 风险：低  Success tag  │  │ 风险：中  Warning tag │  │
│  └──────────────────────┘  └──────────────────────┘  │
│                                                        │
│  [ 选择方案A ]                   [ 选择方案B ]         │
│   Primary btn                    Secondary btn        │
│   bg:#0ED398 #FFF               bg:#FFF #333        │
└──────────────────────────────────────────────────────┘
```

**设计要点：**

- `options` 是操作员的决策入口，Agent 推荐但不代替选择
- 每个 `option` 必须标注 `risk_level`，用对应语义色标签呈现
- `recommended: true` 的选项用品牌绿边框 + 浅绿底高亮，但不预选
- 合规红线（`hard_cap`）始终可见，用 Error 色标注，任何选项不可逾越
- 金额数字用 T1 `24px Bold` 品牌绿，一眼可扫

---

### 3.3 步骤序列（StepSequence）

选中方案后展开的步骤列表，每一步是一个可交互的步骤卡片。

#### 数据结构

```typescript
interface StepCard {
  order: number
  action_type: 'call' | 'query' | 'submit' | 'transfer' | 'wait_condition'
  title: string                // "推动销售误导认定"
  objective: string            // "获取质检组认定结论"

  // 状态
  status: 'executable' | 'pending_on_condition' | 'blocked' | 'completed' | 'skipped'
  blocked_by?: string          // 被哪一步阻塞
  condition_dep?: string       // 依赖的条件

  // 引导信息
  guide: string                // 操作指引（简短）
  script?: string              // 话术（如果是外呼类步骤）
  expected_outcome: string     // 预期结果

  // 实体关联
  affected_entities: string[]  // 这一步操作哪些保单/实体

  // 金额影响
  amount_impact?: {
    condition: string          // "误导成立"
    then: { floor: number, ceiling: number }
    else: { floor: number, ceiling: number }
  }

  // 选项 —— 步骤执行后的结果分支
  options: StepOption[]
}

interface StepOption {
  option_id: string
  label: string                // "客户接受" / "客户拒绝" / "联系不上"
  next_step: number | 'fallback_branch'
  amount_change?: { new_ceiling?: number, new_floor?: number }
}
```

#### 组件规格

| 属性 | 值 | 令牌来源 |
|------|-----|---------|
| 步骤卡片背景 | `#FFFFFF` | `--color.bg.container` |
| 步骤卡片圆角 | `6px` | `radius.regular` |
| 步骤卡片阴影 | `0 2px 8px rgba(0,0,0,0.06)` | Surface elevation |
| 步骤序号 | `24px 700` 数字 | T1 |
| 步骤序号圆 | `30px × 30px; bg: #0ED398; color: #FFF; radius: 9999px` | Brand Green pill |
| 步骤序号圆（已完成） | `bg: #E6FBF4; color: #0ED398` | Success subtle |
| 步骤序号圆（阻塞） | `bg: #F6F6F6; color: #909090` | Default muted |
| 步骤标题 | `16px / Medium 500 / #333333` | T4 + Font1 |
| 步骤指引文字 | `13px / Regular 400 / #666666` | T5 + Font2 |
| 话术区域 | `bg: #F6F6F6; radius: 6px; border: 1px solid #E0E0E0` | Subtle bg |
| 话术文字 | `13px / Regular 400 / #333333` | T5 + Font1 |
| 金额影响-正面 | `color: #0ED398` | Brand Green |
| 金额影响-负面 | `color: #D63A49` | Error |
| 步骤选项按钮 | `bg: #FFF; border: 1px solid #E0E0E0; color: #333; radius: 4px` | Secondary button |
| 步骤选项按钮 hover | `border-color: #0ED398; bg: #E6FBF4` | Brand Green subtle |
| 步骤选项按钮（已选） | `bg: #0ED398; color: #FFF; border: none` | Primary button |
| 条件等待提示 | `bg: #F6F6F6; color: #909090; border: 1px dashed #E0E0E0` | Muted + dashed |

#### 步骤状态视觉映射

| 状态 | 序号圆 | 卡片边框 | 说明文字色 |
|------|--------|---------|-----------|
| `executable` | `bg: #0ED398; color: #FFF` | `1px solid #E0E0E0` | `#333333` |
| `pending_on_condition` | `bg: #F6F6F6; color: #909090` | `1px dashed #E0E0E0` | `#909090` |
| `blocked` | `bg: #F6F6F6; color: #909090` | `1px solid #E0E0E0` | `#909090` |
| `completed` | `bg: #E6FBF4; color: #0ED398` ✓ | `1px solid #0ED398` | `#666666` |
| `skipped` | `bg: #F6F6F6; color: #909090` — | `1px solid #E0E0E0` | `#909090` |

#### 渲染示例

```
┌──────────────────────────────────────────────────┐
│  ① 推动销售误导认定                    可执行     │
│  [1] bg:#0ED398 #FFF  T4 16px Medium #333        │
│                                                    │
│  操作：联系质检组催办认定结论   T5 13px #666       │
│  预期：48h内出具认定           T5 13px #666       │
│                                                    │
│  金额影响：                                        │
│  认定成立 → 上限提升至 ¥13,050   #0ED398          │
│  认定不成立 → 维持保底 ¥10,410  #D63A49          │
│                                                    │
│  [ 已催办 ]  [ 认定成立 ]  [ 认定不成立 ]         │
│   Sec btn     Sec btn     Sec btn                 │
└──────────────────────────────────────────────────┘

┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐
│  ② 根据认定提出最终方案         🔒 等待条件       │
│  [2] bg:#F6F6F6 #909090  T4 #909090              │
│                                                    │
│  需等待：步骤①认定结果         #909090           │
│  border: 1px dashed #E0E0E0                       │
└ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘

┌──────────────────────────────────────────────────┐
│  ③ 外呼客户 — 告知保底金额             可执行     │
│  [3] bg:#0ED398 #FFF                              │
│                                                    │
│  ┌──────────────────────────────────────────┐     │
│  │  话术 bg:#F6F6F6 radius:6px              │     │
│  │  "梁女士您好，关于您的退保申请，          │     │
│  │   目前保底可退金额为¥10,410..."           │     │
│  └──────────────────────────────────────────┘     │
│                                                    │
│  涉及保单：A(IH110...) + B(PA2024...)  T5 #666   │
│                                                    │
│  [ 客户接受 ]  [ 客户协商 ]  [ 客户拒绝 ]        │
└──────────────────────────────────────────────────┘
```

**设计要点：**

- 步骤状态通过序号圆颜色 + 边框样式（实线/虚线）双重传达
- 已完成步骤用品牌绿浅底 + 实线绿边标记，视觉上"通过"
- 条件等待步骤用虚线边框 + 灰色内容，视觉上"不可操作"
- 每个步骤的 `amount_impact` 用品牌绿（正面）/ Error 红（负面）区分
- `options` 按钮默认为次按钮样式，选中后变主按钮
- 话术区域用页面底色 `#F6F6F6` 做浅底卡片，与步骤卡片主体区分
- `script`（话术）是建议值，操作员可编辑

---

### 3.4 实体明细（EntityBreakdown）

每个关联保单的额度计算拆解，可折叠。

#### 数据结构

```typescript
interface EntityCard {
  entity_id: string
  entity_type: string          // "保单"
  product_name: string

  // 额度
  base_amount: number          // 现金价值/基础退保金
  deductions: DeductionItem[]  // 扣减项
  additions: AdditionItem[]    // 加项（特批/补偿）

  final_range: {
    floor: number
    ceiling: number
    status: 'determined' | 'conditional'
  }

  // 条件链
  condition_chain: ConditionNode[]
}

interface DeductionItem {
  reason: string               // "未结理赔款"
  amount: number
  is_determined: boolean
}

interface AdditionItem {
  reason: string               // "销售误导补偿"
  amount: number
  condition: string            // 触发条件
  status: 'active' | 'pending' | 'not_triggered'
  requires_approval: {
    level: string              // "组长" / "经理" / "总监"
    status: 'approved' | 'pending' | 'not_requested'
  }
}

interface ConditionNode {
  condition: string
  if_true: { ceiling_change: number }
  if_false: { ceiling_change: number }
  status: 'determined' | 'pending'
  source: string               // "质检组"
}
```

#### 组件规格

| 属性 | 值 | 令牌来源 |
|------|-----|---------|
| 实体卡片背景 | `#FFFFFF` | `--color.bg.container` |
| 实体卡片圆角 | `6px` | `radius.regular` |
| 实体卡片阴影 | `0 2px 8px rgba(0,0,0,0.06)` | Surface elevation |
| 折叠标题栏 | `bg: #F6F6F6; padding: 12px 16px` | Page bg |
| 保单名称 | `13px / Medium 500 / #333333` | T5 Medium + Font1 |
| 产品标签 | `bg: #F6F6F6; color: #909090; radius: 4px; padding: 2px 8px` | Default tag |
| 金额数字 | `24px / Bold 700` | T1 |
| 基础退保金 | `#333333` | Font1 |
| 扣减项 | `#D63A49` | Error |
| 加项 | `#0ED398` | Brand Green |
| 待决加项 | `#FF5E13` | Sub Orange |
| 分隔线 | `1px solid #E0E0E0` | `--border.default` |
| 条件链-已确定 | `bg: #E6FBF4; color: #0ED398; radius: 4px` | Success tag |
| 条件链-待决 | `bg: #FFF0EA; color: #FF5E13; radius: 4px` | Warning tag |
| 条件链-未发起 | `bg: #F6F6F6; color: #909090; radius: 4px` | Default tag |
| 审批层级标签 | `bg: #EBF5FF; color: #3B82F6; radius: 4px` | Info tag |
| 最终范围（已确定） | `#0ED398` | Brand Green |
| 最终范围（条件性） | `#FF5E13` | Sub Orange |

#### 渲染示例

```
▼ 保单 A: IH1100416194546078    [健康险] Default tag
│  bg:#F6F6F6 折叠栏
│
│  基础退保金        ¥7,560    ✅ 确定    Success tag
│  ─ 未结理赔        -¥0       ✅         Success tag
│  ─ 保单贷款        -¥0       ✅         Success tag
│  ─────────────────────  1px solid #E0E0E0
│  小计              ¥7,560              T1 24px Bold #333
│
│  + 误导成立补偿    +¥2,640   ⏳ 待认定  Warning tag
│  + 特批额度        +¥1,000   🔒 未发起  Default tag
│     需组长审批                Info tag
│  ─────────────────────
│  最终范围   ¥7,560 ~ ¥11,200  T1 #FF5E13（条件性）
│
│  条件链：
│  ├─ 销售误导认定 → 成立+2640 / 不成立+0  ⏳ Warning tag
│  └─ 特批审批 → 通过+1000 / 不通过+0      🔒 Default tag

▶ 保单 B: PA2024032100001       [意外险]
   最终金额   ¥2,850            T1 #0ED398（已确定）
```

**设计要点：**

- 每个加项/扣减项单独展示状态，用语义色标签：Success（确定）/ Warning（待决）/ Default（未发起）
- 金额数字统一用 T1 `24px Bold`，扣减项用 Error 红，加项用品牌绿，待决加项用次橙
- `condition_chain` 是条件决策树的可视化，标签颜色与状态一一对应
- `requires_approval` 用 Info 色标签标注审批层级和状态
- 最终范围：已确定用品牌绿，条件性用次橙——视觉上传达"这个数可能变"
- 工单级金额 = 所有实体汇总（见 PlanCard.amount_overview），实体明细是拆解

---

### 3.5 三层结构的关系

```
PlanCard（全局视角）
├── amount_overview ← 汇总自所有 EntityCard.final_range
├── pending_conditions ← 汇总自所有 EntityCard.condition_chain
└── options ← 基于 Assessment.branches 生成
    │
    ├── 选择 option → 激活对应 StepSequence
    │
StepSequence（执行视角）
├── steps[].amount_impact ← 关联 EntityCard.condition_chain
├── steps[].script ← 来自话术类文档
└── steps[].options → 选择后可能触发分支切换（回到 PlanCard 重新评估）
    │
EntityBreakdown（明细视角）
├── 每张保单的额度拆解
└── 条件链 → 条件状态变化时触发 StepSequence 和 PlanCard 更新
```

**数据流：操作员选择 → 状态更新 → 连动刷新**

```
操作员选择步骤选项
    │
    ├→ 更新 StepCard.status
    ├→ 可能更新 ConditionNode.status（如认定成立）
    ├→ 触发 EntityCard.final_range 重新计算
    ├→ 触发 PlanCard.amount_overview 汇总更新
    └→ 如果条件变化导致分支切换，重新执行 Stage 3-5
```

---

### 3.6 输出约束规则汇总

| 规则 | 适用层 | 说明 |
|------|--------|------|
| 合规红线不可逾越 | PlanCard | `hard_cap` 始终展示，用 Error 色标注，任何 option 的金额影响不可超过此值 |
| 条件状态实时同步 | 全部 | ConditionNode 状态变化时，所有引用该条件的组件同步更新 |
| 判例标注来源类型 | PlanCard | 引用判例时必须标注"参考判例"，引用条款时标注"依据条款" |
| 话术可编辑 | StepCard | `script` 是建议值，操作员可修改，修改后标记为"自定义" |
| 选项必须标注风险 | PlanCard | 每个 `PlanOption` 必须有 `risk_level`，用对应语义色标签呈现 |
| 步骤状态可追溯 | StepSequence | 已完成步骤保留执行结果，不可删除 |
| 金额区间收敛 | EntityCard | 随条件确定，`ceiling` 从范围值收敛为确定值，颜色从次橙变为品牌绿 |
| 审批链自动判定 | EntityCard | 根据 `AdditionItem` 总金额自动匹配审批层级，用 Info 色标签展示 |
| 视觉令牌统一 | 全部 | 颜色、圆角、字号、阴影严格遵循众安设计系统令牌，不可自造规范 |

---

## 附录 A：方案版本与收敛机制

因为额度是动态的，方案需要版本管理：

```
方案 v1（初始）
  → 销售误导待认定，按保底金额出方案
  → 推荐：先联系客户沟通保底金额，同时推动质检认定

方案 v2（误导认定成立后）
  → 额度上限提升，更新方案
  → 推荐：告知客户认定结果，提出新的金额区间

方案 v3（特批审批通过后）
  → 最终额度确定，进入执行阶段
```

Agent 的核心能力是**管理这个收敛过程**——知道哪些条件可以推动、推动的优先级、以及在不同阶段给客户说什么。

版本间的关系：

```
v_n → v_n+1 的触发条件：
├── ConditionNode.status 从 pending 变为 determined
├── 操作员选择了某个 StepOption 触发分支切换
└── 外部事件（如客户主动来电）触发重新评估

每次版本变更：
├── 保留 v_n 的完整快照
├── 在 v_n+1 中标注变更原因和变更内容
└── 如果金额区间收敛，标注收敛方向（ceiling 降低 or floor 提升）
```

版本变更的视觉反馈：

| 变更类型 | 视觉表现 |
|---------|---------|
| 金额区间收敛 | `#FF5E13` → `#0ED398`，次橙变品牌绿 |
| 条件从待决变已定 | Warning tag `#FFF0EA/#FF5E13` → Success tag `#E6FBF4/#0ED398` |
| 步骤从等待变可执行 | 虚线边框 `dashed #E0E0E0` → 实线边框 `solid #E0E0E0`，序号圆灰变绿 |
| 分支切换 | PlanCard 整体刷新，新选项高亮 `#E6FBF4` |

---

## 附录 B：与现有界面的对接建议

| 现有区域 | 改造方向 |
|---------|---------|
| 航海图查询信息 | → 合并为 Agent 感知层的数据来源，不再独立展示 |
| 操作记录-最新意见 | → Agent 方案作为"AI 建议"并列展示，与人工意见对照 |
| SOP 步骤卡片 | → Agent 动态生成步骤（非固定 4 步），每步带话术和回退策略 |
| 自动完成提示 | → 从"前3步自动完成"变为"Agent 已预填方案，请确认后执行" |
| 蓝色主题色 | → 全部替换为众安设计系统令牌（品牌绿 `#0ED398` 为唯一主交互色） |

---

## 附录 C：设计令牌速查表

> 以下为本文档涉及的全部设计令牌，来源：众安设计系统

### 色彩

| 令牌 | 色值 | 用途 |
|------|------|------|
| `--color.main` | `#0ED398` | 品牌绿，唯一主交互色 |
| `--color.main.hover` | `#0BBF87` | 品牌绿 hover |
| `--color.main.active` | `#09A874` | 品牌绿 active |
| `--color.main.subtle` | `#E6FBF4` | 品牌绿浅底，选中态/高亮 |
| `--color.sub` | `#FF5E13` | 次橙，badge/待决标记 |
| `--color.sub.subtle` | `#FFF0EA` | 次橙浅底，Warning tag |
| `--color.bg.page` | `#F6F6F6` | 页面底色 |
| `--color.bg.container` | `#FFFFFF` | 卡片/容器底色 |
| `--color.bg.subtle` | `#F0F0F0` | 极浅底色 |
| `--color.font1` | `#333333` | 主文字 |
| `--color.font2` | `#666666` | 次文字 |
| `--color.font3` | `#909090` | 辅助文字 |
| `--border.default` | `#E0E0E0` | 默认边框 |
| `--border.light` | `#EBEBEB` | 浅分隔线 |
| `--state.success` | `#0ED398` | 同品牌绿 |
| `--state.warning` | `#FF5E13` | 同次橙 |
| `--state.error` | `#D63A49` | 错误/危险 |
| `--state.info` | `#3B82F6` | 信息 |
| Error subtle | `#FDECED` | 错误浅底 |
| Info subtle | `#EBF5FF` | 信息浅底 |

### 圆角

| 令牌 | 值 | 用途 |
|------|-----|------|
| `radius.small` | `4px` | 输入框、标签、按钮 |
| `radius.regular` | `6px` | 卡片、面板 |
| `radius.pill` | `9999px` | badge、头像、胶囊按钮 |

### 字号

| 令牌 | 值 | 用途 |
|------|-----|------|
| T1 | `24px Bold 700` | 金额数字、KPI |
| T2 | `22px SemiBold 600` | 特殊标题 |
| T3 | `17px Medium 500` | 导航标题 |
| T4 | `16px Medium 500` | 页面标题、模块标题 |
| T5 | `13px Regular 400` | 正文、表格 |
| T6 | `10px Regular 400` | 辅助文字、时间戳 |

### 阴影

| 令牌 | 值 | 用途 |
|------|-----|------|
| Surface | `0 2px 8px rgba(0,0,0,0.06)` | 卡片、面板 |
| Elevated | `0 4px 16px rgba(0,0,0,0.10)` | 弹出层、下拉 |

### 字体

```
'PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif
```
