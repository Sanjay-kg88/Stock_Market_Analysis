import json
import queue
import ssl
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set
import websocket
from google.protobuf import json_format
from upstox_client.feeder.proto import MarketDataFeedV3_pb2
from backend.server.database.mongodb import db
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))

# Default core subscriptions kept within strict Upstox limits
DEFAULT_SUBSCRIPTIONS = [
    Config.INDIA_VIX_KEY,
    Config.NIFTY_50_KEY,
    Config.BANK_NIFTY_KEY,
    Config.SENSEX_KEY,
    Config.FINNIFTY_KEY,
    Config.NIFTY_IT_KEY,
    Config.NIFTY_MIDCAP_KEY,
    "NSE_EQ|INE002A01018",  # RELIANCE
    "NSE_EQ|INE467B01029",  # TCS
    "NSE_EQ|INE009A01021",  # INFY
    "NSE_EQ|INE040A01034",  # HDFCBANK
    "NSE_EQ|INE090A01021",  # ICICIBANK
    "NSE_EQ|INE062A01020",  # SBIN
    "NSE_EQ|INE154A01025",  # ITC
]


def decode_feed_v3_binary(binary_payload: bytes) -> Dict[str, Any]:
    """Decode an official Upstox Market Data Feed V3 Protobuf binary frame into a Python dict."""
    feed_resp = MarketDataFeedV3_pb2.FeedResponse()
    feed_resp.ParseFromString(binary_payload)
    return json_format.MessageToDict(feed_resp)


def normalize_ws_feed_entry(instrument_key: str, raw_feed: Dict[str, Any], feed_ts_ms: Optional[str] = None) -> Dict[str, Any]:
    """Extract normalized tick metrics from a decoded V3 Feed message."""
    ltpc = raw_feed.get("ltpc") or {}
    full_feed = raw_feed.get("fullFeed") or {}
    market_ff = full_feed.get("marketFF") or {}
    index_ff = full_feed.get("indexFF") or {}
    first_greeks = raw_feed.get("firstLevelWithGreeks") or {}

    if not ltpc:
        ltpc = market_ff.get("ltpc") or index_ff.get("ltpc") or first_greeks.get("ltpc") or {}

    ltp = float(ltpc.get("ltp", 0.0) or 0.0)
    cp = float(ltpc.get("cp", 0.0) or 0.0)
    ltq = int(ltpc.get("ltq", 0) or 0)
    ltt = ltpc.get("ltt") or feed_ts_ms

    # Extract daily OHLC from marketOHLC
    ohlc_list = (
        (market_ff.get("marketOHLC") or {}).get("ohlc")
        or (index_ff.get("marketOHLC") or {}).get("ohlc")
        or []
    )
    daily_ohlc = {}
    intraday_1m = {}
    for entry in ohlc_list:
        iv = str(entry.get("interval", "")).lower()
        if iv == "1d":
            daily_ohlc = entry
        elif iv in ("i1", "1m"):
            intraday_1m = entry

    is_index = instrument_key.startswith("NSE_INDEX|") or instrument_key.startswith("BSE_INDEX|")
    vtt_raw = market_ff.get("vtt") or first_greeks.get("vtt") or daily_ohlc.get("vol")
    volume = int(float(vtt_raw)) if vtt_raw is not None else (None if is_index else 0)

    change = round(ltp - cp, 2) if (ltp > 0 and cp > 0) else 0.0
    pct_change = round((change / cp) * 100, 2) if (cp > 0 and ltp > 0) else 0.0

    # Market depth (up to 5 levels)
    raw_depth = (market_ff.get("marketLevel") or {}).get("bidAskQuote") or []
    buy_depth = []
    sell_depth = []
    for lvl in raw_depth[:5]:
        if lvl.get("bidP"):
            buy_depth.append({"price": float(lvl.get("bidP", 0)), "quantity": int(float(lvl.get("bidQ", 0) or 0))})
        if lvl.get("askP"):
            sell_depth.append({"price": float(lvl.get("askP", 0)), "quantity": int(float(lvl.get("askQ", 0) or 0))})

    # Convert millisecond epoch to ISO IST string
    exchange_ts_iso = None
    if ltt:
        try:
            ms = int(ltt)
            dt = datetime.fromtimestamp(ms / 1000.0, tz=IST)
            exchange_ts_iso = dt.isoformat()
        except Exception:
            exchange_ts_iso = str(ltt)

    return {
        "instrument_key": instrument_key,
        "live_price": ltp,
        "previous_close": cp,
        "ltq": ltq,
        "open": float(daily_ohlc.get("open", 0.0) or 0.0),
        "day_high": float(daily_ohlc.get("high", 0.0) or 0.0),
        "day_low": float(daily_ohlc.get("low", 0.0) or 0.0),
        "close": float(daily_ohlc.get("close", ltp) or ltp),
        "volume": volume,
        "has_volume": not (is_index and (volume is None or volume <= 0)),
        "average_price": float(market_ff.get("atp", 0.0) or 0.0),
        "oi": int(float(market_ff.get("oi") or first_greeks.get("oi") or 0)),
        "iv": float(market_ff.get("iv") or first_greeks.get("iv") or 0.0),
        "option_greeks": market_ff.get("optionGreeks") or first_greeks.get("optionGreeks") or None,
        "total_buy_quantity": int(float(market_ff.get("tbq", 0) or 0)),
        "total_sell_quantity": int(float(market_ff.get("tsq", 0) or 0)),
        "depth": {"buy": buy_depth, "sell": sell_depth} if (buy_depth or sell_depth) else None,
        "intraday_1m": intraday_1m or None,
        "price_change": change,
        "price_change_percent": pct_change,
        "exchange_timestamp": exchange_ts_iso,
        "received_at": datetime.now(IST).isoformat(),
        "received_epoch": time.time(),
        "provider": "Upstox",
    }


