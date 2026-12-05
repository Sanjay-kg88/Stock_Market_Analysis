from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from backend.server.database.mongodb import db
from backend.server.services.fno_service import FnoService
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))


class IndiaVixService:
    """
    India VIX Volatility Intelligence backed strictly by Upstox data.
    Explicitly separates Implied Volatility (India VIX = 30-day forward NIFTY 50 IV)
    from Realized Historical Volatility (annualized NIFTY 50 return std dev).
    """

    @staticmethod
    def _classify_regime(vix_val: float) -> Dict[str, str]:
        if vix_val <= 13.0:
            return {
                "regime": "LOW",
                "status": "LOW",
                "description": "India VIX is low (<=13). Market sentiment is calm/complacent with low near-term implied swings.",
            }
        if vix_val <= 18.0:
            return {
                "regime": "MODERATE",
                "status": "NORMAL",
                "description": "India VIX is in a moderate/healthy range (13-18). Standard equity and swing risk parameters apply.",
            }
        if vix_val <= 25.0:
            return {
                "regime": "HIGH",
                "status": "HIGH",
                "description": "India VIX is elevated (18-25). Uncertainty is rising; expect wider intraday swings and consider hedges.",
            }
        return {
            "regime": "EXTREME",
            "status": "EXTREME",
            "description": "India VIX indicates extreme fear (>25). Significant downside risk and heightened volatility expected.",
        }

    @staticmethod
    def get_vix_data() -> Dict[str, Any]:
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "vix_value": None,
                "change": None,
                "change_percent": None,
                "status": auth.get("status", "API_DISCONNECTED"),
                "regime": "UNAVAILABLE",
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "description": auth.get("error") or "Upstox credentials required for live India VIX.",
                "provider": "Upstox",
            }

        profile = StockService.get_stock_profile(Config.INDIA_VIX_KEY)
        if "error" in profile or not profile.get("live_price"):
            # Fall back to latest daily candle if quote endpoint omits index
            hist = StockService.get_stock_history(Config.INDIA_VIX_KEY, "1M")
            candles = hist.get("data", [])
            if not candles:
                return {
                    "vix_value": None,
                    "status": "DATA_UNAVAILABLE",
                    "regime": "UNAVAILABLE",
                    "data_status": profile.get("data_status", "DATA UNAVAILABLE"),
                    "description": profile.get("error") or "India VIX quote unavailable from Upstox.",
                    "provider": "Upstox",
                }
            last = candles[-1]
            prev = candles[-2] if len(candles) > 1 else last
            vix_val = float(last["close"])
            prev_close = float(prev["close"])
            chg = round(vix_val - prev_close, 2)
            pct = round((chg / prev_close) * 100, 2) if prev_close else 0.0
            cls_info = IndiaVixService._classify_regime(vix_val)
            return {
                "vix_value": round(vix_val, 2),
                "open": round(float(last["open"]), 2),
                "high": round(float(last["high"]), 2),
                "low": round(float(last["low"]), 2),
                "prev_close": round(prev_close, 2),
                "change": chg,
                "change_percent": pct,
                "regime": cls_info["regime"],
                "status": cls_info["status"],
                "description": cls_info["description"],
                "timestamp": last.get("iso_time") or last.get("date_str"),
                "data_status": hist.get("data_status", auth.get("status", "LIVE")),
                "provider": "Upstox",
            }

        vix_val = float(profile["live_price"])
        cls_info = IndiaVixService._classify_regime(vix_val)
        return {
            "vix_value": round(vix_val, 2),
            "open": profile.get("open"),
            "high": profile.get("day_high"),
            "low": profile.get("day_low"),
            "prev_close": profile.get("previous_close"),
            "change": profile.get("price_change"),
            "change_percent": profile.get("price_change_percent"),
            "regime": cls_info["regime"],
            "status": cls_info["status"],
            "description": cls_info["description"],
            "timestamp": profile.get("exchange_timestamp") or profile.get("last_updated"),
            "data_status": profile.get("data_status", "LIVE"),
            "provider": "Upstox",
        }

    @staticmethod
    def get_vix_correlation(days: int = 30) -> Dict[str, Any]:
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "correlation": None,
                "days": days,
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "advice": auth.get("error") or "Connect Upstox to compute live India VIX vs NIFTY 50 correlation.",
            }

        vix_hist = StockService.get_stock_history(Config.INDIA_VIX_KEY, "3M").get("data", [])
        nifty_hist = StockService.get_stock_history(Config.NIFTY_50_KEY, "3M").get("data", [])
        if not vix_hist or not nifty_hist:
            return {"correlation": None, "days": days, "data_status": "DATA UNAVAILABLE", "advice": "Insufficient Upstox candles for correlation."}

        v_df = pd.DataFrame(vix_hist)[["date_str", "close"]].rename(columns={"close": "VIX"}).drop_duplicates("date_str").set_index("date_str")
        n_df = pd.DataFrame(nifty_hist)[["date_str", "close"]].rename(columns={"close": "Nifty"}).drop_duplicates("date_str").set_index("date_str")
        df = v_df.join(n_df, how="inner").dropna().tail(days)
        if len(df) < 5:
            return {"correlation": None, "days": days, "data_status": "DATA UNAVAILABLE", "advice": "Fewer than 5 aligned trading sessions available."}

        corr_levels = float(df["VIX"].corr(df["Nifty"]))
        returns_df = df.pct_change().dropna()
        corr_returns = float(returns_df["VIX"].corr(returns_df["Nifty"])) if len(returns_df) >= 5 else corr_levels

        advice = (
            "Strong inverse relationship confirmed: rising VIX coincides with NIFTY 50 weakness."
            if corr_levels < -0.45
            else "Moderate/weak correlation over this window; monitor stock-specific catalysts alongside macro hedges."
        )
        return {
            "correlation": round(corr_levels, 3),
            "return_correlation": round(corr_returns, 3),
            "days": len(df),
            "advice": advice,
            "data_status": auth.get("status", "LIVE"),
        }

    @staticmethod
    def get_vix_full_analytics() -> Dict[str, Any]:
        vix_data = IndiaVixService.get_vix_data()
        auth = UpstoxAuthService.get_status()

        if not auth.get("authenticated") or vix_data.get("vix_value") is None:
            return {
                "data_status": vix_data.get("data_status", "API_DISCONNECTED"),
                "provider": "Upstox",
                "error": vix_data.get("description"),
                "vix_details": {
                    "value": None,
                    "change": None,
                    "change_percent": None,
                    "open": None,
                    "high": None,
                    "low": None,
                    "prev_close": None,
                    "weekly_high": None,
                    "weekly_low": None,
                    "high_52w": None,
                    "low_52w": None,
                    "status": "UNAVAILABLE",
                    "regime": "UNAVAILABLE",
                    "description": vix_data.get("description"),
                    "timestamp": None,
                },
                "fear_greed": {"score": None, "label": "UNAVAILABLE"},
                "volatility_comparison": None,
                "spike_detection": None,
                "vix_trend": None,
                "vix_forecast": [],
                "correlations": {"matrix": {}, "rolling": []},
                "sector_heatmap": [],
                "options_analytics": None,
                "hedging_engine": [],
                "risk_engine": None,
                "event_calendar": [],
                "volatility_timeline": _CRISIS_BENCHMARKS,
                "history": [],
                "intraday": [],
                "overlay": [],
            }

        vix_val = float(vix_data["vix_value"])
        vix_chg = float(vix_data.get("change") or 0.0)
        vix_chg_pct = float(vix_data.get("change_percent") or 0.0)

        # Fetch 1Y daily & intraday VIX candles
        hist_1y = StockService.get_stock_history(Config.INDIA_VIX_KEY, "1Y").get("data", [])
        intraday_vix = StockService.get_stock_history(Config.INDIA_VIX_KEY, "5m").get("data", [])

        # Persist daily VIX history in MongoDB
        IndiaVixService._cache_vix_db(hist_1y)

        open_val = vix_data.get("open")
        high_val = vix_data.get("high")
        low_val = vix_data.get("low")
        prev_close = vix_data.get("prev_close")
        high_weekly, low_weekly = high_val, low_val
        high_52w, low_52w = high_val, low_val
        history_records = []
        spike_info = {"spike_detected": False, "z_score": 0.0, "daily_change_pct": vix_chg_pct, "message": "Normal volatility movement"}
        vix_trend = {"direction": "STABLE", "sma_5": None, "sma_20": None}

        if hist_1y:
            vdf = pd.DataFrame(hist_1y)
            high_52w = round(float(vdf["high"].max()), 2)
            low_52w = round(float(vdf["low"].min()), 2)
            last5 = vdf.tail(5)
            high_weekly = round(float(last5["high"].max()), 2)
            low_weekly = round(float(last5["low"].min()), 2)
            if not open_val:
                open_val = round(float(vdf.iloc[-1]["open"]), 2)
            if not high_val:
                high_val = round(float(vdf.iloc[-1]["high"]), 2)
            if not low_val:
                low_val = round(float(vdf.iloc[-1]["low"]), 2)
            if not prev_close and len(vdf) > 1:
                prev_close = round(float(vdf.iloc[-2]["close"]), 2)

            for row in hist_1y[-180:]:
                history_records.append({"time": row["date_str"], "value": round(float(row["close"]), 2)})

            closes = vdf["close"].astype(float)
            sma5 = float(closes.tail(5).mean()) if len(closes) >= 5 else vix_val
            sma20 = float(closes.tail(20).mean()) if len(closes) >= 20 else vix_val
            vix_trend = {
                "direction": "RISING" if sma5 > sma20 * 1.03 else ("FALLING" if sma5 < sma20 * 0.97 else "STABLE"),
                "sma_5": round(sma5, 2),
                "sma_20": round(sma20, 2),
            }
            if len(closes) >= 20:
                mean20 = float(closes.tail(20).mean())
                std20 = float(closes.tail(20).std()) or 0.5
                z = (vix_val - mean20) / std20
                spike_detected = z >= 1.8 or vix_chg_pct >= 8.0
                spike_info = {
                    "spike_detected": bool(spike_detected),
                    "z_score": round(float(z), 2),
                    "daily_change_pct": round(vix_chg_pct, 2),
                    "message": "Volatility spike detected! Elevated tail-risk hedging demand." if spike_detected else "No abnormal VIX spike detected.",
                }

        # Realized Historical Volatility of NIFTY 50 vs Implied Volatility (India VIX)
        nifty_1y = StockService.get_stock_history(Config.NIFTY_50_KEY, "1Y").get("data", [])
        nifty_spot = float(nifty_1y[-1]["close"]) if nifty_1y else None
        realized_vol_20d = None
        if len(nifty_1y) >= 21:
            n_closes = pd.Series([float(c["close"]) for c in nifty_1y])
            log_rets = np.log(n_closes / n_closes.shift(1)).dropna()
            realized_vol_20d = round(float(log_rets.tail(20).std() * np.sqrt(252) * 100.0), 2)

        vol_comparison = {
            "implied_volatility_vix": round(vix_val, 2),
            "realized_historical_vol_20d": realized_vol_20d,
            "iv_rv_spread": round(vix_val - realized_vol_20d, 2) if realized_vol_20d is not None else None,
            "note": "India VIX measures 30-day forward implied volatility from NIFTY options; Realized HV measures past 20-day NIFTY log-return volatility.",
        }

        # Fear & Greed score derived transparently from VIX level (10->95 greed, 30->10 fear)
        fg_score = round(max(5.0, min(95.0, 100.0 - (vix_val - 10.0) * 4.5)), 1)
        fg_label = (
            "EXTREME FEAR" if fg_score < 20 else
            "FEAR" if fg_score < 40 else
            "NEUTRAL" if fg_score < 60 else
            "GREED" if fg_score < 80 else "EXTREME GREED"
        )

        # Correlation Matrix + Rolling VIX-NIFTY correlation from real Upstox candles
        corr_matrix, rolling_corr, overlay_data = IndiaVixService._compute_real_correlations()

        # Real Sector Performance from Upstox Sectoral Indices
        sector_heatmap = IndiaVixService._fetch_sector_heatmap()

        # Real NIFTY Option Chain summary (PCR, Max Pain, OI) + Expected Move from India VIX
        options_data = IndiaVixService._build_options_analytics(vix_val, nifty_spot, high_52w, low_52w)

        # Hedging guidance based strictly on VIX regime
        strategies = IndiaVixService._get_hedging_strategies(vix_val)

        # Risk score derived deterministically from VIX + IV/RV spread
        risk_score = round(max(5.0, min(99.0, 30.0 + (vix_val - 11.0) * 3.4)), 1)
        risk_level = "LOW" if risk_score < 30 else ("MEDIUM" if risk_score < 60 else ("HIGH" if risk_score < 80 else "CRITICAL"))
        risk_data = {
            "score": risk_score,
            "level": risk_level,
            "stress_test_drawdown": f"-{round(2.5 + vix_val * 0.4, 1)}%",
        }

        return {
            "data_status": vix_data.get("data_status", "LIVE"),
            "provider": "Upstox",
            "vix_details": {
                "value": round(vix_val, 2),
                "change": round(vix_chg, 2),
                "change_percent": round(vix_chg_pct, 2),
                "open": open_val,
                "high": high_val,
                "low": low_val,
                "prev_close": prev_close,
                "weekly_high": high_weekly,
                "weekly_low": low_weekly,
                "high_52w": high_52w,
                "low_52w": low_52w,
                "status": vix_data["status"],
                "regime": vix_data["regime"],
                "description": vix_data["description"],
                "timestamp": vix_data.get("timestamp"),
            },
            "fear_greed": {"score": fg_score, "label": fg_label},
            "volatility_comparison": vol_comparison,
            "spike_detection": spike_info,
            "vix_trend": vix_trend,
            "correlations": {"matrix": corr_matrix, "rolling": rolling_corr},
            "sector_heatmap": sector_heatmap,
            "options_analytics": options_data,
            "hedging_engine": strategies,
            "risk_engine": risk_data,
            "volatility_timeline": [
                *_CRISIS_BENCHMARKS,
                {
                    "event": f"Current Market ({datetime.now(IST).strftime('%b %Y')})",
                    "vix_peak": round(vix_val, 2),
                    "status": vix_data["regime"],
                    "recovery_days": "-",
                    "description": vix_data["description"],
                },
            ],
            "history": history_records,
            "intraday": [{"time": c["iso_time"], "value": round(float(c["close"]), 2)} for c in intraday_vix],
            "overlay": overlay_data,
        }

    @staticmethod
    def _compute_real_correlations():
        idx_map = {
            "INDIA_VIX": Config.INDIA_VIX_KEY,
            "NIFTY_50": Config.NIFTY_50_KEY,
            "BANKNIFTY": Config.BANK_NIFTY_KEY,
            "SENSEX": Config.SENSEX_KEY,
            "FINNIFTY": Config.FINNIFTY_KEY,
            "NIFTY_IT": Config.NIFTY_IT_KEY,
        }
        series = {}
        for name, key in idx_map.items():
            candles = StockService.get_stock_history(key, "3M").get("data", [])
            if candles:
                s = pd.DataFrame(candles).drop_duplicates("date_str").set_index("date_str")["close"].astype(float)
                series[name] = s

        if "INDIA_VIX" not in series or "NIFTY_50" not in series:
            return {}, [], []

        df = pd.DataFrame(series).dropna()
        if len(df) < 10:
            return {}, [], []

        corr_df = df.tail(30).corr()
        matrix = {}
        for c1 in corr_df.columns:
            matrix[c1] = {c2: round(float(corr_df.loc[c1, c2]), 3) for c2 in corr_df.columns if not pd.isna(corr_df.loc[c1, c2])}

        # Rolling 10-day correlation between VIX and NIFTY 50
        rolling = []
        roll_s = df["INDIA_VIX"].rolling(10).corr(df["NIFTY_50"]).dropna().tail(30)
        for dt_str, val in roll_s.items():
            rolling.append({"time": dt_str, "correlation": round(float(val), 3)})

        # Overlay last 30 trading days
        overlay = []
        for dt_str, row in df.tail(30).iterrows():
            overlay.append({
                "time": dt_str,
                "nifty": round(float(row["NIFTY_50"]), 2),
                "vix": round(float(row["INDIA_VIX"]), 2),
            })
        return matrix, rolling, overlay

    @staticmethod
    def _fetch_sector_heatmap() -> List[Dict]:
        sector_keys = [
            ("IT", "NSE_INDEX|Nifty IT"),
            ("Banking", "NSE_INDEX|Nifty Bank"),
            ("Fin Service", "NSE_INDEX|Nifty Fin Service"),
            ("Auto", "NSE_INDEX|Nifty Auto"),
            ("Pharma", "NSE_INDEX|Nifty Pharma"),
            ("Metal", "NSE_INDEX|Nifty Metal"),
            ("Energy", "NSE_INDEX|Nifty Energy"),
            ("FMCG", "NSE_INDEX|Nifty FMCG"),
            ("Realty", "NSE_INDEX|Nifty Realty"),
            ("PSU Bank", "NSE_INDEX|Nifty PSU Bank"),
        ]
        batch = StockService.get_batch_quotes([k for _, k in sector_keys]).get("quotes", {})
        heatmap = []
        for label, key in sector_keys:
            q = batch.get(key) or {}
            if q.get("live_price"):
                heatmap.append({
                    "sector": label,
                    "value": q.get("live_price"),
                    "change_percent": q.get("price_change_percent", 0.0),
                })
        return heatmap

    @staticmethod
    def _build_options_analytics(vix_val: float, nifty_spot: Optional[float], high_52w: Optional[float], low_52w: Optional[float]) -> Dict[str, Any]:
        chain = FnoService.get_option_chain("NIFTY", strike_window=15)
        summary = chain.get("summary") or {}
        spot = chain.get("spot_price") or nifty_spot

        iv_rank = None
        if high_52w and low_52w and high_52w > low_52w:
            iv_rank = round(max(0.0, min(100.0, ((vix_val - low_52w) / (high_52w - low_52w)) * 100.0)), 2)

        expected_move = None
        if spot:
            expected_move = {
                "underlying_price": round(float(spot), 2),
                "daily": round(float(spot) * (vix_val / 100.0) * (1 / 365.0) ** 0.5, 2),
                "weekly": round(float(spot) * (vix_val / 100.0) * (7 / 365.0) ** 0.5, 2),
                "monthly": round(float(spot) * (vix_val / 100.0) * (30 / 365.0) ** 0.5, 2),
            }

        return {
            "pcr": summary.get("pcr"),
            "max_pain": summary.get("max_pain"),
            "call_oi": summary.get("total_call_oi"),
            "put_oi": summary.get("total_put_oi"),
            "call_oi_change": summary.get("total_call_oi_change"),
            "put_oi_change": summary.get("total_put_oi_change"),
            "expiry_date": chain.get("expiry_date"),
            "iv_rank": iv_rank,
            "expected_move": expected_move,
            "data_status": chain.get("data_status", "LIVE"),
        }

    @staticmethod
    def _get_hedging_strategies(vix_val: float) -> List[Dict[str, str]]:
        if vix_val <= 13.0:
            return [
                {"name": "Protective Put Hedge", "risk": "Limited (Low Premium)", "reward": "Downside Protection", "condition": "Low VIX: Options are relatively inexpensive for tail hedging"},
                {"name": "Bull Call Debit Spread", "risk": "Limited (Net Debit)", "reward": "Capped Upside", "condition": "Low Volatility Directional Setup"},
            ]
        if vix_val <= 18.0:
            return [
                {"name": "Iron Condor", "risk": "Defined Wings", "reward": "Limited Credit", "condition": "Moderate VIX: Range-bound market environment"},
                {"name": "Covered Call", "risk": "Underlying Holding", "reward": "Premium Yield", "condition": "Moderate Volatility Income Overlay"},
            ]
        if vix_val <= 25.0:
            return [
                {"name": "Bear Put Spread", "risk": "Limited", "reward": "Defined Downside", "condition": "Elevated VIX: Rising uncertainty"},
                {"name": "Collar Hedge", "risk": "Capped Upside", "reward": "Protected Floor", "condition": "High Volatility Portfolio Protection"},
            ]
        return [
            {"name": "Long Protective Put", "risk": "Premium Paid", "reward": "Uncapped Hedge", "condition": "Extreme Fear: Capital preservation priority"},
            {"name": "Reduced Leverage / Cash Buffer", "risk": "Minimal", "reward": "Drawdown Control", "condition": "Extreme VIX Regime (>25)"},
        ]

    @staticmethod
    def _cache_vix_db(candles: List[Dict]):
        if db.india_vix_history is None or not candles:
            return
        try:
            from pymongo import UpdateOne
            ops = [
                UpdateOne(
                    {"interval": "1D", "timestamp": c["time"]},
                    {"$set": {**c, "interval": "1D", "timestamp": c["time"]}},
                    upsert=True,
                )
                for c in candles[-180:]
            ]
            if ops:
                db.india_vix_history.bulk_write(ops, ordered=False)
        except Exception:
            pass


_CRISIS_BENCHMARKS = [
    {"event": "COVID-19 Crash (March 2020)", "vix_peak": 86.63, "status": "PANIC CRASH", "recovery_days": 120, "description": "Global lockdown triggered record volatility surge"},
    {"event": "2008 Financial Crisis (Oct 2008)", "vix_peak": 56.84, "status": "SYSTEMIC STRESS", "recovery_days": 210, "description": "Global banking crisis liquidation"},
    {"event": "Russia-Ukraine War (Feb 2022)", "vix_peak": 33.90, "status": "GEOPOLITICAL SPIKE", "recovery_days": 45, "description": "Commodity & energy shock"},
    {"event": "2024 General Election Results", "vix_peak": 31.71, "status": "EVENT VOLATILITY", "recovery_days": 15, "description": "Intraday election outcome swing"},
]
