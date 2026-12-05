from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from backend.server.services.india_vix_service import IndiaVixService
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.news_service import NewsService
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))

MAJOR_INDEX_KEYS = {
    "NIFTY_50": {"key": Config.NIFTY_50_KEY, "label": "Nifty 50"},
    "BANK_NIFTY": {"key": Config.BANK_NIFTY_KEY, "label": "Bank Nifty"},
    "SENSEX": {"key": Config.SENSEX_KEY, "label": "Sensex"},
    "FIN_NIFTY": {"key": Config.FINNIFTY_KEY, "label": "Fin Nifty"},
    "NIFTY_IT": {"key": Config.NIFTY_IT_KEY, "label": "Nifty IT"},
    "MIDCAP": {"key": Config.NIFTY_MIDCAP_KEY, "label": "Midcap 50"},
    "SMALLCAP": {"key": Config.NIFTY_SMALLCAP_KEY, "label": "Smallcap 100"},
    "INDIA_VIX": {"key": Config.INDIA_VIX_KEY, "label": "India VIX"},
    "NIFTY_AUTO": {"key": "NSE_INDEX|Nifty Auto", "label": "Nifty Auto"},
    "NIFTY_PHARMA": {"key": "NSE_INDEX|Nifty Pharma", "label": "Nifty Pharma"},
    "NIFTY_METAL": {"key": "NSE_INDEX|Nifty Metal", "label": "Nifty Metal"},
    "NIFTY_ENERGY": {"key": "NSE_INDEX|Nifty Energy", "label": "Nifty Energy"},
}

FLAGSHIP_STOCKS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "TATAMOTORS.NS", "WIPRO.NS",
    "HCLTECH.NS", "AXISBANK.NS", "KOTAKBANK.NS", "LT.NS", "MARUTI.NS",
    "BAJFINANCE.NS", "SUNPHARMA.NS", "ASIANPAINT.NS", "TITAN.NS", "TATASTEEL.NS",
]


