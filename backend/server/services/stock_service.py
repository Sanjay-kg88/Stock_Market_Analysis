from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import pandas as pd
from backend.server.database.mongodb import db
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService

IST = timezone(timedelta(hours=5, minutes=30))

# TradingView / UI timeframe -> Upstox V3 unit/interval/lookback mapping
TIMEFRAME_CONFIG = {
    "1M_INTRA": {"mode": "intraday", "unit": "minutes", "interval": 1, "days": 2},
    "1m": {"mode": "intraday", "unit": "minutes", "interval": 1, "days": 3},
    "5m": {"mode": "intraday", "unit": "minutes", "interval": 5, "days": 5},
    "10m": {"mode": "aggregate_5m_to_10m", "unit": "minutes", "interval": 5, "days": 7},
    "15m": {"mode": "intraday_plus_hist", "unit": "minutes", "interval": 15, "days": 15},
    "30m": {"mode": "intraday_plus_hist", "unit": "minutes", "interval": 30, "days": 30},
    "1h": {"mode": "intraday_plus_hist", "unit": "hours", "interval": 1, "days": 60},
    "1D": {"mode": "intraday_plus_hist", "unit": "minutes", "interval": 5, "days": 2},
    "1W": {"mode": "intraday_plus_hist", "unit": "minutes", "interval": 15, "days": 7},
    "1M": {"mode": "historical", "unit": "days", "interval": 1, "days": 35},
    "3M": {"mode": "historical", "unit": "days", "interval": 1, "days": 95},
    "6M": {"mode": "historical", "unit": "days", "interval": 1, "days": 190},
    "1Y": {"mode": "historical", "unit": "days", "interval": 1, "days": 370},
    "3Y": {"mode": "historical", "unit": "days", "interval": 1, "days": 1100},
    "5Y": {"mode": "historical", "unit": "days", "interval": 1, "days": 1830},
    "1W_CANDLE": {"mode": "historical", "unit": "weeks", "interval": 1, "days": 730},
    "1MO_CANDLE": {"mode": "historical", "unit": "months", "interval": 1, "days": 3650},
    "MAX": {"mode": "historical", "unit": "weeks", "interval": 1, "days": 3650},
}


