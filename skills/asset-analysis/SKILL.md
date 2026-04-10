---
name: asset-analysis
description: 资产自动分析技能，用于 /home/ubuntu/AssetManage-main 项目。当用户说"分析资产"、"跑一下资产分析"、"更新策略信号"、"看看持仓情况"、"资产分析报告"、"运行 full 分析"、"隔天首次分析"等需要对资产管理平台执行数据更新或分析时触发。执行流程：清理价格缓存 → 回测更新 trades → 运行 data_analyzer.py → 输出策略信号与技术摘要。
---

# Asset Analysis Skill

项目根目录：`/home/ubuntu/AssetManage-main`
所有命令通过 `./venv-run` 执行（自动激活虚拟环境），**无需手动 source**。

## 分析模式

| 模式 | 场景 | 命令 |
|------|------|------|
| **full**（推荐） | 首次 / 隔天首次 / 价格缓存过期 | 见下方第零步 + 第一步 |
| **quick** | 日内多次查看，跳过回测 | `./venv-run src/analyzers/data_analyzer.py quick` |

## 标准流程

### 判断是否需要第零步

先检查 trades 最新日期：

```bash
cd /home/ubuntu/AssetManage-main
./venv-run python -c "
from src.db.database import get_db
with get_db() as conn:
    print('trades 最新日期:', conn.execute('SELECT MAX(date) FROM trades').fetchone()[0])
"
```

- 如果 `最新日期 < 今天` → 必须执行第零步
- 如果 `最新日期 == 今天` → 可跳到第一步（quick 模式）

### 第零步：更新策略信号数据

```bash
cd /home/ubuntu/AssetManage-main

# 1. 清理价格缓存
./venv-run python -c "from src.backtest.price_cache import get_price_cache; get_price_cache().clear_cache()"

# 2. 运行回测（约需数分钟，更新 trades 表）
./venv-run strategy_cli.py backtest --assets assets.json --lookback 252
```

### 第一步：运行 full 分析

```bash
cd /home/ubuntu/AssetManage-main
./venv-run src/analyzers/data_analyzer.py full
```

输出包含：策略信号（买入/卖出建议）+ 技术数据摘要（技术评分、趋势类型）。

## 决策评估要点

分析输出后，综合以下维度给出建议：

1. **策略信号** — 关注 buy/sell 信号资产
2. **技术强度** — 评分 ≥ 75 的资产优先关注，检查趋势类型
3. **组合配置约束**：单一资产 ≤ 10%，港股 ≤ 25%，科技板块 ≤ 30%
4. **可用资金** — 当前现金 - 保留 50,000 = 实际可用
5. **机会成本** — 优先加仓低配比优质资产

## 保存建议

```bash
cd /home/ubuntu/AssetManage-main
./venv-run src/utils/manual_decision.py save <资产代码> <buy|sell> \
  --value <金额> \
  --rationale "<理由>" \
  --confidence <0.0~1.0>

# 示例
./venv-run src/utils/manual_decision.py save FD021961 buy \
  --value 30000 \
  --rationale "央企红利ETF技术评分85，估值合理" \
  --confidence 0.8
```

## 查看已采纳建议

```bash
cd /home/ubuntu/AssetManage-main
./venv-run src/utils/manual_decision.py summary
```

## 常用数据检查命令

参见 `references/commands.md`。
