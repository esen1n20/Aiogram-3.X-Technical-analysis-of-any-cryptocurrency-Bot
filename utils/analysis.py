from typing import Dict, Any
import numpy as np
import pandas as pd
import ccxt
from .api import get_maps_cached

class AnalysisError(Exception):
    pass

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0)
    down = (-delta).clip(lower=0)
    ma_up = up.ewm(alpha=1/period, adjust=False).mean()
    ma_down = down.ewm(alpha=1/period, adjust=False).mean()
    rs = ma_up / ma_down.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def _sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(window=period).mean()

def _macd(series: pd.Series, fast=12, slow=26, signal=9):
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - sig
    return macd, sig, hist

def _bbands(series: pd.Series, period: int = 20, mult: float = 2.0):
    mid = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = mid + mult * std
    lower = mid - mult * std
    return lower, mid, upper

def analyze_market(coin_id: str, timeframe: str = "1h") -> Dict[str, Any]:
    if timeframe not in ("1h", "4h", "1d"):
        timeframe = "1h"
    _, id2sym, _ = get_maps_cached()
    symbol = id2sym.get(coin_id)
    if not symbol:
        raise AnalysisError("Не удалось определить символ монеты (id2sym пуст).")
    market_symbol = f"{symbol}/USDT"

    exchange = ccxt.binance()
    tf_limit = {"1h": 300, "4h": 400, "1d": 400}
    limit = tf_limit.get(timeframe, 300)

    try:
        ohlcv = exchange.fetch_ohlcv(market_symbol, timeframe=timeframe, limit=limit)
    except Exception as e:
        raise AnalysisError(f"Ошибка загрузки свечей для {market_symbol}: {e}")

    if not ohlcv or len(ohlcv) < 50:
        raise AnalysisError("Недостаточно данных для анализа.")

    df = pd.DataFrame(ohlcv, columns=["ts","open","high","low","close","vol"])
    close = df["close"]

    rsi_v = float(_rsi(close).iloc[-1])
    macd, sig, hist = _macd(close)
    macd_v, sig_v, hist_v = float(macd.iloc[-1]), float(sig.iloc[-1]), float(hist.iloc[-1])
    sma50_v = float(_sma(close, 50).iloc[-1])
    sma200_v = float(_sma(close, 200).iloc[-1])
    bb_lo, bb_mid, bb_hi = _bbands(close)
    bb_lo_v, bb_hi_v = float(bb_lo.iloc[-1]), float(bb_hi.iloc[-1])
    price_v = float(close.iloc[-1])

    macd_signal = "Bullish" if (macd_v > sig_v and hist_v > 0) else ("Bearish" if (macd_v < sig_v and hist_v < 0) else "Neutral")
    bb_pos = "Inside Bands"
    if price_v <= bb_lo_v:
        bb_pos = "Below Lower Band"
    elif price_v >= bb_hi_v:
        bb_pos = "Above Upper Band"

    return {
        "coin_id": coin_id,
        "symbol": symbol,
        "timeframe": timeframe,
        "price": price_v,
        "RSI": rsi_v,
        "MACD": {"macd": macd_v, "signal": sig_v, "hist": hist_v, "Signal": macd_signal},
        "SMA50": sma50_v,
        "SMA200": sma200_v,
        "Bollinger": {"lower": bb_lo_v, "upper": bb_hi_v, "Position": bb_pos},
    }

def get_recommendation(analysis: Dict[str, Any]) -> str:
    score = 0
    rsi = analysis.get("RSI")
    if rsi is not None:
        if rsi < 30:
            score += 1
        elif rsi > 70:
            score -= 1
    sig = analysis.get("MACD", {}).get("Signal")
    if sig == "Bullish":
        score += 1
    elif sig == "Bearish":
        score -= 1
    sma50 = analysis.get("SMA50")
    sma200 = analysis.get("SMA200")
    if sma50 is not None and sma200 is not None:
        score += 1 if sma50 > sma200 else -1
    bb_pos = analysis.get("Bollinger", {}).get("Position")
    if bb_pos == "Below Lower Band":
        score += 1
    elif bb_pos == "Above Upper Band":
        score -= 1

    if score >= 2:
        return "🟢 Рекомендация: ПОКУПАТЬ"
    if score <= -2:
        return "🔴 Рекомендация: ПРОДАВАТЬ"
    return "🟡 Рекомендация: ДЕРЖАТЬ"

def render_analysis_text(analysis: Dict[str, Any]) -> str:
    symbol = analysis["symbol"]
    tf = analysis["timeframe"]
    price = analysis["price"]
    rsi = analysis["RSI"]
    macd = analysis["MACD"]
    sma50 = analysis["SMA50"]
    sma200 = analysis["SMA200"]
    bb = analysis["Bollinger"]
    rec = get_recommendation(analysis)

    details = "\n".join([
        f"RSI14: {rsi:.2f}",
        f"MACD: {macd['macd']:.4f} | Signal: {macd['signal']:.4f} | Hist: {macd['hist']:.4f} ({macd['Signal']})",
        f"SMA50: {sma50:.4f} | SMA200: {sma200:.4f}",
        f"BBands: нижняя {bb['lower']:.4f} / верхняя {bb['upper']:.4f} ({bb['Position']})",
    ])
    disclaimer = "\n\n⚠️ Дисклеймер: это не финсовет. Рынок волатилен, решения принимаете вы."

    return (f"<b>{symbol}/USDT</b> (таймфрейм {tf})\n"
            f"Цена: <b>{price:.4f}</b> USDT\n\n"
            f"{details}\n\n"
            f"{rec}{disclaimer}")
