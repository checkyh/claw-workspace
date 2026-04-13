---
name: assetmanage-fund-analysis
description: 基于 /home/ubuntu/AssetManage-main 项目的基金分析技能，专门处理 FDxxxxxx 基金代码、开放式基金净值走势、近期新高判断、回撤/均线/趋势/技术评分，以及结合组合持仓给出分批建仓或等待回撤的分析。当用户说“FD016050 是否适合买”、“这个基金是不是新高”、“分析这个基金走势”、“看下基金回撤和均线”、“结合我当前组合判断能不能加仓”时使用。
---

# AssetManage Fund Analysis

复用 `AssetManage-main` 中已经存在的基金分析逻辑，而不是走泛行情查询。
优先用于 `FD016050` 这类基金代码的单标的分析，输出更偏“投资时点判断”，而不是仅返回净值数据。

## Quick Start

优先运行脚本：

```bash
cd /home/ubuntu/AssetManage-main
./venv-run python /home/ubuntu/claw-workspace/skills/assetmanage-fund-analysis/scripts/analyze_fund.py FD016050
```

可选参数：

```bash
cd /home/ubuntu/AssetManage-main
./venv-run python /home/ubuntu/claw-workspace/skills/assetmanage-fund-analysis/scripts/analyze_fund.py FD016050 --days 120
```

脚本输出 JSON，包含：
- 最新净值与日期
- MA5 / MA20 / MA60
- 20/60/120 日区间高低点
- 是否处于区间新高
- 从区间高点回撤幅度
- 波动率与最大回撤
- 趋势判断（复用 AssetManage 的 `identify_trend`）
- 技术评分（复用 AssetManage 的 `calculate_technical_score`）
- 若资产存在于 `/home/ubuntu/AssetManage-main/assets.json`，附带组合持仓上下文

## Workflow

### 1. 规范化代码

将输入代码统一为项目内部基金格式：
- `016050` → `FD016050`
- `FD016050` 保持不变

查询 akshare 时去掉 `FD` 前缀，使用真实基金代码：
- `FD016050` → `016050`

### 2. 获取净值走势

使用 AssetManage 同源接口：

```python
ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
```

这是本技能的默认数据源。不要优先走泛金融 skill。

### 3. 解释输出

回答用户时，不要只贴 JSON。按下面结构总结：

- **位置**：是否在 20/60/120 日新高附近，还是已经有明显回撤
- **趋势**：`strong_upward` / `upward` / `neutral` / `downward` / `strong_downward`
- **风险**：波动率、最大回撤、高位追涨风险
- **操作建议**：
  - 新高附近：倾向“分批、小仓、不要一次性追满”
  - 趋势强但位置高：强调“可以跟踪，不建议重仓追高”
  - 回撤后趋势未坏：可说“比直接追新高更舒服”
  - 趋势弱：强调“不要只因回撤就抄底”

### 4. 结合组合上下文（若存在）

若 `assets.json` 中存在该基金：
- 使用脚本返回的 `portfolio_context`
- 关注：
  - 当前持仓占比
  - 当前持仓市值
  - 可用现金（默认现金减 50,000）
- 若占比已高，弱化“继续加仓”的表述
- 若占比较低且趋势较好，可说“适合分批补足目标仓位”

## Response Pattern

优先用自然语言总结，建议格式：

```text
结论：可以关注 / 不建议追高 / 更适合分批 / 建议等回撤
- 最新净值：...
- 趋势：...
- 位置：20日/60日区间中的高位或中位
- 风险：从高点回撤...%，最大回撤...%
- 如果你是长期资金：...
- 如果你是短线/波段：...
```

避免说成确定性投资建议；保持“分析和风险提示”口径。

## Notes

- 这是基金分析 skill，不是股票日内交易 skill。
- 数据来自 akshare，通常不是逐笔实时。
- `technical_score` 在 AssetManage 里更偏“买入机会评分”，不是纯收益评分。
- 新高不等于不能买，重点看：趋势、位置、回撤空间、组合占比。
