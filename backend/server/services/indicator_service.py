import numpy as np
import pandas as pd
from typing import Any, Dict, List, Optional
from backend.server.services.stock_service import StockService


def _clean_val(v, decimals: int = 2) -> Optional[float]:
    try:
        f = float(v)
        if np.isnan(f) or np.isinf(f):
            return None
        return round(f, decimals)
    except (TypeError, ValueError):
        return None


def _compute_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0):
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    close = df["Close"].astype(float)

    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs(),
    ], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()

    hl2 = (high + low) / 2.0
    upper_basic = hl2 + multiplier * atr
    lower_basic = hl2 - multiplier * atr

    n = len(df)
    final_upper = upper_basic.copy()
    final_lower = lower_basic.copy()
    supertrend = pd.Series(np.nan, index=df.index, dtype=float)
    direction = pd.Series(0, index=df.index, dtype=int)  # 1 = bullish, -1 = bearish

    for i in range(period, n):
        if np.isnan(atr.iloc[i]):
            continue
        prev_fu = final_upper.iloc[i - 1]
        prev_fl = final_lower.iloc[i - 1]
        prev_c = close.iloc[i - 1]

        if not np.isnan(prev_fu):
            final_upper.iloc[i] = upper_basic.iloc[i] if (upper_basic.iloc[i] < prev_fu or prev_c > prev_fu) else prev_fu
        if not np.isnan(prev_fl):
            final_lower.iloc[i] = lower_basic.iloc[i] if (lower_basic.iloc[i] > prev_fl or prev_c < prev_fl) else prev_fl

        prev_st = supertrend.iloc[i - 1]
        if np.isnan(prev_st):
            if close.iloc[i] >= final_lower.iloc[i]:
                supertrend.iloc[i] = final_lower.iloc[i]
                direction.iloc[i] = 1
            else:
                supertrend.iloc[i] = final_upper.iloc[i]
                direction.iloc[i] = -1
        elif prev_st == prev_fu:
            if close.iloc[i] <= final_upper.iloc[i]:
                supertrend.iloc[i] = final_upper.iloc[i]
                direction.iloc[i] = -1
            else:
                supertrend.iloc[i] = final_lower.iloc[i]
                direction.iloc[i] = 1
        else:
            if close.iloc[i] >= final_lower.iloc[i]:
                supertrend.iloc[i] = final_lower.iloc[i]
                direction.iloc[i] = 1
            else:
                supertrend.iloc[i] = final_upper.iloc[i]
                direction.iloc[i] = -1

    return supertrend, direction


def _detect_candlestick_patterns(df: pd.DataFrame) -> List[str]:
    if len(df) < 2:
        return []
    last = df.iloc[-1]
    prev = df.iloc[-2]
    o, h, l, c = float(last["Open"]), float(last["High"]), float(last["Low"]), float(last["Close"])
    po, pc = float(prev["Open"]), float(prev["Close"])
    body = abs(c - o)
    rng = max(h - l, 1e-9)
    upper_wick = h - max(o, c)
    lower_wick = min(o, c) - l

    patterns = []
    if body / rng <= 0.1:
        patterns.append("Doji")
    if lower_wick >= 2 * max(body, 1e-6) and upper_wick <= 0.3 * max(body, rng * 0.1):
        patterns.append("Hammer")
    if upper_wick >= 2 * max(body, 1e-6) and lower_wick <= 0.3 * max(body, rng * 0.1):
        patterns.append("Shooting Star")
    if pc < po and c > o and c >= po and o <= pc:
        patterns.append("Bullish Engulfing")
    if pc > po and c < o and o >= pc and c <= po:
        patterns.append("Bearish Engulfing")
    return patterns


