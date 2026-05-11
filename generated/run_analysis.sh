#!/bin/bash
# 每日增强版资产分析脚本 - 输出到文件供通知使用
# 优化内容：
#   1. 禁用低效策略（momentum 5%, volatility_adaptive 13%, score_selection 24%）
#   2. 接入新闻面（财联社/华尔街见闻）
#   3. 信号矛盾检测 + 操作优先级排序
#   4. 生成结构化分析报告 + JSON数据（供AI分析用）

cd /home/ubuntu/AssetManage-main

# 加载环境变量（Supabase 凭证）
set -a
source .env
set +a

LOGFILE="/tmp/analysis_$(date +%Y%m%d).log"
OUTFILE="/tmp/analysis_result_$(date +%Y%m%d).txt"
JSONFILE="/tmp/analysis_news_$(date +%Y%m%d).json"

# 清理缓存 + 运行增强版分析，同时输出JSON数据
./venv-run python -c "
import sys, json
from src.analyzers.enhanced_report import run_enhanced_analysis
result = run_enhanced_analysis(run_backtest=False, min_win_rate=40.0)
print(result)
" > "$LOGFILE" 2>&1
EXIT=$?

# 同时保存新闻JSON（供AI读取分析）
./venv-run python -c "
import sys, json
from src.analyzers.enhanced_report import fetch_financial_news, classify_holding_to_sector, match_news_to_sectors
from src.analyzers.data_analyzer import analyze_portfolio_data

news = fetch_financial_news(sources=['cls', 'wallstreetcn', 'xueqiu', 'toutiao'], count=20)
td = analyze_portfolio_data(update_prices=False)
holdings = td.get('asset_analysis', {})
portfolio_sectors = set()
for code, info in holdings.items():
    for s in classify_holding_to_sector(info.get('name', '')):
        portfolio_sectors.add(s)
sector_news = match_news_to_sectors(news, list(portfolio_sectors))
with open('$JSONFILE', 'w', encoding='utf-8') as f:
    json.dump({'news': news, 'sector_news': sector_news, 'sources': list(portfolio_sectors)}, f, ensure_ascii=False, indent=2)
print(f'JSON saved: {len(news)} news, {len(sector_news)} sector news', file=sys.stderr)
" >> "$LOGFILE" 2>&1

# 提取完整报告写入通知文件
if [ $EXIT -eq 0 ]; then
    cp "$LOGFILE" "$OUTFILE"
    echo "ANALYSIS_OK:$(date +%Y-%m-%d)" >> "$OUTFILE"
else
    echo "ANALYSIS_FAILED: exit $EXIT" > "$OUTFILE"
    echo "LOG: $LOGFILE" >> "$OUTFILE"
fi

exit $EXIT