class StockService:
    @staticmethod
    def resolve_symbol(symbol: str) -> str:
        rec = InstrumentService.resolve_instrument(symbol)
        if rec:
            return rec.get("legacy_symbol") or rec.get("trading_symbol") or symbol
        return (symbol or "RELIANCE.NS").upper().strip()

    @staticmethod
    def resolve_instrument(symbol: str) -> Optional[Dict]:
        return InstrumentService.resolve_instrument(symbol)

    @staticmethod
    def _compute_data_status(auth_state: Dict, ws_quote: Optional[Dict] = None, exchange_ts: Optional[str] = None) -> str:
        if not auth_state.get("authenticated"):
            return auth_state.get("status", "API_DISCONNECTED")

        market_open = auth_state.get("market_open")
        if market_open is False:
            return "MARKET CLOSED"

        # Check staleness during open market hours (> 180s old exchange/tick timestamp)
        if ws_quote and ws_quote.get("received_epoch"):
            age = time_now_diff(ws_quote["received_epoch"])
            if age > 180 and market_open:
                return "STALE DATA"
            return "LIVE"

        if exchange_ts:
            try:
                dt = datetime.fromisoformat(str(exchange_ts).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=IST)
                age = (datetime.now(IST) - dt.astimezone(IST)).total_seconds()
                if age > 300 and market_open:
                    return "STALE DATA"
                if age > 90 and market_open:
                    return "DELAYED"
            except Exception:
                pass

        return "LIVE" if market_open else "MARKET CLOSED"

    @staticmethod
    def get_batch_quotes(symbols_or_keys: List[str]) -> Dict[str, Any]:
        """Fetch quotes for multiple symbols/keys in one Upstox batch call, merged with WS live cache."""
        auth = UpstoxAuthService.get_status()
        resolved_map: Dict[str, Dict] = {}
        keys: List[str] = []

        for s in symbols_or_keys:
            rec = InstrumentService.resolve_instrument(s)
            if rec:
                resolved_map[s] = rec
                keys.append(rec["instrument_key"])

        if not keys:
            return {"ok": False, "quotes": {}, "data_status": "DATA UNAVAILABLE", "error": "No supported Upstox instruments matched."}

        # Check live WS quotes first
        ws_hits: Dict[str, Dict] = {}
        missing_keys: List[str] = []
        for k in dict.fromkeys(keys):
            wq = UpstoxWebSocketService.get_live_quote(k)
            if wq and wq.get("live_price", 0) > 0:
                ws_hits[k] = wq
            else:
                missing_keys.append(k)

        rest_by_token: Dict[str, Dict] = {}
        rest_error = None
        if auth.get("authenticated") and missing_keys:
            q_res = UpstoxClientService.get_full_quotes(missing_keys)
            if q_res.get("ok"):
                for rkey, rval in (q_res.get("data") or {}).items():
                    tok = rval.get("instrument_token") or rkey
                    rest_by_token[tok] = rval
                    rest_by_token[rkey] = rval
            else:
                rest_error = q_res.get("error")

        out_quotes: Dict[str, Dict] = {}
        for orig, rec in resolved_map.items():
            key = rec["instrument_key"]
            if key in ws_hits:
                wq = ws_hits[key]
                out_quotes[orig] = {
                    **wq,
                    "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                    "trading_symbol": rec.get("trading_symbol"),
                    "name": rec.get("name"),
                    "exchange": rec.get("exchange"),
                    "segment": rec.get("segment"),
                    "sector": rec.get("sector"),
                    "data_status": StockService._compute_data_status(auth, ws_quote=wq, exchange_ts=wq.get("exchange_timestamp")),
                    "source": "Upstox_WS_V3",
                }
            elif key in rest_by_token:
                out_quotes[orig] = StockService._normalize_rest_quote(rec, rest_by_token[key], auth)
            else:
                out_quotes[orig] = {
                    "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                    "instrument_key": key,
                    "name": rec.get("name"),
                    "data_status": auth.get("status", "API_DISCONNECTED") if not auth.get("authenticated") else "DATA UNAVAILABLE",
                    "error": auth.get("error") or rest_error or "Quote unavailable from Upstox.",
                    "provider": "Upstox",
                }

        return {
            "ok": auth.get("authenticated", False),
            "quotes": out_quotes,
            "data_status": auth.get("status", "API_DISCONNECTED"),
            "provider": "Upstox",
            "error": auth.get("error") or rest_error,
        }

    @staticmethod
    def _normalize_rest_quote(rec: Dict, q: Dict, auth: Dict) -> Dict:
        key = rec["instrument_key"]
        is_index = key.startswith("NSE_INDEX|") or key.startswith("BSE_INDEX|")
        ohlc = q.get("ohlc") or {}
        ltp = float(q.get("last_price") or ohlc.get("close") or 0.0)
        prev_close = float(ohlc.get("close") or 0.0)
        net_chg = q.get("net_change")
        if net_chg is not None and ltp > 0 and prev_close > 0:
            # In Upstox /v2/market-quote/quotes, ohlc.close is previous day close during live session or day close
            pass
        if net_chg is None:
            net_chg = round(ltp - prev_close, 2) if (ltp > 0 and prev_close > 0) else 0.0
        else:
            net_chg = round(float(net_chg), 2)
            if prev_close <= 0 and ltp > 0:
                prev_close = round(ltp - net_chg, 2)
            elif ltp > 0 and abs((ltp - prev_close) - net_chg) > 0.05:
                # Reconstruct exact previous close from ltp - net_change when ohlc.close holds today's close
                prev_close = round(ltp - net_chg, 2)

        pct_chg = round((net_chg / prev_close) * 100, 2) if prev_close > 0 else 0.0

        vol_raw = q.get("volume")
        has_volume = not (is_index and (vol_raw is None or int(vol_raw) <= 0))
        volume = int(vol_raw) if (vol_raw is not None and has_volume) else None

        ts_raw = q.get("timestamp")
        exchange_ts = None
        if ts_raw:
            try:
                if str(ts_raw).isdigit():
                    exchange_ts = datetime.fromtimestamp(int(ts_raw) / 1000.0, tz=IST).isoformat()
                else:
                    exchange_ts = str(ts_raw)
            except Exception:
                exchange_ts = str(ts_raw)

        depth_raw = q.get("depth")
        depth = None
        if isinstance(depth_raw, dict) and (depth_raw.get("buy") or depth_raw.get("sell")):
            depth = {
                "buy": depth_raw.get("buy", [])[:5],
                "sell": depth_raw.get("sell", [])[:5],
            }

        return {
            "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
            "trading_symbol": rec.get("trading_symbol"),
            "instrument_key": key,
            "name": rec.get("name"),
            "exchange": rec.get("exchange"),
            "segment": rec.get("segment"),
            "sector": rec.get("sector", "Equities"),
            "industry": rec.get("instrument_type", "EQ"),
            "currency": "INR",
            "live_price": round(ltp, 2),
            "open": round(float(ohlc.get("open") or 0.0), 2),
            "day_high": round(float(ohlc.get("high") or 0.0), 2),
            "day_low": round(float(ohlc.get("low") or 0.0), 2),
            "previous_close": round(prev_close, 2),
            "price_change": net_chg,
            "price_change_percent": pct_chg,
            "volume": volume,
            "has_volume": has_volume,
            "average_price": round(float(q.get("average_price") or 0.0), 2),
            "oi": int(q.get("oi") or 0),
            "total_buy_quantity": int(q.get("total_buy_quantity") or 0),
            "total_sell_quantity": int(q.get("total_sell_quantity") or 0),
            "lower_circuit_limit": q.get("lower_circuit_limit"),
            "upper_circuit_limit": q.get("upper_circuit_limit"),
            "depth": depth,
            "exchange_timestamp": exchange_ts,
            "last_updated": datetime.now(IST).isoformat(),
            "data_status": StockService._compute_data_status(auth, exchange_ts=exchange_ts),
            "provider": "Upstox",
            "nse_live": auth.get("market_open", False),
            "source": "Upstox_REST",
        }

    @staticmethod
    def get_stock_profile(symbol: str) -> Dict[str, Any]:
        """
        Fetch full live market quote & instrument metadata from Upstox.
        Never generates dummy/random prices.
        """
        rec = InstrumentService.resolve_instrument(symbol)
        if not rec:
            return {
                "error": f"Instrument '{symbol}' was not found in Upstox NSE/BSE instrument master.",
                "symbol": symbol,
                "data_status": "DATA UNAVAILABLE",
                "provider": "Upstox",
            }

        key = rec["instrument_key"]
        auth = UpstoxAuthService.get_status()

        # Dynamically subscribe active symbol to WebSocket V3 feed
        if auth.get("authenticated"):
            UpstoxWebSocketService.subscribe([key], mode="full")

        ws_quote = UpstoxWebSocketService.get_live_quote(key)

        if not auth.get("authenticated"):
            return {
                "error": auth.get("error") or "Upstox credentials are missing or invalid.",
                "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                "trading_symbol": rec.get("trading_symbol"),
                "instrument_key": key,
                "name": rec.get("name"),
                "exchange": rec.get("exchange"),
                "segment": rec.get("segment"),
                "sector": rec.get("sector"),
                "currency": "INR",
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "provider": "Upstox",
            }

        # Fetch REST full quote for complete OHLC, depth, circuit limits, volume
        res = UpstoxClientService.get_full_quotes([key])
        if res.get("ok") and isinstance(res.get("data"), dict) and res["data"]:
            raw_q = next(iter(res["data"].values()))
            profile = StockService._normalize_rest_quote(rec, raw_q, auth)
            # Overlay freshest WS tick if newer
            if ws_quote and ws_quote.get("live_price", 0) > 0:
                profile["live_price"] = round(ws_quote["live_price"], 2)
                if ws_quote.get("previous_close", 0) > 0:
                    profile["previous_close"] = round(ws_quote["previous_close"], 2)
                if profile["previous_close"] > 0:
                    chg = profile["live_price"] - profile["previous_close"]
                    profile["price_change"] = round(chg, 2)
                    profile["price_change_percent"] = round((chg / profile["previous_close"]) * 100, 2)
                if ws_quote.get("depth"):
                    profile["depth"] = ws_quote["depth"]
                if ws_quote.get("exchange_timestamp"):
                    profile["exchange_timestamp"] = ws_quote["exchange_timestamp"]
                profile["source"] = "Upstox_WS_V3"
                profile["data_status"] = StockService._compute_data_status(auth, ws_quote=ws_quote)
            return profile

        if ws_quote and ws_quote.get("live_price", 0) > 0:
            return {
                **ws_quote,
                "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                "trading_symbol": rec.get("trading_symbol"),
                "name": rec.get("name"),
                "exchange": rec.get("exchange"),
                "segment": rec.get("segment"),
                "sector": rec.get("sector"),
                "currency": "INR",
                "data_status": StockService._compute_data_status(auth, ws_quote=ws_quote),
                "source": "Upstox_WS_V3",
            }

        return {
            "error": res.get("error") or f"Market quote unavailable for {symbol}.",
            "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
            "instrument_key": key,
            "name": rec.get("name"),
            "data_status": res.get("status", "DATA UNAVAILABLE"),
            "provider": "Upstox",
        }

    @staticmethod
    def get_stock_history(symbol: str, timeframe: str = "1D") -> Dict[str, Any]:
        """
        Fetch historical and/or intraday OHLCV candles from Upstox V3 API.
        Supports 1m, 5m, 10m (aggregated from 5m), 15m, 30m, 1h, 1D, 1W, 1M, 3M, 6M, 1Y, 3Y, 5Y, MAX.
        """
        rec = InstrumentService.resolve_instrument(symbol)
        if not rec:
            return {
                "error": f"Instrument '{symbol}' not found in Upstox master.",
                "symbol": symbol,
                "timeframe": timeframe,
                "data": [],
                "data_status": "DATA UNAVAILABLE",
            }

        key = rec["instrument_key"]
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "error": auth.get("error") or "Upstox credentials required to fetch historical candles.",
                "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                "instrument_key": key,
                "timeframe": timeframe,
                "data": [],
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "provider": "Upstox",
            }

        tf_norm = timeframe.strip()
        if tf_norm.upper() in TIMEFRAME_CONFIG:
            cfg = TIMEFRAME_CONFIG[tf_norm.upper()]
        elif tf_norm in TIMEFRAME_CONFIG:
            cfg = TIMEFRAME_CONFIG[tf_norm]
        else:
            cfg = TIMEFRAME_CONFIG["6M"]

        now_ist = datetime.now(IST)
        to_date = now_ist.strftime("%Y-%m-%d")
        from_date = (now_ist - timedelta(days=cfg["days"])).strftime("%Y-%m-%d")

        candles: List[Dict] = []
        mode = cfg["mode"]
        unit = cfg["unit"]
        interval = cfg["interval"]

        if mode == "intraday":
            res = UpstoxClientService.get_intraday_candles(key, unit=unit, interval=interval)
            if not res.get("ok"):
                return {
                    "error": res.get("error"),
                    "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                    "instrument_key": key,
                    "timeframe": timeframe,
                    "data": [],
                    "data_status": res.get("status", "DATA UNAVAILABLE"),
                    "provider": "Upstox",
                }
            candles = res.get("candles", [])
            if not candles:
                # If market is closed / before open, pull recent days historical intraday bars
                hist_res = UpstoxClientService.get_historical_candles(key, unit, interval, to_date, from_date)
                if hist_res.get("ok"):
                    candles = hist_res.get("candles", [])

        elif mode in ("intraday_plus_hist", "aggregate_5m_to_10m"):
            hist_res = UpstoxClientService.get_historical_candles(key, unit, interval, to_date, from_date)
            intra_res = UpstoxClientService.get_intraday_candles(key, unit=unit, interval=interval)
            merged: Dict[int, Dict] = {}
            if hist_res.get("ok"):
                for c in hist_res.get("candles", []):
                    merged[c["time"]] = c
            if intra_res.get("ok"):
                for c in intra_res.get("candles", []):
                    merged[c["time"]] = c
            if not merged and not hist_res.get("ok") and not intra_res.get("ok"):
                return {
                    "error": hist_res.get("error") or intra_res.get("error"),
                    "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                    "instrument_key": key,
                    "timeframe": timeframe,
                    "data": [],
                    "data_status": hist_res.get("status", "DATA UNAVAILABLE"),
                    "provider": "Upstox",
                }
            candles = [merged[t] for t in sorted(merged.keys())]
            if mode == "aggregate_5m_to_10m":
                candles = StockService._aggregate_candles(candles, bucket_minutes=10)

        else:  # historical daily / weekly / monthly
            hist_res = UpstoxClientService.get_historical_candles(key, unit, interval, to_date, from_date)
            if not hist_res.get("ok"):
                return {
                    "error": hist_res.get("error"),
                    "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
                    "instrument_key": key,
                    "timeframe": timeframe,
                    "data": [],
                    "data_status": hist_res.get("status", "DATA UNAVAILABLE"),
                    "provider": "Upstox",
                }
            candles = hist_res.get("candles", [])

        # Persist recent daily/intraday candles in MongoDB (deduplicated)
        StockService._cache_candles_db(key, timeframe, candles[-200:])

        is_index = key.startswith("NSE_INDEX|") or key.startswith("BSE_INDEX|")
        return {
            "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
            "trading_symbol": rec.get("trading_symbol"),
            "instrument_key": key,
            "timeframe": timeframe,
            "has_volume": not is_index and any(c.get("has_volume") for c in candles),
            "timezone": "Asia/Kolkata",
            "data": candles,
            "count": len(candles),
            "data_status": auth.get("status", "LIVE"),
            "last_updated": datetime.now(IST).isoformat(),
            "provider": "Upstox",
        }

    @staticmethod
    def _aggregate_candles(candles: List[Dict], bucket_minutes: int = 10) -> List[Dict]:
        """Aggregate smaller intraday bars (e.g. 5m) into bucket_minutes OHLCV bars anchored to 09:15 IST."""
        if not candles:
            return []
        buckets: Dict[int, Dict] = {}
        sec_step = bucket_minutes * 60
        for c in candles:
            t = int(c["time"])
            dt_ist = datetime.fromtimestamp(t, tz=IST)
            market_open_dt = dt_ist.replace(hour=9, minute=15, second=0, microsecond=0)
            anchor = int(market_open_dt.timestamp())
            b_t = anchor + ((t - anchor) // sec_step) * sec_step
            if b_t not in buckets:
                buckets[b_t] = {
                    "time": b_t,
                    "iso_time": datetime.fromtimestamp(b_t, tz=IST).isoformat(),
                    "date_str": c["date_str"],
                    "open": c["open"],
                    "high": c["high"],
                    "low": c["low"],
                    "close": c["close"],
                    "volume": c["volume"],
                    "has_volume": c.get("has_volume", False),
                    "oi": c.get("oi", 0),
                }
            else:
                b = buckets[b_t]
                b["high"] = max(b["high"], c["high"])
                b["low"] = min(b["low"], c["low"])
                b["close"] = c["close"]
                if b["volume"] is not None and c.get("volume") is not None:
                    b["volume"] += c["volume"]
                b["oi"] = c.get("oi", b["oi"])
        return [buckets[k] for k in sorted(buckets.keys())]

    @staticmethod
    def _cache_candles_db(instrument_key: str, timeframe: str, candles: List[Dict]):
        if db.historical_candles is None or not candles:
            return
        try:
            from pymongo import UpdateOne
            ops = [
                UpdateOne(
                    {"instrument_key": instrument_key, "timeframe": timeframe, "timestamp": c["time"]},
                    {"$set": {**c, "instrument_key": instrument_key, "timeframe": timeframe, "timestamp": c["time"]}},
                    upsert=True,
                )
                for c in candles
            ]
            if ops:
                db.historical_candles.bulk_write(ops, ordered=False)
        except Exception:
            pass

    @staticmethod
    def search_stocks(query: str = "", segment: Optional[str] = None, limit: int = 25) -> List[Dict]:
        return InstrumentService.search_instruments(query=query, segment=segment, limit=limit)


def time_now_diff(epoch_sec: float) -> float:
    import time
    return max(0.0, time.time() - float(epoch_sec))
