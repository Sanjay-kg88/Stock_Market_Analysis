import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import quote
import requests
from backend.server.utils.config import Config
from backend.server.services.upstox_auth_service import UpstoxAuthService

IST = timezone(timedelta(hours=5, minutes=30))


class _TTLCache:
    def __init__(self):
        self._data: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def get(self, key: str):
        with self._lock:
            item = self._data.get(key)
            if item and time.time() < item["exp"]:
                return item["val"]
            return None

    def set(self, key: str, val: Any, ttl: int):
        with self._lock:
            self._data[key] = {"val": val, "exp": time.time() + ttl}

    def clear(self):
        with self._lock:
            self._data.clear()


class UpstoxClientService:
    """
    Production Upstox REST API client covering V2 & V3 Market Quote,
    Historical & Intraday Candles V3, Option Chain, Option Contracts,
    Market Status, Market Holidays, and WebSocket Feed V3 authorization.
    """

    _cache = _TTLCache()
    _rate_lock = threading.Lock()
    _request_timestamps: List[float] = []
    _max_rps = 18  # Stay comfortably below Upstox standard rate limits

    @classmethod
    def clear_cache(cls):
        cls._cache.clear()

    @classmethod
    def _throttle(cls):
        with cls._rate_lock:
            now = time.time()
            cls._request_timestamps = [t for t in cls._request_timestamps if now - t < 1.0]
            if len(cls._request_timestamps) >= cls._max_rps:
                sleep_for = 1.0 - (now - cls._request_timestamps[0]) + 0.02
                if sleep_for > 0:
                    time.sleep(sleep_for)
            cls._request_timestamps.append(time.time())

    @classmethod
    def _request(
        cls,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        timeout: int = 10,
        max_retries: int = 2,
        custom_headers: Optional[Dict[str, str]] = None,
        mark_expired_on_401: bool = True,
    ) -> Dict:
        headers = custom_headers if custom_headers is not None else UpstoxAuthService.get_auth_headers()
        if not headers:
            return {
                "ok": False,
                "status": UpstoxAuthService.get_status(check_env_reload=False).get("status", "CREDENTIALS_MISSING"),
                "error": "Upstox credentials are not configured in backend/.env.",
                "data": None,
            }

        url = f"{Config.UPSTOX_BASE_URL}{path}"
        last_error = "Unknown Upstox request failure"

        for attempt in range(max_retries + 1):
            cls._throttle()
            try:
                resp = requests.request(method, url, headers=headers, params=params, timeout=timeout)
                if resp.status_code == 200:
                    body = resp.json()
                    return {"ok": True, "status": "OK", "data": body.get("data"), "raw": body}

                if resp.status_code in (401, 403):
                    if mark_expired_on_401:
                        UpstoxAuthService.mark_token_expired(
                            f"Upstox rejected token (HTTP {resp.status_code}). Refresh credentials in backend/.env."
                        )
                    return {
                        "ok": False,
                        "status": "TOKEN_EXPIRED",
                        "error": "Upstox access/analytics token expired or unauthorized.",
                        "data": None,
                    }

                if resp.status_code == 429:
                    if attempt < max_retries:
                        time.sleep(0.6 * (2 ** attempt))
                        continue
                    return {
                        "ok": False,
                        "status": "RATE_LIMITED",
                        "error": "Upstox API rate limit exceeded. Retrying shortly.",
                        "data": None,
                    }

                if resp.status_code >= 500 and attempt < max_retries:
                    time.sleep(0.4 * (2 ** attempt))
                    continue

                err_msg = f"HTTP {resp.status_code}"
                try:
                    errs = resp.json().get("errors", [])
                    if errs:
                        err_msg = errs[0].get("message") or errs[0].get("errorCode") or err_msg
                except Exception:
                    pass
                return {"ok": False, "status": "API_ERROR", "error": err_msg, "data": None}

            except requests.exceptions.Timeout:
                last_error = "Upstox API request timed out"
                if attempt < max_retries:
                    time.sleep(0.3 * (attempt + 1))
                    continue
            except requests.exceptions.RequestException as exc:
                last_error = f"Network error: {type(exc).__name__}"
                break

        return {"ok": False, "status": "API_DISCONNECTED", "error": last_error, "data": None}

    @classmethod
    def get_market_status(cls, exchange: str = "NSE") -> Dict:
        cache_key = f"mkt_status:{exchange}"
        cached = cls._cache.get(cache_key)
        if cached:
            return cached
        res = cls._request("GET", f"/v2/market/status/{exchange.upper()}")
        if res["ok"]:
            cls._cache.set(cache_key, res, 30)
        return res

    @classmethod
    def get_market_holidays(cls) -> Dict:
        cache_key = "mkt_holidays"
        cached = cls._cache.get(cache_key)
        if cached:
            return cached
        res = cls._request("GET", "/v2/market/holidays")
        if res["ok"]:
            cls._cache.set(cache_key, res, 43200)
        return res

    @classmethod
    def authorize_ws_feed(cls) -> Dict:
        return cls._request("GET", "/v3/feed/market-data-feed/authorize")

    @classmethod
    def get_full_quotes(cls, instrument_keys: List[str]) -> Dict:
        """
        Fetch full market quotes (OHLC, LTP, depth, volume, OI, prev close) via V2 /v2/market-quote/quotes.
        Automatically chunks into batches of 500 instruments.
        """
        if not instrument_keys:
            return {"ok": True, "status": "OK", "data": {}}

        unique_keys = list(dict.fromkeys([k for k in instrument_keys if k]))
        combined: Dict[str, Any] = {}

        for i in range(0, len(unique_keys), 500):
            chunk = unique_keys[i : i + 500]
            res = cls._request(
                "GET",
                "/v2/market-quote/quotes",
                params={"instrument_key": ",".join(chunk)},
            )
            if not res["ok"]:
                return res
            if isinstance(res["data"], dict):
                combined.update(res["data"])

        return {"ok": True, "status": "OK", "data": combined}

    @classmethod
    def get_ltp_quotes(cls, instrument_keys: List[str]) -> Dict:
        """Fetch V3 LTP quotes (/v3/market-quote/ltp) for up to 500 keys per batch."""
        if not instrument_keys:
            return {"ok": True, "status": "OK", "data": {}}
        unique_keys = list(dict.fromkeys([k for k in instrument_keys if k]))
        combined: Dict[str, Any] = {}
        for i in range(0, len(unique_keys), 500):
            chunk = unique_keys[i : i + 500]
            res = cls._request(
                "GET",
                "/v3/market-quote/ltp",
                params={"instrument_key": ",".join(chunk)},
            )
            if not res["ok"]:
                return res
            if isinstance(res["data"], dict):
                combined.update(res["data"])
        return {"ok": True, "status": "OK", "data": combined}

    @classmethod
    def get_ohlc_quotes(cls, instrument_keys: List[str], interval: str = "1d") -> Dict:
        """Fetch V3 OHLC quotes (/v3/market-quote/ohlc) with live_ohlc & prev_ohlc."""
        if not instrument_keys:
            return {"ok": True, "status": "OK", "data": {}}
        unique_keys = list(dict.fromkeys([k for k in instrument_keys if k]))
        combined: Dict[str, Any] = {}
        for i in range(0, len(unique_keys), 500):
            chunk = unique_keys[i : i + 500]
            res = cls._request(
                "GET",
                "/v3/market-quote/ohlc",
                params={"instrument_key": ",".join(chunk), "interval": interval},
            )
            if not res["ok"]:
                return res
            if isinstance(res["data"], dict):
                combined.update(res["data"])
        return {"ok": True, "status": "OK", "data": combined}

    @classmethod
    def get_option_greeks(cls, instrument_keys: List[str]) -> Dict:
        """Fetch V3 Option Greeks (/v3/market-quote/option-greek) in batches of 50."""
        if not instrument_keys:
            return {"ok": True, "status": "OK", "data": {}}
        unique_keys = list(dict.fromkeys([k for k in instrument_keys if k]))
        combined: Dict[str, Any] = {}
        for i in range(0, len(unique_keys), 50):
            chunk = unique_keys[i : i + 50]
            res = cls._request(
                "GET",
                "/v3/market-quote/option-greek",
                params={"instrument_key": ",".join(chunk)},
            )
            if not res["ok"]:
                return res
            if isinstance(res["data"], dict):
                combined.update(res["data"])
        return {"ok": True, "status": "OK", "data": combined}

    @classmethod
    def get_historical_candles(
        cls,
        instrument_key: str,
        unit: str,
        interval: int,
        to_date: str,
        from_date: str,
    ) -> Dict:
        """
        Fetch Upstox Historical Candle V3:
        GET /v3/historical-candle/{instrument_key}/{unit}/{interval}/{to_date}/{from_date}
        """
        cache_key = f"hist:{instrument_key}:{unit}:{interval}:{to_date}:{from_date}"
        ttl = 120 if unit in ("minutes", "hours") else 900
        cached = cls._cache.get(cache_key)
        if cached:
            return cached

        encoded_key = quote(instrument_key, safe="")
        path = f"/v3/historical-candle/{encoded_key}/{unit}/{interval}/{to_date}/{from_date}"
        res = cls._request("GET", path, timeout=12)
        if res["ok"]:
            candles = cls._normalize_candles((res["data"] or {}).get("candles", []), instrument_key)
            out = {"ok": True, "status": "OK", "candles": candles}
            cls._cache.set(cache_key, out, ttl)
            return out
        return res

    @classmethod
    def get_intraday_candles(cls, instrument_key: str, unit: str = "minutes", interval: int = 1) -> Dict:
        """
        Fetch Upstox Intraday Candle V3:
        GET /v3/historical-candle/intraday/{instrument_key}/{unit}/{interval}
        """
        cache_key = f"intraday:{instrument_key}:{unit}:{interval}"
        cached = cls._cache.get(cache_key)
        if cached:
            return cached

        encoded_key = quote(instrument_key, safe="")
        path = f"/v3/historical-candle/intraday/{encoded_key}/{unit}/{interval}"
        res = cls._request("GET", path, timeout=10)
        if res["ok"]:
            candles = cls._normalize_candles((res["data"] or {}).get("candles", []), instrument_key)
            out = {"ok": True, "status": "OK", "candles": candles}
            cls._cache.set(cache_key, out, 30)
            return out
        return res

    @classmethod
    def get_option_contracts(cls, instrument_key: str, expiry_date: Optional[str] = None) -> Dict:
        params = {"instrument_key": instrument_key}
        if expiry_date:
            params["expiry_date"] = expiry_date
        cache_key = f"opt_contracts:{instrument_key}:{expiry_date or 'all'}"
        cached = cls._cache.get(cache_key)
        if cached:
            return cached
        res = cls._request("GET", "/v2/option/contract", params=params)
        if res["ok"]:
            cls._cache.set(cache_key, res, 300)
        return res

    @classmethod
    def get_option_chain(cls, instrument_key: str, expiry_date: str) -> Dict:
        cache_key = f"opt_chain:{instrument_key}:{expiry_date}"
        cached = cls._cache.get(cache_key)
        if cached:
            return cached
        res = cls._request(
            "GET",
            "/v2/option/chain",
            params={"instrument_key": instrument_key, "expiry_date": expiry_date},
        )
        if res["ok"]:
            cls._cache.set(cache_key, res, 30)
        return res

    @classmethod
    def get_news(
        cls,
        category: str = "instrument_keys",
        instrument_keys: Optional[List[str]] = None,
        page_number: int = 1,
        page_size: int = 50,
        force_refresh: bool = False,
    ) -> Dict:
        """
        Fetch official Upstox News V2:
        GET https://api.upstox.com/v2/news
        Authenticated via UPSTOX_ANALYTICS_TOKEN (fallback: UPSTOX_ACCESS_TOKEN).
        Chunks instrument_keys into batches of at most 30 keys per Upstox specification.
        """
        headers = UpstoxAuthService.get_analytics_auth_headers()
        if not headers:
            return {
                "ok": False,
                "status": "CREDENTIALS_MISSING",
                "error": "UPSTOX_ANALYTICS_TOKEN is not configured in backend/.env.",
                "data": None,
            }

        cat = (category or "instrument_keys").strip().lower()
        if cat not in ("instrument_keys", "positions", "holdings"):
            cat = "instrument_keys"

        page_num = max(1, min(100, int(page_number or 1)))
        p_size = max(1, min(100, int(page_size or 50)))

        unique_keys = list(dict.fromkeys([k.strip() for k in (instrument_keys or []) if k and str(k).strip()]))
        if cat == "instrument_keys" and not unique_keys:
            return {"ok": True, "status": "OK", "data": {}, "metadata": {}}

        cache_key = f"news:{cat}:{','.join(unique_keys)}:{page_num}:{p_size}"
        if not force_refresh:
            cached = cls._cache.get(cache_key)
            if cached:
                return cached

        # Respect rate-limit cooldown if triggered recently
        cooldown_until = cls._cache.get("news:_rate_limit_until")
        if cooldown_until and time.time() < float(cooldown_until):
            stale_cached = cls._cache.get(f"{cache_key}:stale")
            if stale_cached:
                return stale_cached
            return {
                "ok": False,
                "status": "RATE_LIMITED",
                "error": "Upstox News API rate limit reached. Cooling down briefly before next refresh.",
                "data": None,
            }

        combined: Dict[str, List[Dict[str, Any]]] = {}
        last_meta: Dict[str, Any] = {}

        batches = [unique_keys[i : i + 30] for i in range(0, len(unique_keys), 30)] if cat == "instrument_keys" else [[]]
        for batch in batches:
            params: Dict[str, Any] = {
                "category": cat,
                "page_number": page_num,
                "page_size": p_size,
            }
            if cat == "instrument_keys":
                params["instrument_keys"] = ",".join(batch)

            res = cls._request(
                "GET",
                "/v2/news",
                params=params,
                timeout=10,
                max_retries=2,
                custom_headers=headers,
                mark_expired_on_401=False,
            )
            if not res["ok"]:
                if res.get("status") == "RATE_LIMITED":
                    cls._cache.set("news:_rate_limit_until", time.time() + 60, 60)
                    stale_cached = cls._cache.get(f"{cache_key}:stale")
                    if stale_cached:
                        return stale_cached
                return res

            data_obj = res.get("data")
            raw_body = res.get("raw") or {}
            if isinstance(raw_body.get("metadata"), dict):
                last_meta = raw_body["metadata"]
            elif isinstance(raw_body.get("pagination"), dict):
                last_meta = {"page": raw_body["pagination"]}

            if isinstance(data_obj, dict):
                for k, items in data_obj.items():
                    if isinstance(items, list):
                        combined.setdefault(k, []).extend(items)
            elif isinstance(data_obj, list):
                combined.setdefault(cat, []).extend(data_obj)

        out = {"ok": True, "status": "OK", "data": combined, "metadata": last_meta}
        cls._cache.set(cache_key, out, 120)          # 2-minute active TTL
        cls._cache.set(f"{cache_key}:stale", out, 900)  # 15-minute fallback if rate-limited
        return out

    @staticmethod
    def _normalize_candles(raw_candles: List, instrument_key: str) -> List[Dict]:
        """
        Upstox candles arrive newest-first as [timestamp, open, high, low, close, volume, oi].
        Sort chronologically in Asia/Kolkata, deduplicate timestamps, and mark volume validity.
        """
        is_index = instrument_key.startswith("NSE_INDEX|") or instrument_key.startswith("BSE_INDEX|")
        seen = {}
        for row in raw_candles or []:
            if not isinstance(row, (list, tuple)) or len(row) < 5:
                continue
            ts_str = str(row[0])
            try:
                dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=IST)
                else:
                    dt = dt.astimezone(IST)
                epoch_sec = int(dt.timestamp())
                iso_ist = dt.isoformat()
            except Exception:
                continue

            vol_raw = int(row[5]) if len(row) > 5 and row[5] is not None else 0
            oi_raw = int(row[6]) if len(row) > 6 and row[6] is not None else 0
            seen[epoch_sec] = {
                "time": epoch_sec,
                "iso_time": iso_ist,
                "date_str": dt.strftime("%Y-%m-%d"),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": None if (is_index and vol_raw <= 0) else vol_raw,
                "has_volume": not (is_index and vol_raw <= 0),
                "oi": oi_raw,
            }

        ordered = [seen[k] for k in sorted(seen.keys())]
        return ordered
