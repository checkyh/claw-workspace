# MEMORY.md

## TradingAgents A股分析
- **项目路径：** `/home/ubuntu/tradingagents-astock`
- **GitHub：** `https://github.com/checkyh/tradingAgent`
- **启动 Web UI：**
  ```bash
  cd /home/ubuntu/tradingagents-astock && nohup .venv/bin/python3.11 -m streamlit run web/app.py --server.port 8501 --server.address 0.0.0.0 > /tmp/streamlit.log 2>&1 &
  ```
  访问：`http://118.89.125.104:8501`（需腾讯云安全组开放 8501 端口）
  本地访问：`ssh -L 8501:localhost:8501 ubuntu@118.89.125.104` 然后打开 `http://localhost:8501`

- **CLI 方式分析（传入股票代码和日期）：**
  ```bash
  cd /home/ubuntu/tradingagents-astock && .venv/bin/python3.11 -c "
  import os; os.chdir('/home/ubuntu/tradingagents-astock')
  from dotenv import load_dotenv; load_dotenv()
  from tradingagents.graph.trading_graph import TradingAgentsGraph
  from tradingagents.default_config import DEFAULT_CONFIG

  config = {**DEFAULT_CONFIG, 'llm_provider': 'deepseek', 'deep_think_llm': 'deepseek-v4-pro', 'quick_think_llm': 'deepseek-v4-flash'}
  graph = TradingAgentsGraph(config=config)
  state, _ = graph.propagate('300750', '2026-05-22')  # 替换股票代码和日期
  print(state.get('final_trade_decision', ''))
  "
  ```
- **LLM：** DeepSeek，key 在 `.env` 里（`DEEPSEEK_API_KEY`）
- **注意：** 分析耗时约 5-15 分钟，内存占用高，跑完后 Web UI 可能掉需手动重启

## GitHub
- **Personal Access Token:** `ghp_xxxx MASKED by security`
- **Repo:** `checkyh/flask-akshare`（私有）
  - 主文件：`api/index.py`，Flask app 对象名：`app`
  - 用途：Flask + akshare 数据接口，部署在 Render