class DashboardService:
    @staticmethod
    def get_market_overview() -> Dict[str, Any]:
        """
        Live market overview powered strictly by Upstox API & WebSocket V3.
        Zero dummy/random prices, zero simulated FII/DII numbers.
        """
        auth = UpstoxAuthService.get_status()
        ws_status = UpstoxWebSocketService.get_status()

        # 1. Fetch all major Indian indices in one batch
        idx_keys = [v["key"] for v in MAJOR_INDEX_KEYS.values()]
        idx_batch = StockService.get_batch_quotes(idx_keys)
        idx_quotes = idx_batch.get("quotes", {})

        indices_data: Dict[str, Any] = {}
        for dkey, meta in MAJOR_INDEX_KEYS.items():
            q = idx_quotes.get(meta["key"]) or {}
            indices_data[dkey] = {
                "name": meta["label"],
                "instrument_key": meta["key"],
                "value": q.get("live_price"),
                "open": q.get("open"),
                "high": q.get("day_high"),
                "low": q.get("day_low"),
                "prev_close": q.get("previous_close"),
                "change": q.get("price_change"),
                "change_percent": q.get("price_change_percent"),
                "exchange_timestamp": q.get("exchange_timestamp"),
                "data_status": q.get("data_status", auth.get("status")),
                "source": q.get("source", "Upstox"),
            }

        # 2. Fetch flagship NSE stocks in one batch for Gainers, Losers, Most Active & Breadth
        stock_batch = StockService.get_batch_quotes(FLAGSHIP_STOCKS)
        stock_quotes = stock_batch.get("quotes", {})

        stock_changes: List[Dict[str, Any]] = []
        advances = 0
        declines = 0
        unchanged = 0
        for sym in FLAGSHIP_STOCKS:
            q = stock_quotes.get(sym) or {}
            ltp = q.get("live_price")
            if ltp is None or ltp <= 0:
                continue
            pct = float(q.get("price_change_percent") or 0.0)
            chg = float(q.get("price_change") or 0.0)
            if chg > 0:
                advances += 1
            elif chg < 0:
                declines += 1
            else:
                unchanged += 1
            stock_changes.append({
                "symbol": sym,
                "instrument_key": q.get("instrument_key"),
                "name": q.get("name", sym),
                "price": ltp,
                "change": chg,
                "change_percent": pct,
                "volume": q.get("volume") or 0,
                "exchange_timestamp": q.get("exchange_timestamp"),
                "data_status": q.get("data_status", auth.get("status")),
            })

        stock_changes.sort(key=lambda x: x["change_percent"], reverse=True)
        top_gainers = [s for s in stock_changes if s["change_percent"] >= 0][:5]
        top_losers = [s for s in reversed(stock_changes) if s["change_percent"] < 0][:5]
        most_active = sorted(stock_changes, key=lambda x: x["volume"], reverse=True)[:5]
        trending = sorted(stock_changes, key=lambda x: abs(x["change_percent"]), reverse=True)[:5]

        breadth = {
            "advances": advances,
            "declines": declines,
            "unchanged": unchanged,
            "sample_size": len(stock_changes),
            "note": "Computed from tracked NSE large-cap basket" if stock_changes else "Unavailable while Upstox is disconnected",
        }

        # 3. Real News & Sentiment
        news_detailed = NewsService.get_market_news_detailed()

        return {
            "provider": "Upstox",
            "data_status": auth.get("status", "API_DISCONNECTED"),
            "authenticated": auth.get("authenticated", False),
            "websocket_status": ws_status.get("websocket_status"),
            "error": auth.get("error"),
            "last_updated": datetime.now(IST).isoformat(),
            "indices": indices_data,
            "gainers": top_gainers,
            "losers": top_losers,
            "most_active": most_active,
            "trending": trending,
            "breadth": breadth,
            "news": news_detailed.get("news", [])[:6],
            "news_status": news_detailed.get("status"),
            "news_error": news_detailed.get("error"),
            "market_sentiment": news_detailed.get("sentiment_summary", {}),
        }

    @staticmethod
    def get_system_notifications(user_id: str) -> List[Dict[str, Any]]:
        notifications: List[Dict[str, Any]] = []

        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            notifications.append({
                "type": "UPSTOX_AUTH",
                "title": f"Upstox {auth.get('status', 'DISCONNECTED')}",
                "message": auth.get("error") or "Configure valid Upstox credentials in backend/.env to stream live data.",
                "severity": "warning",
            })
            return notifications

        # 1. India VIX alert
        vix_data = IndiaVixService.get_vix_data()
        vix_val = vix_data.get("vix_value")
        if vix_val is not None:
            if vix_val > 18.0:
                notifications.append({
                    "type": "VIX_SPIKE",
                    "title": "India VIX Elevated",
                    "message": f"India VIX is at {vix_val:.2f} ({vix_data.get('regime')}). Expect wider swings.",
                    "severity": "high",
                })
            else:
                notifications.append({
                    "type": "VIX_NORMAL",
                    "title": f"India VIX {vix_data.get('regime', 'MODERATE')}",
                    "message": f"India VIX is at {vix_val:.2f}. {vix_data.get('description', '')}",
                    "severity": "info",
                })

        # 2. Watchlist triggers
        from backend.server.services.watchlist_service import WatchlistService
        watchlist = WatchlistService.get_watchlist_items(user_id)
        if isinstance(watchlist, list):
            for item in watchlist:
                if item.get("target_reached"):
                    notifications.append({
                        "type": "TARGET_REACHED",
                        "title": "Target Price Reached",
                        "message": f"{item['symbol']} hit target ₹{item['target_price']} (LTP: ₹{item['current_price']}).",
                        "severity": "success",
                    })
                if item.get("stop_loss_triggered"):
                    notifications.append({
                        "type": "SL_TRIGGERED",
                        "title": "Stop Loss Triggered",
                        "message": f"{item['symbol']} triggered stop-loss ₹{item['stop_loss']} (LTP: ₹{item['current_price']}).",
                        "severity": "danger",
                    })

        # 3. RSI / MACD technical alerts on core large caps
        for sym in ("RELIANCE.NS", "TCS.NS"):
            ind_res = IndicatorService.calculate_indicators(sym)
            if isinstance(ind_res, dict) and "error" not in ind_res:
                rsi = ind_res["indicators"].get("RSI")
                if rsi is not None:
                    if rsi < 30:
                        notifications.append({
                            "type": "RSI_OVERSOLD",
                            "title": "RSI Oversold",
                            "message": f"{sym} RSI is {rsi:.2f} (<30).",
                            "severity": "success",
                        })
                    elif rsi > 70:
                        notifications.append({
                            "type": "RSI_OVERBOUGHT",
                            "title": "RSI Overbought",
                            "message": f"{sym} RSI is {rsi:.2f} (>70).",
                            "severity": "warning",
                        })

        severity_rank = {"high": 1, "danger": 2, "warning": 3, "success": 4, "info": 5}
        notifications.sort(key=lambda x: severity_rank.get(x["severity"], 9))
        return notifications
