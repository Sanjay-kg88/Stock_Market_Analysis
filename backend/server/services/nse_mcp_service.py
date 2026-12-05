"""
NSE Market Data MCP Service
============================
Integrates with the official NSE India MCP servers using the
MCP Streamable HTTP transport (JSON-RPC 2.0 over HTTP POST).

Endpoints:
  CM Market Live  → https://mcp.nseindia.in/cmmkt/mcp
  NSE Bhavcopy    → https://mcp.nseindia.in/bhavcopy/cm/mcp

No API key or custom authentication headers are required.
All communication is plain JSON-RPC 2.0.

Design:
  - On first use, discovers available tools via initialize + tools/list.
  - Results are cached in-memory with TTL:
      live quotes  → 60 seconds
      bhavcopy     → 10 minutes
      market status → 30 seconds
  - Any network / protocol failure returns None so callers can fall back
    to yfinance gracefully. Fake / mocked prices are NEVER generated here.
"""

import requests
import threading
import time
import re
from typing import Optional, Dict, Any

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
_CMMKT_URL = "https://mcp.nseindia.in/cmmkt/mcp"
_BHAVCOPY_URL = "https://mcp.nseindia.in/bhavcopy/cm/mcp"

_MCP_PROTOCOL_VERSION = "2024-11-05"
_CLIENT_INFO = {"name": "volatiq-nse-client", "version": "1.0.0"}

_QUOTE_TTL = 60          # seconds – live quote cache
_STATUS_TTL = 30         # seconds – market status cache
_BHAVCOPY_TTL = 600      # seconds – bhavcopy cache (10 min)
_TOOLS_TTL = 3600        # seconds – tool list cache (1 hour)

_REQUEST_TIMEOUT = 8     # seconds per HTTP request

# ---------------------------------------------------------------------------
# Thread-safe in-memory cache
# ---------------------------------------------------------------------------
class _Cache:
    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry and time.time() < entry["expires"]:
                return entry["value"]
            return None

    def set(self, key: str, value: Any, ttl: int) -> None:
        with self._lock:
            self._store[key] = {"value": value, "expires": time.time() + ttl}

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)


_cache = _Cache()
_req_id_counter = 0
_req_id_lock = threading.Lock()


def _next_id() -> int:
    global _req_id_counter
    with _req_id_lock:
        _req_id_counter += 1
        return _req_id_counter


