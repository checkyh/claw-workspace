# 常用命令速查

项目根目录：`/home/ubuntu/AssetManage-main`

## 分析命令

```bash
# 默认 full 分析（回测 → 更新价格 → 技术数据 → 摘要）
./venv-run src/analyzers/data_analyzer.py full

# 快速分析（跳过回测，仅用现有信号）
./venv-run src/analyzers/data_analyzer.py quick

# 分步执行
./venv-run src/analyzers/data_analyzer.py signals   # 查看策略信号
./venv-run src/analyzers/data_analyzer.py analyze   # 更新价格+技术数据
./venv-run src/analyzers/data_analyzer.py summary   # 查看摘要
```

## 数据更新命令

```bash
# 清理价格缓存
./venv-run python -c "from src.backtest.price_cache import get_price_cache; get_price_cache().clear_cache()"

# 运行回测更新 trades 表
./venv-run strategy_cli.py backtest --assets assets.json --lookback 252
```

## 数据检查命令

```bash
# 检查 trades 表最新日期
./venv-run python -c "
from src.db.database import get_db
with get_db() as conn:
    print('trades 最新日期:', conn.execute('SELECT MAX(date) FROM trades').fetchone()[0])
"

# 检查价格缓存统计
./venv-run python -c "from src.backtest.price_cache import get_price_cache; print(get_price_cache().get_cache_stats())"
```

## 决策命令

```bash
# 保存建议（模块方式）
./venv-run src/utils/manual_decision.py save <code> <buy|sell> \
  --value <金额> --rationale "<理由>" --confidence <0~1>

# 保存建议（Python方式）
./venv-run python -c "
from src.utils.manual_decision import save_adopted_recommendation
save_adopted_recommendation(
    asset_code='FD021961',
    action='buy',
    value=30000,
    rationale='央企红利ETF技术评分85，估值合理',
    confidence=0.8
)
"

# 查看已采纳建议汇总
./venv-run src/utils/manual_decision.py summary
```
