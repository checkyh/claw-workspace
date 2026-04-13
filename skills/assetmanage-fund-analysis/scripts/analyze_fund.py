#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any

import pandas as pd

ASSETMANAGE_ROOT = Path("/home/ubuntu/AssetManage-main")
SRC_ROOT = ASSETMANAGE_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

try:
    import akshare as ak
except Exception as e:
    print(json.dumps({"error": "akshare_import_failed", "message": str(e)}, ensure_ascii=False))
    sys.exit(1)

from analyzers.standard_analyzer import identify_trend, calculate_technical_score
from utils.portfolio_reader import PortfolioReader
from analyzers.standard_analyzer import calculate_available_cash


def normalize_code(code: str) -> str:
    code = code.strip().upper()
    if code.startswith("FD"):
        return code
    if code.isdigit() and len(code) == 6:
        return f"FD{code}"
    return code


def raw_fund_code(code: str) -> str:
    return code[2:] if code.startswith("FD") else code


def get_fund_history(code: str, days: int = 120) -> pd.DataFrame:
    symbol = raw_fund_code(code)
    df = ak.fund_open_fund_info_em(symbol=symbol, indicator="单位净值走势")
    if df is None or df.empty:
        raise ValueError(f"未获取到基金 {code} 的净值数据")
    df = df.copy()
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    df["单位净值"] = pd.to_numeric(df["单位净值"], errors="coerce")
    df = df.dropna(subset=["净值日期", "单位净值"]).sort_values("净值日期")
    return df.tail(max(days, 65)).copy()


def calc_max_drawdown(prices):
    if not prices:
        return 0.0
    peak = prices[0]
    max_dd = 0.0
    for p in prices:
        if p > peak:
            peak = p
        dd = (peak - p) / peak if peak else 0.0
        max_dd = max(max_dd, dd)
    return max_dd * 100


def calc_volatility(prices):
    if len(prices) < 2:
        return 0.0
    s = pd.Series(prices)
    return float(s.pct_change().dropna().std())


def detect_position(latest: float, period_high: float, period_low: float) -> str:
    if period_high <= period_low:
        return "unknown"
    pct = (latest - period_low) / (period_high - period_low)
    if pct >= 0.9:
        return "near_high"
    if pct <= 0.25:
        return "near_low"
    return "mid_range"


def find_portfolio_context(code: str) -> Optional[Dict[str, Any]]:
    assets_file = ASSETMANAGE_ROOT / "assets.json"
    if not assets_file.exists():
        return None
    reader = PortfolioReader(str(assets_file))
    holdings = reader.get_holdings()
    asset = holdings.get(code)
    if not asset:
        return None
    total_value = reader.calculate_total_value()
    current_price = float(asset.get("current_price", 0) or 0)
    amount = float(asset.get("amount", 0) or 0)
    current_value = current_price * amount
    allocation_pct = (current_value / total_value * 100) if total_value > 0 else 0
    return {
        "name": asset.get("name", ""),
        "asset_class": asset.get("asset_class", ""),
        "holding_price": float(asset.get("holding_price", 0) or 0),
        "current_price": current_price,
        "amount": amount,
        "current_value": round(current_value, 2),
        "allocation_pct": round(allocation_pct, 2),
        "cash_amount": round(reader.get_cash_amount(), 2),
        "available_for_investment": round(calculate_available_cash(reader.get_cash_amount()), 2),
    }


def build_timing_view(latest, high_20, high_60, drawdown_from_20h, trend, score):
    if latest >= high_20:
        pos = "20日新高附近"
    elif latest >= high_60:
        pos = "60日高位附近"
    else:
        pos = "非区间新高"

    if drawdown_from_20h <= 2:
        op = "偏追高区，倾向分批而非一次性重仓"
    elif drawdown_from_20h <= 6:
        op = "趋势未坏，可考虑小仓或分批"
    else:
        op = "已出现一定回撤，更适合观察承接再决定"

    if trend in ("strong_upward", "upward") and score >= 70:
        risk = "趋势偏强，但高位波动风险仍在"
    elif trend in ("downward", "strong_downward"):
        risk = "趋势偏弱，不宜仅因便宜就急于买入"
    else:
        risk = "趋势中性，适合等待更明确的入场信号"

    return {"position": pos, "operation": op, "risk": risk}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("code")
    parser.add_argument("--days", type=int, default=120)
    args = parser.parse_args()

    code = normalize_code(args.code)
    df = get_fund_history(code, days=args.days)
    prices = df["单位净值"].tolist()
    latest = float(prices[-1])
    latest_date = df.iloc[-1]["净值日期"].strftime("%Y-%m-%d")

    ma5 = sum(prices[-5:]) / 5 if len(prices) >= 5 else None
    ma20 = sum(prices[-20:]) / 20 if len(prices) >= 20 else None
    ma60 = sum(prices[-60:]) / 60 if len(prices) >= 60 else None
    trend = identify_trend(ma5, ma20, latest, ma60)

    period20 = df.tail(min(20, len(df)))
    period60 = df.tail(min(60, len(df)))
    period120 = df.tail(min(120, len(df)))

    high_20 = float(period20["单位净值"].max())
    low_20 = float(period20["单位净值"].min())
    high_60 = float(period60["单位净值"].max())
    low_60 = float(period60["单位净值"].min())
    high_120 = float(period120["单位净值"].max())
    low_120 = float(period120["单位净值"].min())

    drawdown_from_20h = ((high_20 - latest) / high_20 * 100) if high_20 else 0.0
    drawdown_from_60h = ((high_60 - latest) / high_60 * 100) if high_60 else 0.0

    portfolio = find_portfolio_context(code)
    allocation_pct = portfolio["allocation_pct"] if portfolio else 0.0
    score = calculate_technical_score(
        return_pct=0.0,
        allocation_pct=allocation_pct,
        target_allocation=10.0,
        trend=trend,
    )

    result = {
        "code": code,
        "name": portfolio.get("name", "") if portfolio else "",
        "latest_date": latest_date,
        "latest_nav": round(latest, 4),
        "days_loaded": len(df),
        "moving_averages": {
            "ma5": round(ma5, 4) if ma5 else None,
            "ma20": round(ma20, 4) if ma20 else None,
            "ma60": round(ma60, 4) if ma60 else None,
        },
        "trend": trend,
        "technical_score": score,
        "ranges": {
            "20d": {
                "high": round(high_20, 4),
                "low": round(low_20, 4),
                "position": detect_position(latest, high_20, low_20),
                "new_high": latest >= high_20,
                "drawdown_from_high_pct": round(drawdown_from_20h, 2),
            },
            "60d": {
                "high": round(high_60, 4),
                "low": round(low_60, 4),
                "position": detect_position(latest, high_60, low_60),
                "new_high": latest >= high_60,
                "drawdown_from_high_pct": round(drawdown_from_60h, 2),
            },
            "120d": {
                "high": round(high_120, 4),
                "low": round(low_120, 4),
                "position": detect_position(latest, high_120, low_120),
                "new_high": latest >= high_120,
            },
        },
        "risk_metrics": {
            "volatility": round(calc_volatility(prices), 4),
            "max_drawdown_pct": round(calc_max_drawdown(prices), 2),
        },
        "timing_view": build_timing_view(latest, high_20, high_60, drawdown_from_20h, trend, score["total_score"]),
        "portfolio_context": portfolio,
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