# ---------------------------------------------------------------------------
# Low-level MCP transport helpers
# ---------------------------------------------------------------------------
def _post_jsonrpc(url: str, method: str, params: dict) -> Optional[dict]:
    """Send a single JSON-RPC 2.0 request and return the result dict or None."""
    payload = {
        "jsonrpc": "2.0",
        "id": _next_id(),
        "method": method,
        "params": params,
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=_REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        # Streamable HTTP may respond with SSE or plain JSON.
        content_type = response.headers.get("Content-Type", "")
        if "text/event-stream" in content_type:
            # Parse the first SSE data line
            for line in response.text.splitlines():
                line = line.strip()
                if line.startswith("data:"):
                    import json
                    raw = line[len("data:"):].strip()
                    parsed = json.loads(raw)
                    return parsed.get("result")
            return None
        else:
            parsed = response.json()
            if "error" in parsed:
                print(f"[NseMCP] JSON-RPC error from {url}: {parsed['error']}")
                return None
            return parsed.get("result")

    except requests.exceptions.Timeout:
        print(f"[NseMCP] Timeout connecting to {url}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"[NseMCP] Cannot reach {url} – network unavailable")
        return None
    except Exception as e:
        print(f"[NseMCP] Unexpected error calling {url} → {method}: {e}")
        return None


def _initialize(url: str) -> bool:
    """Send the MCP initialize handshake. Returns True on success."""
    result = _post_jsonrpc(
        url,
        "initialize",
        {
            "protocolVersion": _MCP_PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "clientInfo": _CLIENT_INFO,
        },
    )
    return result is not None


def _get_tools(url: str, cache_key: str) -> Optional[list]:
    """Discover and cache the tool list for the given MCP server."""
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached

    # Must initialize first
    if not _initialize(url):
        return None

    result = _post_jsonrpc(url, "tools/list", {})
    if result is None:
        return None

    tools = result.get("tools", [])
    _cache.set(cache_key, tools, _TOOLS_TTL)
    return tools


def _call_tool(url: str, tool_name: str, arguments: dict) -> Optional[Any]:
    """Call a named MCP tool with the given arguments."""
    result = _post_jsonrpc(
        url,
        "tools/call",
        {"name": tool_name, "arguments": arguments},
    )
    if result is None:
        return None
    # MCP tools/call returns { content: [ { type: "text", text: "..." } ] }
    content = result.get("content", [])
    if not content:
        return None
    # Concatenate all text parts
    import json
    text_parts = [item.get("text", "") for item in content if item.get("type") == "text"]
    combined = "\n".join(text_parts)
    # Try to parse as JSON
    try:
        return json.loads(combined)
    except (ValueError, TypeError):
        return combined if combined else None


# ---------------------------------------------------------------------------
# Symbol normalisation helpers
# ---------------------------------------------------------------------------
def _nse_symbol(yf_symbol: str) -> str:
    """
    Convert a yfinance-style symbol to an NSE-style symbol.
    e.g. RELIANCE.NS → RELIANCE, ^NSEI → NIFTY 50
    """
    sym = yf_symbol.upper().strip()
    # Strip exchange suffix
    sym = re.sub(r"\.(NS|BO)$", "", sym)
    # Index mappings
    index_map = {
        "^NSEI": "NIFTY 50",
        "^NSEBANK": "NIFTY BANK",
        "^CNXFIN": "NIFTY FIN SERVICE",
        "^INDIAVIX": "INDIA VIX",
        "^CNXSC": "NIFTY SMLCAP 100",
        "^BSESN": "SENSEX",
        "NIFTY_MIDCAP_50": "NIFTY MIDCAP 50",
    }
    return index_map.get(sym, sym)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
class NseMcpService:
    """
    Public interface for NSE MCP data.
    All methods return None on failure — callers MUST handle None gracefully.
    """

    # ---- Tool Discovery ------------------------------------------------
    @staticmethod
    def get_cmmkt_tools() -> Optional[list]:
        """List available tools on the CM Market Live MCP server."""
        return _get_tools(_CMMKT_URL, "tools:cmmkt")

    @staticmethod
    def get_bhavcopy_tools() -> Optional[list]:
        """List available tools on the NSE Bhavcopy MCP server."""
        return _get_tools(_BHAVCOPY_URL, "tools:bhavcopy")

    # ---- Live Quote ----------------------------------------------------
    @staticmethod
    def get_quote(symbol: str) -> Optional[Dict]:
        """
        Fetch a real-time NSE quote for the given symbol.
        Returns a dict with keys: ltp, open, high, low, close, volume,
        pct_change, change, year_high, year_low, last_updated — or None.
        """
        nse_sym = _nse_symbol(symbol)
        cache_key = f"quote:{nse_sym}"
        cached = _cache.get(cache_key)
        if cached is not None:
            return cached

        # Discover tools first
        tools = NseMcpService.get_cmmkt_tools()
        if tools is None:
            return None

        tool_names = [t.get("name", "") for t in tools]

        # Try common tool name patterns
        result = None
        for candidate in ("get_quote", "getQuote", "quote", "get_market_quote"):
            if candidate in tool_names:
                result = _call_tool(_CMMKT_URL, candidate, {"symbol": nse_sym})
                if result:
                    break

        # Fallback: use the first available tool
        if result is None and tool_names:
            result = _call_tool(_CMMKT_URL, tool_names[0], {"symbol": nse_sym})

        if result is None:
            return None

        # Normalise response — NSE API field names vary by tool version
        quote = _normalise_quote(result, nse_sym)
        if quote:
            _cache.set(cache_key, quote, _QUOTE_TTL)
        return quote

    # ---- Market Status -------------------------------------------------
    @staticmethod
    def get_market_status() -> Optional[Dict]:
        """
        Fetch NSE CM market status and key index snapshots.
        Returns a dict or None on failure.
        """
        cache_key = "market_status"
        cached = _cache.get(cache_key)
        if cached is not None:
            return cached

        tools = NseMcpService.get_cmmkt_tools()
        if tools is None:
            return None

        tool_names = [t.get("name", "") for t in tools]

        result = None
        for candidate in ("get_market_status", "marketStatus", "market_status", "getMarketStatus"):
            if candidate in tool_names:
                result = _call_tool(_CMMKT_URL, candidate, {})
                if result:
                    break

        if result is None and tool_names:
            # Try the first tool with no specific symbol requirement
            result = _call_tool(_CMMKT_URL, tool_names[0], {})

        if result is None:
            return None

        status = _normalise_market_status(result)
        if status:
            _cache.set(cache_key, status, _STATUS_TTL)
        return status

    # ---- Bhavcopy ------------------------------------------------------
    @staticmethod
    def get_bhavcopy(trade_date: Optional[str] = None) -> Optional[Dict]:
        """
        Fetch the NSE CM Bhavcopy (end-of-day data) for a given date.
        trade_date format: 'YYYY-MM-DD' or None for the most recent available.
        Returns a dict or None on failure.
        """
        cache_key = f"bhavcopy:{trade_date or 'latest'}"
        cached = _cache.get(cache_key)
        if cached is not None:
            return cached

        tools = NseMcpService.get_bhavcopy_tools()
        if tools is None:
            return None

        tool_names = [t.get("name", "") for t in tools]

        args = {}
        if trade_date:
            args["date"] = trade_date

        result = None
        for candidate in ("get_bhavcopy", "getBhavcopy", "bhavcopy", "cm_bhavcopy"):
            if candidate in tool_names:
                result = _call_tool(_BHAVCOPY_URL, candidate, args)
                if result:
                    break

        if result is None and tool_names:
            result = _call_tool(_BHAVCOPY_URL, tool_names[0], args)

        if result is None:
            return None

        bhavcopy = _normalise_bhavcopy(result)
        if bhavcopy:
            _cache.set(cache_key, bhavcopy, _BHAVCOPY_TTL)
        return bhavcopy

    # ---- Cache management ----------------------------------------------
    @staticmethod
    def invalidate_quote(symbol: str) -> None:
        _cache.delete(f"quote:{_nse_symbol(symbol)}")

    @staticmethod
    def invalidate_all() -> None:
        global _cache
        _cache = _Cache()


# ---------------------------------------------------------------------------
# Response normalisation helpers
# ---------------------------------------------------------------------------
def _get_field(data: Any, *keys) -> Any:
    """Try multiple field name candidates in a dict (or nested dicts)."""
    if not isinstance(data, dict):
        return None
    for key in keys:
        if key in data:
            return data[key]
        # Case-insensitive search
        for k, v in data.items():
            if k.lower() == key.lower():
                return v
    return None


def _safe_float(val, default=0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def _normalise_quote(raw: Any, symbol: str) -> Optional[Dict]:
    """
    Convert raw MCP tool response to a standardised quote dict.
    NSE API field names are inconsistent across tool versions, so we try
    multiple candidate keys.
    """
    # Unwrap nested structures
    if isinstance(raw, dict):
        # Some tools wrap data under 'data' or 'priceInfo'
        for wrapper in ("data", "priceInfo", "quote", "result"):
            if wrapper in raw and isinstance(raw[wrapper], dict):
                raw = raw[wrapper]
                break

    ltp = _safe_float(_get_field(raw, "lastPrice", "ltp", "LTP", "close", "Close", "lastTradedPrice"))
    if ltp == 0.0:
        return None  # No usable price — do not cache empty

    return {
        "symbol": symbol,
        "ltp": ltp,
        "open": _safe_float(_get_field(raw, "open", "Open", "openPrice")),
        "high": _safe_float(_get_field(raw, "dayHigh", "high", "High", "highPrice")),
        "low": _safe_float(_get_field(raw, "dayLow", "low", "Low", "lowPrice")),
        "prev_close": _safe_float(_get_field(raw, "previousClose", "prevClose", "close", "Close")),
        "volume": int(_safe_float(_get_field(raw, "totalTradedVolume", "volume", "Volume", "qty"), 0)),
        "change": _safe_float(_get_field(raw, "change", "Change", "priceChange")),
        "pct_change": _safe_float(_get_field(raw, "pChange", "percentChange", "pct_change", "changePercent")),
        "year_high": _safe_float(_get_field(raw, "weekHigh52", "yearHigh", "52WH", "high52", "fiftyTwoWeekHigh")),
        "year_low": _safe_float(_get_field(raw, "weekLow52", "yearLow", "52WL", "low52", "fiftyTwoWeekLow")),
        "last_updated": _get_field(raw, "lastUpdateTime", "timestamp", "updatedAt") or "",
        "source": "NSE_MCP",
    }


def _normalise_market_status(raw: Any) -> Optional[Dict]:
    """Convert raw market status response to a standardised dict."""
    if not isinstance(raw, dict):
        return {"raw": str(raw), "source": "NSE_MCP"}

    # Try to extract market open/close state
    is_open = _get_field(raw, "marketState", "isOpen", "status", "marketStatus")
    if isinstance(is_open, str):
        is_open = is_open.lower() in ("open", "true", "1", "market open")
    elif not isinstance(is_open, bool):
        is_open = None

    # Extract index data if present
    indices = []
    for key in ("indexList", "indices", "data", "marketData"):
        idx_data = _get_field(raw, key)
        if isinstance(idx_data, list):
            for entry in idx_data:
                if not isinstance(entry, dict):
                    continue
                indices.append({
                    "name": _get_field(entry, "index", "indexName", "name", "Index") or "",
                    "last": _safe_float(_get_field(entry, "last", "lastPrice", "value", "close")),
                    "change": _safe_float(_get_field(entry, "change", "Change")),
                    "pct_change": _safe_float(_get_field(entry, "percentChange", "pChange", "pct_change")),
                })
            break

    return {
        "is_open": is_open,
        "indices": indices,
        "raw": raw,
        "source": "NSE_MCP",
    }


def _normalise_bhavcopy(raw: Any) -> Optional[Dict]:
    """Convert raw bhavcopy response to a standardised dict."""
    if not raw:
        return None

    records = []
    if isinstance(raw, list):
        records = raw
    elif isinstance(raw, dict):
        for key in ("data", "records", "bhavcopy", "result"):
            if key in raw and isinstance(raw[key], list):
                records = raw[key]
                break
        if not records:
            records = [raw]

    normalised = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        normalised.append({
            "symbol": _get_field(rec, "SYMBOL", "symbol", "ticker") or "",
            "series": _get_field(rec, "SERIES", "series") or "EQ",
            "open": _safe_float(_get_field(rec, "OPEN", "open")),
            "high": _safe_float(_get_field(rec, "HIGH", "high")),
            "low": _safe_float(_get_field(rec, "LOW", "low")),
            "close": _safe_float(_get_field(rec, "CLOSE", "close")),
            "volume": int(_safe_float(_get_field(rec, "TOTTRDQTY", "volume", "qty"), 0)),
            "value": _safe_float(_get_field(rec, "TOTTRDVAL", "value", "turnover")),
            "trade_date": _get_field(rec, "TIMESTAMP", "date", "tradeDate") or "",
        })

    return {
        "records": normalised,
        "count": len(normalised),
        "source": "NSE_MCP",
    }
