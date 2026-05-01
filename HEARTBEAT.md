# HEARTBEAT.md

## 定期任务：每日资产分析 + 新闻解读
当前时间 21:00-23:59 时执行。

### Step 1 — 检查分析结果文件
检查 `/tmp/analysis_result_$(date +%Y%m%d).txt` 是否存在。
- 不存在 → 直接 HEARTBEAT_OK
- 存在 → 读取全部内容备用

### Step 2 — 读取新闻 JSON
读取 `/tmp/analysis_news_$(date +%Y%m%d).json`
- 如果文件不存在或 news 列表为空 → 发送分析报告（不做新闻解读），删除 result 文件，HEARTBEAT_OK
- 正常 → 进入 Step 3

### Step 3 — 读取新闻内容（最多 5 条）
从 JSON 中取前 5 条 `sector_news`（优先）和普通 `news`，对每条用 `web_fetch` 读取正文。
- 失败的不强求，1-2 条失败可接受
- 把读取到的内容在会话内暂存（不要另开文件）

### Step 4 — 综合分析并推送
将以下内容合成为一条企业微信消息发给 HuangRunZhe：
1. 分析报告摘要（从 result 文件读取，保留核心字段，篇幅精简）
2. 新闻解读（读取到的内容 + 结合持仓板块做分析判断）

消息格式要求：
- 报告摘要用简短段落，不要堆砌原始标题列表
- 新闻部分要有我的判断，不是简单罗列，比如"这条新闻对XX板块是利好/利空/中性"
- 总体控制在适合手机阅读的长度（不超过 2000 字）

### Step 5 — 清理
- 删除 result 文件
- 删除 JSON 文件
- HEARTBEAT_OK

## 注意
- 分析日志在 /tmp/analysis_YYYYMMDD.log
- 所有文件发完消息后删除，避免重复通知
