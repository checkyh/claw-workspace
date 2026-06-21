#!/bin/bash
# 每日增强版资产分析脚本 - 输出到文件供通知使用
# 优化内容：
#   1. 禁用低效策略（momentum 5%, volatility_adaptive 13%, score_selection 24%）
#   2. 接入新闻面（财联社/华尔街见闻）
#   3. 信号矛盾检测 + 操作优先级排序
#   4. 生成结构化分析报告

cd /home/ubuntu/AssetManage-main

LOGFILE="/tmp/analysis_$(date +%Y%m%d).log"
OUTFILE="/tmp/analysis_result_$(date +%Y%m%d).txt"

# 清理缓存 + 运行增强版分析
./venv-run python -c "from src.backtest.price_cache import get_price_cache; get_price_cache().clear_cache()" 2>/dev/null
./venv-run src/analyzers/enhanced_report.py full > "$LOGFILE" 2>&1
EXIT=$?

# 提取完整报告写入通知文件
if [ $EXIT -eq 0 ]; then
    cp "$LOGFILE" "$OUTFILE"
    echo "ANALYSIS_OK:$(date +%Y-%m-%d)" >> "$OUTFILE"
else
    echo "ANALYSIS_FAILED: exit $EXIT" > "$OUTFILE"
    echo "LOG: $LOGFILE" >> "$OUTFILE"
fi

exit $EXIT