class IndicatorService:
    @staticmethod
    def compute_indicator_dataframe(df: pd.DataFrame, has_volume: bool = True, annualize_bars: int = 252) -> pd.DataFrame:
        """
        Compute complete Trend, Momentum, Volatility, Volume (only if has_volume),
        and Price Action indicators strictly causally (no future leakage).
        """
        df = df.copy()
        for col in ("Open", "High", "Low", "Close"):
            df[col] = pd.to_numeric(df[col], errors="coerce")

        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        open_p = df["Open"]

        # --- 1. Trend Indicators: SMAs & EMAs ---
        for p in (5, 10, 20, 50, 100, 200):
            df[f"SMA_{p}"] = close.rolling(window=p).mean()
        for p in (9, 12, 20, 26, 50, 200):
            df[f"EMA_{p}"] = close.ewm(span=p, adjust=False).mean()

        # MACD
        df["MACD"] = df["EMA_12"] - df["EMA_26"]
        df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()
        df["MACD_Hist"] = df["MACD"] - df["MACD_Signal"]

        # True Range & ATR (14)
        tr = pd.concat([
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ], axis=1).max(axis=1)
        df["ATR"] = tr.rolling(window=14).mean()

        # ADX (14) + DI
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low
        pos_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
        neg_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
        tr_sum = tr.rolling(window=14).mean()
        df["Plus_DI"] = 100.0 * (pd.Series(pos_dm, index=df.index).rolling(window=14).mean() / (tr_sum + 1e-10))
        df["Minus_DI"] = 100.0 * (pd.Series(neg_dm, index=df.index).rolling(window=14).mean() / (tr_sum + 1e-10))
        dx = 100.0 * (df["Plus_DI"] - df["Minus_DI"]).abs() / (df["Plus_DI"] + df["Minus_DI"] + 1e-10)
        df["ADX"] = dx.rolling(window=14).mean()

        # Supertrend (10, 3)
        df["Supertrend"], df["Supertrend_Dir"] = _compute_supertrend(df, period=10, multiplier=3.0)

        # Ichimoku Cloud
        df["Ichimoku_Conv"] = (high.rolling(9).max() + low.rolling(9).min()) / 2.0
        df["Ichimoku_Base"] = (high.rolling(26).max() + low.rolling(26).min()) / 2.0
        df["Ichimoku_Span_A"] = (df["Ichimoku_Conv"] + df["Ichimoku_Base"]) / 2.0
        df["Ichimoku_Span_B"] = (high.rolling(52).max() + low.rolling(52).min()) / 2.0

        # --- 2. Momentum Indicators ---
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        rs = avg_gain / (avg_loss + 1e-10)
        df["RSI"] = 100.0 - (100.0 / (1.0 + rs))

        rsi_min = df["RSI"].rolling(14).min()
        rsi_max = df["RSI"].rolling(14).max()
        df["Stoch_RSI"] = (df["RSI"] - rsi_min) / (rsi_max - rsi_min + 1e-10)

        low_14 = low.rolling(14).min()
        high_14 = high.rolling(14).max()
        df["Stoch_K"] = 100.0 * (close - low_14) / (high_14 - low_14 + 1e-10)
        df["Stoch_D"] = df["Stoch_K"].rolling(3).mean()

        df["ROC"] = 100.0 * (close - close.shift(12)) / (close.shift(12) + 1e-10)
        df["Momentum"] = close - close.shift(10)

        tp = (high + low + close) / 3.0
        tp_sma = tp.rolling(20).mean()
        tp_mad = tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
        df["CCI"] = (tp - tp_sma) / (0.015 * tp_mad + 1e-10)
        df["Williams_R"] = -100.0 * (high_14 - close) / (high_14 - low_14 + 1e-10)

        # --- 3. Volatility Indicators ---
        df["BB_Middle"] = df["SMA_20"]
        df["BB_Std"] = close.rolling(20).std()
        df["BB_Upper"] = df["BB_Middle"] + 2.0 * df["BB_Std"]
        df["BB_Lower"] = df["BB_Middle"] - 2.0 * df["BB_Std"]
        df["BB_Width"] = (df["BB_Upper"] - df["BB_Lower"]) / (df["BB_Middle"] + 1e-10)

        log_ret = np.log(close / close.shift(1).replace(0, np.nan))
        df["Historical_Vol_20"] = log_ret.rolling(20).std() * np.sqrt(annualize_bars) * 100.0
        df["Std_Dev_20"] = df["BB_Std"]

        df["Keltner_Middle"] = df["EMA_20"]
        df["Keltner_Upper"] = df["EMA_20"] + 2.0 * df["ATR"]
        df["Keltner_Lower"] = df["EMA_20"] - 2.0 * df["ATR"]

        # --- 4. Volume Indicators (Strictly skipped if index has no valid volume) ---
        if has_volume and "Volume" in df.columns:
            vol = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0)
            if (vol > 0).any():
                df["Volume"] = vol
                df["Volume_SMA_20"] = vol.rolling(20).mean()
                df["Volume_Change_Pct"] = vol.pct_change() * 100.0
                df["Relative_Volume"] = vol / (df["Volume_SMA_20"] + 1e-10)
                df["VWAP"] = (tp * vol).cumsum() / (vol.cumsum() + 1e-10)
                df["OBV"] = (np.sign(close.diff()).fillna(0) * vol).cumsum()

                mf_mult = ((close - low) - (high - close)) / (high - low + 1e-10)
                df["CMF"] = (mf_mult * vol).rolling(20).sum() / (vol.rolling(20).sum() + 1e-10)

                tp_diff = tp.diff()
                pos_mf = pd.Series(np.where(tp_diff > 0, tp * vol, 0.0), index=df.index).rolling(14).sum()
                neg_mf = pd.Series(np.where(tp_diff < 0, tp * vol, 0.0), index=df.index).rolling(14).sum()
                df["MFI"] = 100.0 - (100.0 / (1.0 + pos_mf / (neg_mf + 1e-10)))
            else:
                has_volume = False

        if not has_volume:
            for vcol in ("Volume_SMA_20", "Volume_Change_Pct", "Relative_Volume", "VWAP", "OBV", "CMF", "MFI"):
                df[vcol] = np.nan

        # --- 5. Price Action: Gap % ---
        prev_close = close.shift(1)
        df["Gap_Pct"] = ((open_p - prev_close) / (prev_close + 1e-10)) * 100.0

        return df

    @staticmethod
    def calculate_indicators(symbol: str, history_data: Optional[List[Dict]] = None, timeframe: str = "6M") -> Dict[str, Any]:
        """Calculate technical indicators on real Upstox OHLCV bars (or passed history_data)."""
        try:
            has_volume = True
            data_status = "LIVE"
            if history_data is None:
                history_res = StockService.get_stock_history(symbol, timeframe)
                if history_res.get("error") or not history_res.get("data"):
                    return {
                        "error": history_res.get("error") or f"No historical candles available for {symbol}",
                        "data_status": history_res.get("data_status", "DATA UNAVAILABLE"),
                    }
                has_volume = bool(history_res.get("has_volume", True))
                data_status = history_res.get("data_status", "LIVE")
                df = pd.DataFrame(history_res["data"])
            else:
                df = pd.DataFrame(history_data)
                if df.empty:
                    return {"error": "History data list is empty"}
                if "has_volume" in df.columns:
                    has_volume = bool(df["has_volume"].any())

            rename_map = {
                "open": "Open", "high": "High", "low": "Low",
                "close": "Close", "volume": "Volume", "time": "Date",
            }
            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
            if len(df) < 15:
                return {"error": f"Insufficient bars ({len(df)}) to compute reliable indicators for {symbol}. Need >= 15 bars."}

            annualize = 252 if timeframe.upper() in ("1M", "3M", "6M", "1Y", "3Y", "5Y") else 252 * 25
            df = IndicatorService.compute_indicator_dataframe(df, has_volume=has_volume, annualize_bars=annualize)

            last = df.iloc[-1]
            prev = df.iloc[-2]
            close_price = float(last["Close"])

            # Support & Resistance
            recent = df.tail(min(30, len(df)))
            support_30d = float(recent["Low"].min())
            resistance_30d = float(recent["High"].max())

            # Standard Pivot Points using previous completed candle
            p_high, p_low, p_close = float(prev["High"]), float(prev["Low"]), float(prev["Close"])
            pivot = (p_high + p_low + p_close) / 3.0
            r1 = 2.0 * pivot - p_low
            s1 = 2.0 * pivot - p_high
            r2 = pivot + (p_high - p_low)
            s2 = pivot - (p_high - p_low)

            # Fibonacci Retracement
            total_high = float(df["High"].max())
            total_low = float(df["Low"].min())
            diff = total_high - total_low
            fib_levels = {
                "0%": round(total_low, 2),
                "23.6%": round(total_low + 0.236 * diff, 2),
                "38.2%": round(total_low + 0.382 * diff, 2),
                "50.0%": round(total_low + 0.500 * diff, 2),
                "61.8%": round(total_low + 0.618 * diff, 2),
                "78.6%": round(total_low + 0.786 * diff, 2),
                "100%": round(total_high, 2),
            }

            # Breakout detection (excluding current bar from prior 20-bar high/low)
            prior_20 = df.iloc[-21:-1] if len(df) >= 21 else df.iloc[:-1]
            prior_high_20 = float(prior_20["High"].max())
            prior_low_20 = float(prior_20["Low"].min())
            if close_price > prior_high_20:
                breakout_signal = "BULLISH_BREAKOUT"
            elif close_price < prior_low_20:
                breakout_signal = "BEARISH_BREAKDOWN"
            else:
                breakout_signal = "CONSOLIDATION"

            # Trend classification
            sma20 = _clean_val(last.get("SMA_20"))
            sma50 = _clean_val(last.get("SMA_50"))
            if sma20 and sma50:
                if close_price > sma20 > sma50:
                    price_trend = "UPTREND"
                elif close_price < sma20 < sma50:
                    price_trend = "DOWNTREND"
                else:
                    price_trend = "SIDEWAYS"
            else:
                price_trend = "UPTREND" if close_price > float(prev["Close"]) else "DOWNTREND"

            gap_pct = _clean_val(last.get("Gap_Pct"), 2) or 0.0
            gap_type = "GAP_UP" if gap_pct >= 0.4 else ("GAP_DOWN" if gap_pct <= -0.4 else "FLAT")
            candlestick_patterns = _detect_candlestick_patterns(df)

            # Technical rule-based summary (distinct from ML Random Forest!)
            signals: List[str] = []
            buy_score, sell_score = 0.0, 0.0

            rsi_v = _clean_val(last.get("RSI"))
            if rsi_v is not None:
                if rsi_v < 30:
                    signals.append(f"RSI ({rsi_v:.1f}) is Oversold (<30) - Bullish reversal watch")
                    buy_score += 2.0
                elif rsi_v > 70:
                    signals.append(f"RSI ({rsi_v:.1f}) is Overbought (>70) - Pullback watch")
                    sell_score += 2.0
                elif rsi_v > 55:
                    signals.append(f"RSI ({rsi_v:.1f}) reflects positive momentum")
                    buy_score += 0.5
                elif rsi_v < 45:
                    signals.append(f"RSI ({rsi_v:.1f}) reflects weak momentum")
                    sell_score += 0.5

            macd_v = _clean_val(last.get("MACD"))
            macds_v = _clean_val(last.get("MACD_Signal"))
            if macd_v is not None and macds_v is not None:
                if macd_v > macds_v:
                    signals.append("MACD above Signal Line - Bullish momentum")
                    buy_score += 1.5
                else:
                    signals.append("MACD below Signal Line - Bearish momentum")
                    sell_score += 1.5

            st_dir = int(last.get("Supertrend_Dir") or 0)
            if st_dir == 1:
                signals.append("Supertrend is Bullish")
                buy_score += 1.2
            elif st_dir == -1:
                signals.append("Supertrend is Bearish")
                sell_score += 1.2

            bb_u = _clean_val(last.get("BB_Upper"))
            bb_l = _clean_val(last.get("BB_Lower"))
            if bb_u is not None and bb_l is not None:
                if close_price <= bb_l:
                    signals.append("Price near lower Bollinger Band - Potential mean reversion bounce")
                    buy_score += 1.0
                elif close_price >= bb_u:
                    signals.append("Price near upper Bollinger Band - Extended upper band")
                    sell_score += 1.0

            if sma20 and sma50:
                if sma20 > sma50:
                    signals.append("SMA 20 above SMA 50 - Positive medium-term alignment")
                    buy_score += 1.0
                else:
                    signals.append("SMA 20 below SMA 50 - Negative medium-term alignment")
                    sell_score += 1.0

            adx_v = _clean_val(last.get("ADX"))
            if adx_v is not None:
                signals.append(
                    f"ADX ({adx_v:.1f}) indicates {'strong trend' if adx_v > 25 else 'range-bound consolidation'}"
                )

            total_pts = buy_score + sell_score
            if total_pts == 0:
                recommendation, confidence = "HOLD", 50.0
            else:
                ratio = buy_score / total_pts
                if ratio >= 0.78:
                    recommendation, confidence = "STRONG BUY", round(ratio * 100, 1)
                elif ratio >= 0.60:
                    recommendation, confidence = "BUY", round(ratio * 100, 1)
                elif ratio <= 0.22:
                    recommendation, confidence = "STRONG SELL", round((1 - ratio) * 100, 1)
                elif ratio <= 0.40:
                    recommendation, confidence = "SELL", round((1 - ratio) * 100, 1)
                else:
                    recommendation, confidence = "HOLD", round((1 - abs(ratio - 0.5)) * 100, 1)

            atr_val = _clean_val(last.get("ATR")) or (close_price * 0.02)
            entry_low = round(close_price * 0.99, 2)
            entry_high = round(close_price * 1.01, 2)
            if "BUY" in recommendation:
                stop_loss = round(close_price - 2.0 * atr_val, 2)
                target_1 = round(close_price + 2.0 * atr_val, 2)
                target_2 = round(close_price + 4.0 * atr_val, 2)
                expected_return = round(((target_2 - close_price) / close_price) * 100, 1)
            elif "SELL" in recommendation:
                stop_loss = round(close_price + 2.0 * atr_val, 2)
                target_1 = round(close_price - 2.0 * atr_val, 2)
                target_2 = round(close_price - 4.0 * atr_val, 2)
                expected_return = round(((close_price - target_2) / close_price) * 100, 1)
            else:
                stop_loss = round(close_price - 1.5 * atr_val, 2)
                target_1 = round(close_price + 1.5 * atr_val, 2)
                target_2 = round(close_price + 3.0 * atr_val, 2)
                expected_return = round(((target_1 - close_price) / close_price) * 100, 1)

            has_valid_vol = has_volume and _clean_val(last.get("Volume")) is not None

            return {
                "symbol": symbol,
                "close_price": round(close_price, 2),
                "has_volume": has_valid_vol,
                "data_status": data_status,
                "bars_used": len(df),
                "indicators": {
                    "SMA_5": _clean_val(last.get("SMA_5")),
                    "SMA_10": _clean_val(last.get("SMA_10")),
                    "SMA_20": _clean_val(last.get("SMA_20")),
                    "SMA_50": _clean_val(last.get("SMA_50")),
                    "SMA_100": _clean_val(last.get("SMA_100")),
                    "SMA_200": _clean_val(last.get("SMA_200")),
                    "EMA_9": _clean_val(last.get("EMA_9")),
                    "EMA_12": _clean_val(last.get("EMA_12")),
                    "EMA_20": _clean_val(last.get("EMA_20")),
                    "EMA_26": _clean_val(last.get("EMA_26")),
                    "EMA_50": _clean_val(last.get("EMA_50")),
                    "EMA_200": _clean_val(last.get("EMA_200")),
                    "RSI": _clean_val(last.get("RSI")),
                    "Stoch_RSI": _clean_val(last.get("Stoch_RSI"), 3),
                    "Stoch_K": _clean_val(last.get("Stoch_K")),
                    "Stoch_D": _clean_val(last.get("Stoch_D")),
                    "MACD": _clean_val(last.get("MACD")),
                    "MACD_Signal": _clean_val(last.get("MACD_Signal")),
                    "MACD_Hist": _clean_val(last.get("MACD_Hist")),
                    "ADX": _clean_val(last.get("ADX")),
                    "Plus_DI": _clean_val(last.get("Plus_DI")),
                    "Minus_DI": _clean_val(last.get("Minus_DI")),
                    "Supertrend": _clean_val(last.get("Supertrend")),
                    "Supertrend_Direction": "BULLISH" if st_dir == 1 else ("BEARISH" if st_dir == -1 else "NEUTRAL"),
                    "Ichimoku_Conv": _clean_val(last.get("Ichimoku_Conv")),
                    "Ichimoku_Base": _clean_val(last.get("Ichimoku_Base")),
                    "Ichimoku_Span_A": _clean_val(last.get("Ichimoku_Span_A")),
                    "Ichimoku_Span_B": _clean_val(last.get("Ichimoku_Span_B")),
                    "BB_Upper": _clean_val(last.get("BB_Upper")),
                    "BB_Middle": _clean_val(last.get("BB_Middle")),
                    "BB_Lower": _clean_val(last.get("BB_Lower")),
                    "BB_Width": _clean_val(last.get("BB_Width"), 4),
                    "Keltner_Upper": _clean_val(last.get("Keltner_Upper")),
                    "Keltner_Middle": _clean_val(last.get("Keltner_Middle")),
                    "Keltner_Lower": _clean_val(last.get("Keltner_Lower")),
                    "ATR": _clean_val(last.get("ATR")),
                    "Historical_Volatility": _clean_val(last.get("Historical_Vol_20")),
                    "Std_Dev_20": _clean_val(last.get("Std_Dev_20")),
                    "CCI": _clean_val(last.get("CCI")),
                    "ROC": _clean_val(last.get("ROC")),
                    "Momentum": _clean_val(last.get("Momentum")),
                    "Williams_R": _clean_val(last.get("Williams_R")),
                    # Volume indicators (None when index has no valid volume)
                    "Volume": int(last["Volume"]) if has_valid_vol else None,
                    "Volume_SMA_20": _clean_val(last.get("Volume_SMA_20"), 0) if has_valid_vol else None,
                    "Volume_Change_Pct": _clean_val(last.get("Volume_Change_Pct")) if has_valid_vol else None,
                    "Relative_Volume": _clean_val(last.get("Relative_Volume")) if has_valid_vol else None,
                    "VWAP": _clean_val(last.get("VWAP")) if has_valid_vol else None,
                    "OBV": _clean_val(last.get("OBV"), 0) if has_valid_vol else None,
                    "CMF": _clean_val(last.get("CMF"), 3) if has_valid_vol else None,
                    "MFI": _clean_val(last.get("MFI")) if has_valid_vol else None,
                },
                "price_action": {
                    "price_trend": price_trend,
                    "breakout_signal": breakout_signal,
                    "candlestick_patterns": candlestick_patterns,
                    "gap_percent": gap_pct,
                    "gap_type": gap_type,
                },
                "levels": {
                    "support_30d": round(support_30d, 2),
                    "resistance_30d": round(resistance_30d, 2),
                    "pivot_points": {
                        "PP": round(pivot, 2),
                        "R1": round(r1, 2),
                        "S1": round(s1, 2),
                        "R2": round(r2, 2),
                        "S2": round(s2, 2),
                    },
                    "fibonacci_retracement": fib_levels,
                },
                "signal": {
                    "recommendation": recommendation,
                    "confidence": confidence,
                    "entry_range": f"₹{entry_low} - ₹{entry_high}",
                    "stop_loss": stop_loss,
                    "target_1": target_1,
                    "target_2": target_2,
                    "expected_return": expected_return,
                    "reasons": signals,
                },
            }
        except Exception as e:
            return {"error": f"Failed to calculate indicators for {symbol}: {str(e)}"}
