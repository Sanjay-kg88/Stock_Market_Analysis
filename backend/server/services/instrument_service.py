import gzip
import json
import os
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional
import requests
from backend.server.database.mongodb import db

_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
_DATA_DIR.mkdir(parents=True, exist_ok=True)
_CACHE_FILE = _DATA_DIR / "upstox_instruments_cache.json.gz"

_MASTER_URLS = [
    "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz",
    "https://assets.upstox.com/market-quote/instruments/exchange/BSE.json.gz",
]

# Built-in canonical index and flagship instrument-key metadata (keys ONLY, never prices)
_BUILTIN_INSTRUMENTS: List[Dict] = [
    # Major Indian Indices
    {"instrument_key": "NSE_INDEX|India VIX", "trading_symbol": "INDIA VIX", "legacy_symbol": "^INDIAVIX", "name": "India VIX Volatility Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Volatility"},
    {"instrument_key": "NSE_INDEX|Nifty 50", "trading_symbol": "NIFTY 50", "legacy_symbol": "^NSEI", "name": "NIFTY 50 Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Bank", "trading_symbol": "BANK NIFTY", "legacy_symbol": "^NSEBANK", "name": "NIFTY Bank Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "BSE_INDEX|SENSEX", "trading_symbol": "SENSEX", "legacy_symbol": "^BSESN", "name": "BSE SENSEX Index", "exchange": "BSE", "segment": "BSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Fin Service", "trading_symbol": "FINNIFTY", "legacy_symbol": "^CNXFIN", "name": "NIFTY Financial Services Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty IT", "trading_symbol": "NIFTY IT", "legacy_symbol": "^CNXIT", "name": "NIFTY IT Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|NIFTY MIDCAP 50", "trading_symbol": "NIFTY MIDCAP 50", "legacy_symbol": "NIFTY_MIDCAP_50.NS", "name": "NIFTY Midcap 50 Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Midcap 100", "trading_symbol": "NIFTY MIDCAP 100", "legacy_symbol": "NIFTY_MIDCAP_100.NS", "name": "NIFTY Midcap 100 Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|NIFTY SMLCAP 100", "trading_symbol": "NIFTY SMALLCAP 100", "legacy_symbol": "^CNXSC", "name": "NIFTY Smallcap 100 Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Auto", "trading_symbol": "NIFTY AUTO", "legacy_symbol": "^CNXAUTO", "name": "NIFTY Auto Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Pharma", "trading_symbol": "NIFTY PHARMA", "legacy_symbol": "^CNXPHARMA", "name": "NIFTY Pharma Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Metal", "trading_symbol": "NIFTY METAL", "legacy_symbol": "^CNXMETAL", "name": "NIFTY Metal Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Energy", "trading_symbol": "NIFTY ENERGY", "legacy_symbol": "^CNXENERGY", "name": "NIFTY Energy Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty FMCG", "trading_symbol": "NIFTY FMCG", "legacy_symbol": "^CNXFMCG", "name": "NIFTY FMCG Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty Realty", "trading_symbol": "NIFTY REALTY", "legacy_symbol": "^CNXREALTY", "name": "NIFTY Realty Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    {"instrument_key": "NSE_INDEX|Nifty PSU Bank", "trading_symbol": "NIFTY PSU BANK", "legacy_symbol": "^CNXPSUBANK", "name": "NIFTY PSU Bank Index", "exchange": "NSE", "segment": "NSE_INDEX", "instrument_type": "INDEX", "sector": "Indices"},
    # Flagship NSE Equities (bootstrapped keys prior to full master download; overridden/expanded by Upstox master)
    {"instrument_key": "NSE_EQ|INE002A01018", "trading_symbol": "RELIANCE", "legacy_symbol": "RELIANCE.NS", "name": "Reliance Industries Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE002A01018", "sector": "Energy"},
    {"instrument_key": "NSE_EQ|INE467B01029", "trading_symbol": "TCS", "legacy_symbol": "TCS.NS", "name": "Tata Consultancy Services Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE467B01029", "sector": "Technology"},
    {"instrument_key": "NSE_EQ|INE009A01021", "trading_symbol": "INFY", "legacy_symbol": "INFY.NS", "name": "Infosys Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE009A01021", "sector": "Technology"},
    {"instrument_key": "NSE_EQ|INE040A01034", "trading_symbol": "HDFCBANK", "legacy_symbol": "HDFCBANK.NS", "name": "HDFC Bank Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE040A01034", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE090A01021", "trading_symbol": "ICICIBANK", "legacy_symbol": "ICICIBANK.NS", "name": "ICICI Bank Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE090A01021", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE062A01020", "trading_symbol": "SBIN", "legacy_symbol": "SBIN.NS", "name": "State Bank of India", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE062A01020", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE154A01025", "trading_symbol": "ITC", "legacy_symbol": "ITC.NS", "name": "ITC Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE154A01025", "sector": "Consumer Defensive"},
    {"instrument_key": "NSE_EQ|INE397D01024", "trading_symbol": "BHARTIARTL", "legacy_symbol": "BHARTIARTL.NS", "name": "Bharti Airtel Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE397D01024", "sector": "Communication Services"},
    {"instrument_key": "NSE_EQ|INE155A01022", "trading_symbol": "TATAMOTORS", "legacy_symbol": "TATAMOTORS.NS", "name": "Tata Motors Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE155A01022", "sector": "Consumer Cyclical"},
    {"instrument_key": "NSE_EQ|INE075A01022", "trading_symbol": "WIPRO", "legacy_symbol": "WIPRO.NS", "name": "Wipro Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE075A01022", "sector": "Technology"},
    {"instrument_key": "NSE_EQ|INE860A01027", "trading_symbol": "HCLTECH", "legacy_symbol": "HCLTECH.NS", "name": "HCL Technologies Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE860A01027", "sector": "Technology"},
    {"instrument_key": "NSE_EQ|INE238A01034", "trading_symbol": "AXISBANK", "legacy_symbol": "AXISBANK.NS", "name": "Axis Bank Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE238A01034", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE237A01028", "trading_symbol": "KOTAKBANK", "legacy_symbol": "KOTAKBANK.NS", "name": "Kotak Mahindra Bank Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE237A01028", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE018A01030", "trading_symbol": "LT", "legacy_symbol": "LT.NS", "name": "Larsen & Toubro Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE018A01030", "sector": "Industrials"},
    {"instrument_key": "NSE_EQ|INE585B01010", "trading_symbol": "MARUTI", "legacy_symbol": "MARUTI.NS", "name": "Maruti Suzuki India Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE585B01010", "sector": "Consumer Cyclical"},
    {"instrument_key": "NSE_EQ|INE296A01024", "trading_symbol": "BAJFINANCE", "legacy_symbol": "BAJFINANCE.NS", "name": "Bajaj Finance Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE296A01024", "sector": "Financial Services"},
    {"instrument_key": "NSE_EQ|INE001A01036", "trading_symbol": "SUNPHARMA", "legacy_symbol": "SUNPHARMA.NS", "name": "Sun Pharmaceutical Industries Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE001A01036", "sector": "Healthcare"},
    {"instrument_key": "NSE_EQ|INE021A01026", "trading_symbol": "ASIANPAINT", "legacy_symbol": "ASIANPAINT.NS", "name": "Asian Paints Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE021A01026", "sector": "Basic Materials"},
    {"instrument_key": "NSE_EQ|INE280A01028", "trading_symbol": "TITAN", "legacy_symbol": "TITAN.NS", "name": "Titan Company Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE280A01028", "sector": "Consumer Cyclical"},
    {"instrument_key": "NSE_EQ|INE081A01020", "trading_symbol": "TATASTEEL", "legacy_symbol": "TATASTEEL.NS", "name": "Tata Steel Limited", "exchange": "NSE", "segment": "NSE_EQ", "instrument_type": "EQ", "isin": "INE081A01020", "sector": "Basic Materials"},
]

_ALIASES = {
    "RELIANCE INDUSTRIES": "RELIANCE.NS",
    "RIL": "RELIANCE.NS",
    "TATA CONSULTANCY": "TCS.NS",
    "TATA CONSULTANCY SERVICES": "TCS.NS",
    "INFOSYS": "INFY.NS",
    "HDFC": "HDFCBANK.NS",
    "HDFC BANK": "HDFCBANK.NS",
    "ICICI": "ICICIBANK.NS",
    "ICICI BANK": "ICICIBANK.NS",
    "SBI": "SBIN.NS",
    "STATE BANK": "SBIN.NS",
    "STATE BANK OF INDIA": "SBIN.NS",
    "AIRTEL": "BHARTIARTL.NS",
    "BHARTI AIRTEL": "BHARTIARTL.NS",
    "TATA MOTORS": "TATAMOTORS.NS",
    "INDIAVIX": "^INDIAVIX",
    "INDIA VIX": "^INDIAVIX",
    "VIX": "^INDIAVIX",
    "NIFTY": "^NSEI",
    "NIFTY50": "^NSEI",
    "NIFTY 50": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "BANK NIFTY": "^NSEBANK",
    "NIFTY BANK": "^NSEBANK",
    "FINNIFTY": "^CNXFIN",
    "FIN NIFTY": "^CNXFIN",
    "NIFTY FIN SERVICE": "^CNXFIN",
    "NIFTY IT": "^CNXIT",
    "MIDCAP": "NIFTY_MIDCAP_50.NS",
    "NIFTY MIDCAP": "NIFTY_MIDCAP_50.NS",
    "NIFTY MIDCAP 50": "NIFTY_MIDCAP_50.NS",
    "SMALLCAP": "^CNXSC",
    "SENSEX": "^BSESN",
    "BSE SENSEX": "^BSESN",
}


class InstrumentService:
    _lock = threading.Lock()
    _loaded = False
    _last_refresh = 0.0
    _by_key: Dict[str, Dict] = {}
    _by_symbol: Dict[str, Dict] = {}
    _by_legacy: Dict[str, Dict] = {}
    _equities_and_indices: List[Dict] = []
    _fo_instruments: List[Dict] = []
    _master_source = "builtin_bootstrap"

    @classmethod
    def _index_records(cls, records: List[Dict], source_label: str):
        by_key: Dict[str, Dict] = {}
        by_symbol: Dict[str, Dict] = {}
        by_legacy: Dict[str, Dict] = {}
        eq_idx: List[Dict] = []
        fo_list: List[Dict] = []

        # Seed builtin first so legacy_symbol & sector metadata survive
        builtin_by_key = {item["instrument_key"]: item for item in _BUILTIN_INSTRUMENTS}

        for raw in records:
            key = raw.get("instrument_key")
            if not key:
                continue
            segment = raw.get("segment") or ""
            exchange = raw.get("exchange") or (segment.split("_")[0] if "_" in segment else "")
            trading_symbol = (raw.get("trading_symbol") or raw.get("tradingsymbol") or raw.get("name") or "").strip()
            name = (raw.get("name") or trading_symbol).strip()
            inst_type = raw.get("instrument_type") or ""

            # Keep equities, indices, and F&O
            if segment not in ("NSE_EQ", "BSE_EQ", "NSE_INDEX", "BSE_INDEX", "NSE_FO", "BSE_FO"):
                continue

            # For EQ segments, keep standard equity series
            if segment == "NSE_EQ" and inst_type not in ("EQ", "BE", "BZ", "SM", "ST", ""):
                continue

            builtin_meta = builtin_by_key.get(key, {})
            legacy = raw.get("legacy_symbol") or builtin_meta.get("legacy_symbol")
            if not legacy:
                if segment == "NSE_EQ" and trading_symbol:
                    legacy = f"{trading_symbol}.NS"
                elif segment == "BSE_EQ" and trading_symbol:
                    legacy = f"{trading_symbol}.BO"
                else:
                    legacy = trading_symbol or key

            rec = {
                "instrument_key": key,
                "trading_symbol": trading_symbol.upper(),
                "legacy_symbol": legacy.upper(),
                "name": name,
                "exchange": exchange.upper(),
                "segment": segment,
                "instrument_type": inst_type,
                "isin": raw.get("isin") or builtin_meta.get("isin", ""),
                "sector": raw.get("sector") or builtin_meta.get("sector", "Equities" if "EQ" in segment else "Indices"),
                "lot_size": raw.get("lot_size", 1),
                "tick_size": raw.get("tick_size", 0.05),
                "expiry": raw.get("expiry"),
                "strike_price": raw.get("strike_price"),
                "underlying_symbol": (raw.get("underlying_symbol") or "").upper(),
                "underlying_key": raw.get("underlying_key") or "",
            }

            by_key[key] = rec
            if segment in ("NSE_EQ", "BSE_EQ", "NSE_INDEX", "BSE_INDEX"):
                eq_idx.append(rec)
                sym_upper = rec["trading_symbol"]
                # Prefer NSE_EQ / NSE_INDEX over BSE_EQ if trading_symbol collides
                if sym_upper and (sym_upper not in by_symbol or segment.startswith("NSE")):
                    by_symbol[sym_upper] = rec
                if rec["legacy_symbol"]:
                    by_legacy[rec["legacy_symbol"]] = rec
            elif segment in ("NSE_FO", "BSE_FO"):
                fo_list.append(rec)

        # Ensure all built-in entries exist even if missing from partial cache
        for item in _BUILTIN_INSTRUMENTS:
            if item["instrument_key"] not in by_key:
                by_key[item["instrument_key"]] = item
                eq_idx.append(item)
            if item["trading_symbol"].upper() not in by_symbol:
                by_symbol[item["trading_symbol"].upper()] = by_key[item["instrument_key"]]
            if item.get("legacy_symbol"):
                by_legacy[item["legacy_symbol"].upper()] = by_key[item["instrument_key"]]

        cls._by_key = by_key
        cls._by_symbol = by_symbol
        cls._by_legacy = by_legacy
        cls._equities_and_indices = eq_idx
        cls._fo_instruments = fo_list
        cls._loaded = True
        cls._master_source = source_label

    @classmethod
    def ensure_loaded(cls, force_download: bool = False):
        with cls._lock:
            now = time.time()
            if cls._loaded and not force_download and (now - cls._last_refresh < 86400):
                return

            # 1. Try local disk cache if fresh (< 24h)
            if not force_download and _CACHE_FILE.exists():
                age = now - _CACHE_FILE.stat().st_mtime
                if age < 86400:
                    try:
                        with gzip.open(_CACHE_FILE, "rt", encoding="utf-8") as f:
                            cached_records = json.load(f)
                        if isinstance(cached_records, list) and len(cached_records) > 0:
                            cls._index_records(cached_records, "upstox_master_disk_cache")
                            cls._last_refresh = now
                            return
                    except Exception as e:
                        print(f"[InstrumentService] Disk cache load skipped: {e}")

            # 2. Seed builtin immediately so app never blocks if offline
            if not cls._loaded:
                cls._index_records(_BUILTIN_INSTRUMENTS, "builtin_bootstrap")
                cls._last_refresh = now

            # 3. Try downloading official Upstox master files
            if force_download or not _CACHE_FILE.exists() or (now - _CACHE_FILE.stat().st_mtime >= 86400):
                cls._download_master_async_or_sync(sync=force_download)

    @classmethod
    def _download_master_async_or_sync(cls, sync: bool = False):
        def _worker():
            combined: List[Dict] = []
            for url in _MASTER_URLS:
                try:
                    resp = requests.get(url, timeout=20)
                    if resp.status_code == 200:
                        data = json.loads(gzip.decompress(resp.content).decode("utf-8"))
                        if isinstance(data, list):
                            for row in data:
                                seg = row.get("segment", "")
                                if seg in ("NSE_EQ", "BSE_EQ", "NSE_INDEX", "BSE_INDEX", "NSE_FO", "BSE_FO"):
                                    combined.append({
                                        "instrument_key": row.get("instrument_key"),
                                        "trading_symbol": row.get("trading_symbol") or row.get("tradingsymbol"),
                                        "name": row.get("name"),
                                        "exchange": row.get("exchange"),
                                        "segment": seg,
                                        "instrument_type": row.get("instrument_type"),
                                        "isin": row.get("isin"),
                                        "lot_size": row.get("lot_size", 1),
                                        "tick_size": row.get("tick_size", 0.05),
                                        "expiry": row.get("expiry"),
                                        "strike_price": row.get("strike_price"),
                                        "underlying_symbol": row.get("underlying_symbol"),
                                        "underlying_key": row.get("underlying_key"),
                                    })
                except Exception as e:
                    print(f"[InstrumentService] Could not fetch Upstox master {url}: {e}")

            if combined:
                try:
                    with gzip.open(_CACHE_FILE, "wt", encoding="utf-8") as f:
                        json.dump(combined, f)
                except Exception as e:
                    print(f"[InstrumentService] Cache write warning: {e}")

                with cls._lock:
                    cls._index_records(combined, "upstox_official_master")
                    cls._last_refresh = time.time()

                # Persist lightweight EQ/INDEX directory to MongoDB if online
                if db.instruments is not None:
                    try:
                        eq_docs = [r for r in cls._equities_and_indices[:2500]]
                        for doc in eq_docs:
                            db.instruments.update_one(
                                {"instrument_key": doc["instrument_key"]},
                                {"$set": doc},
                                upsert=True,
                            )
                    except Exception:
                        pass

        if sync:
            _worker()
        else:
            t = threading.Thread(target=_worker, daemon=True, name="UpstoxMasterLoader")
            t.start()

    @classmethod
    def resolve_instrument(cls, symbol_or_key: str) -> Optional[Dict]:
        """
        Resolve any symbol, alias, legacy yfinance ticker (RELIANCE.NS, ^NSEI, ^INDIAVIX),
        or Upstox instrument_key (NSE_EQ|INE002A01018) to its canonical Upstox record.
        """
        cls.ensure_loaded()
        if not symbol_or_key:
            return cls._by_legacy.get("RELIANCE.NS")

        raw = symbol_or_key.strip()
        upper = raw.upper()

        # 1. Exact instrument_key match (case-sensitive for index names like 'NSE_INDEX|Nifty 50')
        if "|" in raw:
            if raw in cls._by_key:
                return cls._by_key[raw]
            for k, v in cls._by_key.items():
                if k.upper() == upper:
                    return v

        # 2. Alias lookup
        if upper in _ALIASES:
            mapped = _ALIASES[upper]
            if mapped in cls._by_legacy:
                return cls._by_legacy[mapped]

        # 3. Direct legacy symbol match (e.g. RELIANCE.NS, TCS.BO, ^NSEI)
        if upper in cls._by_legacy:
            return cls._by_legacy[upper]

        # 4. Direct trading symbol match (e.g. RELIANCE, TCS, INFY)
        clean_sym = upper.replace(".NS", "").replace(".BO", "")
        if clean_sym in cls._by_symbol:
            return cls._by_symbol[clean_sym]

        # 5. Specific .BO lookup if requested
        if upper.endswith(".BO"):
            for item in cls._equities_and_indices:
                if item["exchange"] == "BSE" and item["trading_symbol"] == clean_sym:
                    return item

        return None

    @classmethod
    def resolve_instrument_key(cls, symbol_or_key: str) -> Optional[str]:
        rec = cls.resolve_instrument(symbol_or_key)
        return rec["instrument_key"] if rec else None

    @classmethod
    def search_instruments(cls, query: str = "", segment: Optional[str] = None, limit: int = 25) -> List[Dict]:
        """Search across all NSE/BSE equities and indices from Upstox instrument master."""
        cls.ensure_loaded()
        q = (query or "").strip().upper()

        pool = cls._equities_and_indices
        if segment:
            seg_u = segment.upper()
            pool = [r for r in pool if r.get("segment") == seg_u]

        if not q:
            # Return flagship indices + stocks first
            builtins = [cls._by_key[b["instrument_key"]] for b in _BUILTIN_INSTRUMENTS if b["instrument_key"] in cls._by_key]
            return [cls._format_search_item(x) for x in builtins[:limit]]

        # Resolve alias if exact alias matched
        alias_target = _ALIASES.get(q)
        scored = []
        seen_keys = set()

        for rec in pool:
            key = rec["instrument_key"]
            if key in seen_keys:
                continue
            tsym = rec.get("trading_symbol", "")
            lsym = rec.get("legacy_symbol", "")
            name = rec.get("name", "").upper()
            isin = rec.get("isin", "").upper()

            score = 0
            if alias_target and lsym == alias_target:
                score = 100
            elif tsym == q or lsym == q:
                score = 95
            elif tsym.startswith(q):
                score = 80 + (10 if rec.get("exchange") == "NSE" else 0)
            elif q in tsym:
                score = 60 + (5 if rec.get("exchange") == "NSE" else 0)
            elif q in name:
                score = 45 + (5 if rec.get("exchange") == "NSE" else 0)
            elif q == isin:
                score = 90

            if score > 0:
                seen_keys.add(key)
                scored.append((score, rec))

        scored.sort(key=lambda x: (-x[0], len(x[1].get("trading_symbol", "")), x[1].get("trading_symbol", "")))
        return [cls._format_search_item(rec) for _, rec in scored[:limit]]

    @staticmethod
    def _format_search_item(rec: Dict) -> Dict:
        return {
            "symbol": rec.get("legacy_symbol") or rec.get("trading_symbol"),
            "trading_symbol": rec.get("trading_symbol"),
            "instrument_key": rec.get("instrument_key"),
            "name": rec.get("name"),
            "exchange": rec.get("exchange"),
            "segment": rec.get("segment"),
            "instrument_type": rec.get("instrument_type"),
            "sector": rec.get("sector", "Equities"),
            "isin": rec.get("isin", ""),
        }

    @classmethod
    def get_all_indices(cls) -> List[Dict]:
        cls.ensure_loaded()
        return [r for r in cls._equities_and_indices if r.get("segment") in ("NSE_INDEX", "BSE_INDEX")]

    @classmethod
    def get_futures_contracts(cls, underlying: Optional[str] = None, limit: int = 50) -> List[Dict]:
        cls.ensure_loaded()
        u = (underlying or "").upper().replace(".NS", "").replace(".BO", "").strip()
        if u in ("NIFTY 50", "NIFTY50", "^NSEI"):
            u = "NIFTY"
        elif u in ("BANK NIFTY", "NIFTY BANK", "^NSEBANK"):
            u = "BANKNIFTY"
        elif u in ("NIFTY FIN SERVICE", "^CNXFIN"):
            u = "FINNIFTY"

        matches = []
        for rec in cls._fo_instruments:
            if rec.get("instrument_type") not in ("FUT", "FUTIDX", "FUTSTK"):
                continue
            if u and rec.get("underlying_symbol") != u and not rec.get("trading_symbol", "").startswith(u):
                continue
            matches.append(rec)

        matches.sort(key=lambda r: (r.get("expiry") or 0, r.get("trading_symbol", "")))
        return matches[:limit]

    @classmethod
    def get_stats(cls) -> Dict:
        cls.ensure_loaded()
        return {
            "loaded": cls._loaded,
            "source": cls._master_source,
            "equities_and_indices_count": len(cls._equities_and_indices),
            "fo_contracts_count": len(cls._fo_instruments),
            "total_indexed": len(cls._by_key),
        }