class UpstoxWebSocketService:
    """
    Resilient Upstox Market Data Feed V3 WebSocket manager with:
    - Protobuf decoding
    - Exponential backoff reconnection
    - Token expiration detection
    - Batching & duplicate subscription prevention
    - Automatic resubscription on reconnect
    - SSE broadcast fan-out for React frontend
    """

    MAX_SUBSCRIPTIONS = 1500
    BATCH_SIZE = 100

    _lock = threading.Lock()
    _ws: Optional[websocket.WebSocketApp] = None
    _thread: Optional[threading.Thread] = None
    _running = False
    _should_run = False

    _status = "DISCONNECTED"  # DISCONNECTED | CONNECTING | CONNECTED | RECONNECTING | TOKEN_EXPIRED | MARKET_CLOSED
    _last_error: Optional[str] = None
    _last_tick_at: Optional[str] = None
    _last_tick_epoch: float = 0.0
    _tick_count: int = 0
    _reconnect_attempts: int = 0

    _subscriptions: Dict[str, str] = {}  # instrument_key -> mode ("ltpc" | "full" | "option_greeks")
    _live_quotes: Dict[str, Dict[str, Any]] = {}
    _last_db_snapshot: Dict[str, float] = {}
    _sse_listeners: Set[queue.Queue] = set()

    @classmethod
    def start(cls):
        """Start WebSocket streaming if Upstox credentials are authenticated."""
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            with cls._lock:
                cls._status = auth.get("status", "API_DISCONNECTED")
                cls._last_error = auth.get("error")
            return False

        with cls._lock:
            for k in DEFAULT_SUBSCRIPTIONS:
                cls._subscriptions.setdefault(k, "full")

            if cls._running and cls._ws is not None:
                return True

            cls._should_run = True
            cls._running = True
            cls._reconnect_attempts = 0
            cls._thread = threading.Thread(target=cls._run_loop, daemon=True, name="UpstoxWSV3")
            cls._thread.start()
            return True

    @classmethod
    def stop(cls):
        with cls._lock:
            cls._should_run = False
            cls._running = False
            ws = cls._ws
            cls._ws = None
        if ws is not None:
            try:
                ws.close()
            except Exception:
                pass
        with cls._lock:
            cls._status = "DISCONNECTED"
        cls._broadcast_event("status", cls.get_status())

    @classmethod
    def restart(cls):
        cls.stop()
        time.sleep(0.2)
        return cls.start()

    @classmethod
    def _run_loop(cls):
        while cls._should_run:
            auth = UpstoxAuthService.get_status()
            if not auth.get("authenticated"):
                with cls._lock:
                    cls._status = auth.get("status", "TOKEN_EXPIRED")
                    cls._last_error = auth.get("error")
                    cls._running = False
                cls._broadcast_event("status", cls.get_status())
                break

            with cls._lock:
                cls._status = "CONNECTING" if cls._reconnect_attempts == 0 else "RECONNECTING"
            cls._broadcast_event("status", cls.get_status())

            # Authorize V3 WebSocket URL via REST endpoint
            auth_res = UpstoxClientService.authorize_ws_feed()
            if not auth_res.get("ok"):
                err_status = auth_res.get("status", "API_DISCONNECTED")
                with cls._lock:
                    cls._last_error = auth_res.get("error")
                    if err_status in ("TOKEN_EXPIRED", "INVALID_TOKEN", "CREDENTIALS_MISSING"):
                        cls._status = "TOKEN_EXPIRED"
                        cls._should_run = False
                        cls._running = False
                        cls._broadcast_event("status", cls.get_status())
                        break
                    cls._status = "RECONNECTING"
                cls._sleep_backoff()
                continue

            ws_url = (auth_res.get("data") or {}).get("authorized_redirect_uri") or "wss://api.upstox.com/v3/feed/market-data-feed"
            token, _ = Config.get_active_upstox_token()
            headers = {"Authorization": f"Bearer {token}"} if token else {}

            closed_event = threading.Event()

            def on_open(ws):
                with cls._lock:
                    cls._status = "CONNECTED"
                    cls._last_error = None
                    cls._reconnect_attempts = 0
                cls._broadcast_event("status", cls.get_status())
                cls._resubscribe_all(ws)

            def on_message(ws, message):
                if isinstance(message, (bytes, bytearray)):
                    try:
                        decoded = decode_feed_v3_binary(bytes(message))
                        cls._process_feed_response(decoded)
                    except Exception as e:
                        print(f"[UpstoxWSV3] Protobuf decode error: {e}")

            def on_error(ws, error):
                err_str = str(error)
                with cls._lock:
                    cls._last_error = err_str
                if "401" in err_str or "403" in err_str:
                    UpstoxAuthService.mark_token_expired("WebSocket rejected token (401/403).")
                    with cls._lock:
                        cls._status = "TOKEN_EXPIRED"
                        cls._should_run = False
                cls._broadcast_event("status", cls.get_status())

            def on_close(ws, close_status_code, close_msg):
                with cls._lock:
                    if cls._status != "TOKEN_EXPIRED":
                        cls._status = "RECONNECTING" if cls._should_run else "DISCONNECTED"
                cls._broadcast_event("status", cls.get_status())
                closed_event.set()

            ws_app = websocket.WebSocketApp(
                ws_url,
                header=headers,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close,
            )
            with cls._lock:
                cls._ws = ws_app

            sslopt = {"cert_reqs": ssl.CERT_REQUIRED}
            try:
                ws_app.run_forever(sslopt=sslopt, ping_interval=25, ping_timeout=10)
            except Exception as exc:
                with cls._lock:
                    cls._last_error = str(exc)

            if not cls._should_run:
                break
            cls._sleep_backoff()

        with cls._lock:
            cls._running = False

    @classmethod
    def _sleep_backoff(cls):
        with cls._lock:
            cls._reconnect_attempts += 1
            delay = min(60, 2 ** min(cls._reconnect_attempts - 1, 5))
        time.sleep(delay)

    @classmethod
    def _send_sub_frame(cls, ws, method: str, keys: List[str], mode: Optional[str] = None):
        if not keys or ws is None:
            return
        for i in range(0, len(keys), cls.BATCH_SIZE):
            batch = keys[i : i + cls.BATCH_SIZE]
            payload = {
                "guid": str(uuid.uuid4()),
                "method": method,
                "data": {"instrumentKeys": batch},
            }
            if mode:
                payload["data"]["mode"] = mode
            try:
                ws.send(json.dumps(payload).encode("utf-8"), opcode=websocket.ABNF.OPCODE_BINARY)
            except Exception as e:
                print(f"[UpstoxWSV3] Send {method} failed: {e}")

    @classmethod
    def _resubscribe_all(cls, ws):
        with cls._lock:
            by_mode: Dict[str, List[str]] = {}
            for k, m in cls._subscriptions.items():
                by_mode.setdefault(m, []).append(k)
        for mode, keys in by_mode.items():
            cls._send_sub_frame(ws, "sub", keys, mode=mode)

    @classmethod
    def subscribe(cls, instrument_keys: List[str], mode: str = "full") -> Dict:
        if mode not in ("ltpc", "full", "option_greeks", "full_d30"):
            mode = "full"

        new_keys = []
        upgrade_keys = []
        with cls._lock:
            for k in instrument_keys:
                if not k:
                    continue
                if k not in cls._subscriptions:
                    if len(cls._subscriptions) >= cls.MAX_SUBSCRIPTIONS:
                        break
                    cls._subscriptions[k] = mode
                    new_keys.append(k)
                elif cls._subscriptions[k] != mode:
                    cls._subscriptions[k] = mode
                    upgrade_keys.append(k)
            ws = cls._ws if cls._status == "CONNECTED" else None

        if ws is not None:
            if new_keys:
                cls._send_sub_frame(ws, "sub", new_keys, mode=mode)
            if upgrade_keys:
                cls._send_sub_frame(ws, "change_mode", upgrade_keys, mode=mode)

        return {"subscribed": len(new_keys), "updated_mode": len(upgrade_keys), "total": len(cls._subscriptions)}

    @classmethod
    def unsubscribe(cls, instrument_keys: List[str]) -> Dict:
        removed = []
        with cls._lock:
            for k in instrument_keys:
                if k in cls._subscriptions and k not in DEFAULT_SUBSCRIPTIONS:
                    del cls._subscriptions[k]
                    removed.append(k)
            ws = cls._ws if cls._status == "CONNECTED" else None
        if ws is not None and removed:
            cls._send_sub_frame(ws, "unsub", removed)
        return {"unsubscribed": len(removed), "total": len(cls._subscriptions)}

    @classmethod
    def _process_feed_response(cls, decoded: Dict[str, Any]):
        feeds = decoded.get("feeds") or {}
        ts_ms = decoded.get("currentTs")
        updates = {}
        now_epoch = time.time()

        with cls._lock:
            for key, raw_feed in feeds.items():
                norm = normalize_ws_feed_entry(key, raw_feed, ts_ms)
                # Merge with previous tick fields if partial LTPC update
                prev = cls._live_quotes.get(key, {})
                merged = {**prev, **{k: v for k, v in norm.items() if v not in (None, 0.0, 0) or k in ("live_price", "price_change", "price_change_percent", "received_at", "received_epoch")}}
                if norm["live_price"] > 0:
                    merged["live_price"] = norm["live_price"]
                if norm["previous_close"] > 0:
                    merged["previous_close"] = norm["previous_close"]
                cls._live_quotes[key] = merged
                updates[key] = merged

            if updates:
                cls._last_tick_at = datetime.now(IST).isoformat()
                cls._last_tick_epoch = now_epoch
                cls._tick_count += len(updates)

        if updates:
            cls._broadcast_event("quotes", updates)
            cls._persist_periodic_snapshots(updates, now_epoch)

    @classmethod
    def _persist_periodic_snapshots(cls, updates: Dict[str, Dict], now_epoch: float):
        """Persist periodic snapshots (at most once per 60s per key), never every raw tick."""
        if db.market_snapshots is None:
            return
        to_insert = []
        with cls._lock:
            for key, q in updates.items():
                last_saved = cls._last_db_snapshot.get(key, 0.0)
                if now_epoch - last_saved >= 60.0 and q.get("live_price", 0) > 0:
                    cls._last_db_snapshot[key] = now_epoch
                    to_insert.append({
                        "instrument_key": key,
                        "live_price": q.get("live_price"),
                        "previous_close": q.get("previous_close"),
                        "volume": q.get("volume"),
                        "oi": q.get("oi"),
                        "exchange_timestamp": q.get("exchange_timestamp"),
                        "captured_at": datetime.utcnow(),
                    })
        if to_insert:
            try:
                db.market_snapshots.insert_many(to_insert, ordered=False)
            except Exception:
                pass

    @classmethod
    def get_live_quote(cls, instrument_key: str) -> Optional[Dict[str, Any]]:
        with cls._lock:
            q = cls._live_quotes.get(instrument_key)
            return dict(q) if q else None

    @classmethod
    def clear_quotes(cls):
        with cls._lock:
            cls._live_quotes.clear()
            cls._last_tick_epoch = 0.0
            cls._last_tick_at = None

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        with cls._lock:
            return {
                "websocket_status": cls._status,
                "running": cls._running,
                "subscribed_count": len(cls._subscriptions),
                "cached_live_quotes": len(cls._live_quotes),
                "tick_count": cls._tick_count,
                "last_tick_at": cls._last_tick_at,
                "reconnect_attempts": cls._reconnect_attempts,
                "last_error": cls._last_error,
            }

    # --- SSE Pub/Sub for Frontend ---
    @classmethod
    def register_sse_listener(cls) -> queue.Queue:
        q = queue.Queue(maxsize=50)
        with cls._lock:
            cls._sse_listeners.add(q)
        return q

    @classmethod
    def unregister_sse_listener(cls, q: queue.Queue):
        with cls._lock:
            cls._sse_listeners.discard(q)

    @classmethod
    def _broadcast_event(cls, event_type: str, payload: Any):
        msg = {"event": event_type, "data": payload, "ts": datetime.now(IST).isoformat()}
        with cls._lock:
            listeners = list(cls._sse_listeners)
        for q in listeners:
            try:
                q.put_nowait(msg)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(msg)
                except Exception:
                    pass
