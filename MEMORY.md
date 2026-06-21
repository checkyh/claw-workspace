# MEMORY.md

## TradingAgents A股分析
- **项目路径：** `/home/ubuntu/tradingagents-astock`
- **GitHub：** `https://github.com/checkyh/tradingAgent`
- **Skill：** `.opencode/skills/a-stock-picker/SKILL.md`（v5.0, 2026-06-21）
- **每日定时任务：** OpenClaw cron `daily-stock-analysis`，每天 21:00 Asia/Shanghai，isolated session，分析完成后通过 wecom 推送结果
- **Supabase：** `vexpnijlggznibiwcrpz.supabase.co`（持仓 + analyst_predictions + analyst_tracking 表）
- **持仓表：** `holdings`（ticker/shares/avg_cost，无 stock_name）
- **分析输出：** `daily-analyst/predictions/YYYY-MM-DD.json` + `daily-analyst/tracking.json`
- **持久化：** Supabase primary，JSON 文件降级
- **Skill 核心流程：** ①验证昨日预测 → ②市场状态检测 → ③初筛策略 → ④策略回测引擎 → ⑤自主决策 → ⑥写入 Supabase

## Workspace
- **claw-workspace：** `/home/ubuntu/claw-workspace`
- **GitHub：** `https://github.com/checkyh/claw-workspace`（PAT 已遮蔽，存于 ~/.git-credentials）
