from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))

_FNO_UNDERLYING_MAP = {
    "NIFTY": Config.NIFTY_50_KEY,
    "NIFTY 50": Config.NIFTY_50_KEY,
    "NIFTY50": Config.NIFTY_50_KEY,
    "^NSEI": Config.NIFTY_50_KEY,
    "BANKNIFTY": Config.BANK_NIFTY_KEY,
    "BANK NIFTY": Config.BANK_NIFTY_KEY,
    "^NSEBANK": Config.BANK_NIFTY_KEY,
    "FINNIFTY": Config.FINNIFTY_KEY,
    "^CNXFIN": Config.FINNIFTY_KEY,
    "SENSEX": Config.SENSEX_KEY,
    "^BSESN": Config.SENSEX_KEY,
}


def _resolve_fno_underlying_key(underlying: str) -> str:
    u = (underlying or "NIFTY").strip().upper()
    if u in _FNO_UNDERLYING_MAP:
        return _FNO_UNDERLYING_MAP[u]
    rec = InstrumentService.resolve_instrument(u)
    if rec:
        return rec["instrument_key"]
    return Config.NIFTY_50_KEY


class FnoService:
    """
    Futures & Options analytics backed strictly by Upstox F&O APIs:
    - /v2/option/contract (expiries & contracts)
    - /v2/option/chain (strikes, call/put prices, OI, change in OI, PCR, IV, Greeks)
    - /v3/market-quote/option-greek (fallback Greeks enrichment when needed)
    - Instrument master + /v2/market-quote/quotes (futures contracts)
    Never fabricates unavailable Greeks, OI, or prices.
    """

    @staticmethod
    def get_expiries(underlying: str = "NIFTY") -> Dict[str, Any]:
        key = _resolve_fno_underlying_key(underlying)
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "underlying": underlying,
                "instrument_key": key,
                "expiries": [],
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "error": auth.get("error"),
            }

        res = UpstoxClientService.get_option_contracts(key)
        if not res.get("ok"):
            return {
                "underlying": underlying,
                "instrument_key": key,
                "expiries": [],
                "data_status": res.get("status", "DATA_UNAVAILABLE"),
                "error": res.get("error"),
            }

        contracts = res.get("data") or []
        expiries = sorted({str(c.get("expiry")) for c in contracts if c.get("expiry")})
        return {
            "underlying": underlying,
            "instrument_key": key,
            "expiries": expiries,
            "contracts_count": len(contracts),
            "data_status": auth.get("status", "LIVE"),
            "provider": "Upstox",
        }

    @staticmethod
    def get_option_chain(underlying: str = "NIFTY", expiry_date: Optional[str] = None, strike_window: int = 12) -> Dict[str, Any]:
        key = _resolve_fno_underlying_key(underlying)
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "underlying": underlying,
                "instrument_key": key,
                "expiry_date": expiry_date,
                "expiries": [],
                "rows": [],
                "summary": None,
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "error": auth.get("error"),
                "provider": "Upstox",
            }

        exp_res = FnoService.get_expiries(underlying)
        expiries = exp_res.get("expiries", [])
        if not expiry_date:
            if not expiries:
                return {
                    "underlying": underlying,
                    "instrument_key": key,
                    "expiry_date": None,
                    "expiries": [],
                    "rows": [],
                    "summary": None,
                    "data_status": exp_res.get("data_status", "DATA_UNAVAILABLE"),
                    "error": exp_res.get("error") or f"No active option expiries found for {underlying}.",
                    "provider": "Upstox",
                }
            expiry_date = expiries[0]

        chain_res = UpstoxClientService.get_option_chain(key, expiry_date)
        if not chain_res.get("ok"):
            return {
                "underlying": underlying,
                "instrument_key": key,
                "expiry_date": expiry_date,
                "expiries": expiries,
                "rows": [],
                "summary": None,
                "data_status": chain_res.get("status", "DATA_UNAVAILABLE"),
                "error": chain_res.get("error"),
                "provider": "Upstox",
            }

        raw_entries = chain_res.get("data") or []
        if not isinstance(raw_entries, list) or not raw_entries:
            return {
                "underlying": underlying,
                "instrument_key": key,
                "expiry_date": expiry_date,
                "expiries": expiries,
                "rows": [],
                "summary": None,
                "data_status": "DATA_UNAVAILABLE",
                "error": "Option chain returned empty data for selected expiry.",
                "provider": "Upstox",
            }

        spot_price = None
        total_call_oi = 0
        total_put_oi = 0
        total_call_oi_chg = 0
        total_put_oi_chg = 0
        parsed_rows = []

        for entry in raw_entries:
            strike = entry.get("strike_price")
            if strike is None:
                continue
            if spot_price is None and entry.get("underlying_spot_price"):
                spot_price = float(entry["underlying_spot_price"])

            ce = entry.get("call_options") or {}
            pe = entry.get("put_options") or {}
            ce_mkt = ce.get("market_data") or {}
            pe_mkt = pe.get("market_data") or {}
            ce_gk = ce.get("option_greeks") or {}
            pe_gk = pe.get("option_greeks") or {}

            ce_oi = int(ce_mkt.get("oi") or 0)
            pe_oi = int(pe_mkt.get("oi") or 0)
            ce_prev_oi = int(ce_mkt.get("prev_oi") or 0)
            pe_prev_oi = int(pe_mkt.get("prev_oi") or 0)
            ce_oi_chg = ce_oi - ce_prev_oi if ce_prev_oi else int(ce_mkt.get("oi_change") or 0)
            pe_oi_chg = pe_oi - pe_prev_oi if pe_prev_oi else int(pe_mkt.get("oi_change") or 0)

            total_call_oi += ce_oi
            total_put_oi += pe_oi
            total_call_oi_chg += ce_oi_chg
            total_put_oi_chg += pe_oi_chg

            parsed_rows.append({
                "strike_price": float(strike),
                "pcr_strike": round(pe_oi / ce_oi, 3) if ce_oi > 0 else None,
                "call": {
                    "instrument_key": ce.get("instrument_key"),
                    "ltp": ce_mkt.get("ltp"),
                    "volume": ce_mkt.get("volume"),
                    "oi": ce_oi,
                    "oi_change": ce_oi_chg,
                    "bid_price": ce_mkt.get("bid_price"),
                    "ask_price": ce_mkt.get("ask_price"),
                    "iv": ce_gk.get("iv"),
                    "delta": ce_gk.get("delta"),
                    "gamma": ce_gk.get("gamma"),
                    "theta": ce_gk.get("theta"),
                    "vega": ce_gk.get("vega"),
                },
                "put": {
                    "instrument_key": pe.get("instrument_key"),
                    "ltp": pe_mkt.get("ltp"),
                    "volume": pe_mkt.get("volume"),
                    "oi": pe_oi,
                    "oi_change": pe_oi_chg,
                    "bid_price": pe_mkt.get("bid_price"),
                    "ask_price": pe_mkt.get("ask_price"),
                    "iv": pe_gk.get("iv"),
                    "delta": pe_gk.get("delta"),
                    "gamma": pe_gk.get("gamma"),
                    "theta": pe_gk.get("theta"),
                    "vega": pe_gk.get("vega"),
                },
            })

        parsed_rows.sort(key=lambda r: r["strike_price"])

        # Compute genuine Max Pain from parsed strikes
        max_pain_strike = FnoService._compute_max_pain(parsed_rows)
        pcr = round(total_put_oi / total_call_oi, 3) if total_call_oi > 0 else None

        # Narrow around ATM strike if strike_window requested
        atm_strike = None
        display_rows = parsed_rows
        if spot_price and parsed_rows:
            atm_idx = min(range(len(parsed_rows)), key=lambda i: abs(parsed_rows[i]["strike_price"] - spot_price))
            atm_strike = parsed_rows[atm_idx]["strike_price"]
            if strike_window and strike_window > 0:
                start = max(0, atm_idx - strike_window)
                end = min(len(parsed_rows), atm_idx + strike_window + 1)
                display_rows = parsed_rows[start:end]

        return {
            "underlying": underlying,
            "instrument_key": key,
            "expiry_date": expiry_date,
            "expiries": expiries,
            "spot_price": spot_price,
            "atm_strike": atm_strike,
            "rows": display_rows,
            "total_strikes": len(parsed_rows),
            "summary": {
                "pcr": pcr,
                "max_pain": max_pain_strike,
                "total_call_oi": total_call_oi,
                "total_put_oi": total_put_oi,
                "total_call_oi_change": total_call_oi_chg,
                "total_put_oi_change": total_put_oi_chg,
            },
            "data_status": auth.get("status", "LIVE"),
            "last_updated": datetime.now(IST).isoformat(),
            "provider": "Upstox",
        }

    @staticmethod
    def _compute_max_pain(rows: List[Dict]) -> Optional[float]:
        if not rows:
            return None
        strikes = [r["strike_price"] for r in rows]
        min_pain = float("inf")
        best_strike = None
        for test_s in strikes:
            pain = 0.0
            for r in rows:
                k = r["strike_price"]
                ce_oi = r["call"]["oi"] or 0
                pe_oi = r["put"]["oi"] or 0
                if test_s > k:
                    pain += (test_s - k) * ce_oi
                elif test_s < k:
                    pain += (k - test_s) * pe_oi
            if pain < min_pain:
                min_pain = pain
                best_strike = test_s
        return best_strike

    @staticmethod
    def get_futures(underlying: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "underlying": underlying or "ALL",
                "contracts": [],
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "error": auth.get("error"),
                "provider": "Upstox",
            }

        contracts = InstrumentService.get_futures_contracts(underlying=underlying, limit=limit)
        if not contracts:
            # Force load master if F&O contracts aren't cached yet
            InstrumentService.ensure_loaded(force_download=True)
            contracts = InstrumentService.get_futures_contracts(underlying=underlying, limit=limit)

        if not contracts:
            return {
                "underlying": underlying or "ALL",
                "contracts": [],
                "data_status": "DATA_UNAVAILABLE",
                "error": f"No active futures contracts found for {underlying or 'query'}.",
                "provider": "Upstox",
            }

        keys = [c["instrument_key"] for c in contracts]
        quotes_res = UpstoxClientService.get_full_quotes(keys)
        quotes_map = quotes_res.get("data") or {} if quotes_res.get("ok") else {}

        # Upstox /v2/market-quote/quotes keys response by "NSE_FO:SYMBOL" or instrument_token
        by_token = {}
        for qk, qv in quotes_map.items():
            tok = qv.get("instrument_token")
            if tok:
                by_token[tok] = qv
            by_token[qk] = qv

        enriched = []
        for c in contracts:
            q = by_token.get(c["instrument_key"], {})
            ohlc = q.get("ohlc") or {}
            prev_close = ohlc.get("close")
            ltp = q.get("last_price")
            net_chg = q.get("net_change")
            if net_chg is None and ltp is not None and prev_close:
                net_chg = round(ltp - prev_close, 2)
            pct_chg = round((net_chg / prev_close) * 100, 2) if (net_chg is not None and prev_close) else None

            expiry_val = c.get("expiry")
            expiry_str = None
            if expiry_val:
                try:
                    if isinstance(expiry_val, (int, float)):
                        expiry_str = datetime.fromtimestamp(expiry_val / 1000.0, tz=IST).strftime("%Y-%m-%d")
                    else:
                        expiry_str = str(expiry_val)
                except Exception:
                    expiry_str = str(expiry_val)

            enriched.append({
                "instrument_key": c["instrument_key"],
                "trading_symbol": c["trading_symbol"],
                "underlying": c.get("underlying_symbol"),
                "exchange": c.get("exchange"),
                "expiry": expiry_str,
                "lot_size": c.get("lot_size"),
                "ltp": ltp,
                "open": ohlc.get("open"),
                "high": ohlc.get("high"),
                "low": ohlc.get("low"),
                "prev_close": prev_close,
                "change": net_chg,
                "change_percent": pct_chg,
                "volume": q.get("volume"),
                "oi": q.get("oi"),
                "oi_day_high": q.get("oi_day_high"),
                "oi_day_low": q.get("oi_day_low"),
            })

        return {
            "underlying": underlying or "ALL",
            "contracts": enriched,
            "data_status": auth.get("status", "LIVE"),
            "last_updated": datetime.now(IST).isoformat(),
            "provider": "Upstox",
        }
