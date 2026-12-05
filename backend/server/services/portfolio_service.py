from datetime import datetime
from bson import ObjectId
import pandas as pd
from backend.server.database.mongodb import db
from backend.server.models.portfolio import PortfolioModel
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService


def _safe_float(val, default=0.0):
    try:
        import math
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return default


class PortfolioService:
    @staticmethod
    def add_transaction(user_id, symbol, shares, buy_price, purchase_date=None):
        if db.portfolio is None:
            return {"error": "Database is offline. Portfolio actions unavailable."}, 503

        symbol = symbol.upper().strip()
        shares = float(shares)
        buy_price = float(buy_price)
        if shares <= 0 or buy_price <= 0:
            return {"error": "Shares and buy price must be greater than zero."}, 400

        rec = StockService.resolve_instrument(symbol)
        canonical_sym = (rec.get("legacy_symbol") or symbol) if rec else symbol
        sector = rec.get("sector", "N/A") if rec else "Unknown"

        doc = PortfolioModel.create_holding_document(
            user_id, canonical_sym, shares, buy_price, sector, purchase_date
        )
        result = db.portfolio.insert_one(doc)
        resp = {"message": "Holding added successfully", "holding_id": str(result.inserted_id)}
        if not rec:
            resp["warning"] = f"{symbol} was not matched in Upstox instrument master; verify symbol (e.g., INFY.NS)."
        return resp, 201

    @staticmethod
    def get_portfolio_summary(user_id):
        if db.portfolio is None:
            return {"error": "Database is offline. Portfolio valuation unavailable."}, 503

        transactions = list(db.portfolio.find({"user_id": ObjectId(user_id)}))
        if not transactions:
            return {
                "total_investment": 0.0,
                "current_value": 0.0,
                "today_profit": 0.0,
                "total_profit": 0.0,
                "roi_percent": 0.0,
                "holdings": [],
                "sector_allocation": {},
                "stock_allocation": {},
                "asset_allocation": {"stocks": 0.0, "cash": 0.0, "cash_value": 0.0},
                "history": [],
                "data_note": None,
            }

        consolidated = {}
        for tx in transactions:
            sym = tx["symbol"]
            sh = tx["shares"]
            bp = tx["buy_price"]
            sec = tx.get("sector", "N/A")
            if sym not in consolidated:
                consolidated[sym] = {"symbol": sym, "shares": 0.0, "total_cost": 0.0, "sector": sec}
            if sh > 0:
                consolidated[sym]["shares"] += sh
                consolidated[sym]["total_cost"] += sh * bp
            else:
                abs_sh = abs(sh)
                prev_avg = consolidated[sym]["total_cost"] / consolidated[sym]["shares"] if consolidated[sym]["shares"] > 0 else bp
                consolidated[sym]["shares"] -= abs_sh
                consolidated[sym]["total_cost"] -= abs_sh * prev_avg

        active_holdings = {k: v for k, v in consolidated.items() if v["shares"] > 0.0001}
        if not active_holdings:
            return {
                "total_investment": 0.0,
                "current_value": 0.0,
                "today_profit": 0.0,
                "total_profit": 0.0,
                "roi_percent": 0.0,
                "holdings": [],
                "sector_allocation": {},
                "stock_allocation": {},
                "asset_allocation": {"stocks": 0.0, "cash": 0.0, "cash_value": 0.0},
                "history": [],
                "data_note": None,
            }

        symbols = list(active_holdings.keys())
        auth = UpstoxAuthService.get_status()
        batch = StockService.get_batch_quotes(symbols)
        quotes = batch.get("quotes", {})

        holdings_list = []
        total_investment = 0.0
        total_current_value = 0.0
        total_today_profit = 0.0

        for sym, holding in active_holdings.items():
            shares = holding["shares"]
            total_cost = max(holding["total_cost"], 0.0)
            avg_buy_price = total_cost / shares if shares > 0 else 0.0

            q = quotes.get(sym) or {}
            ltp = _safe_float(q.get("live_price"), 0.0)
            ps = q.get("data_status", "DATA UNAVAILABLE")
            if ltp <= 0:
                current_price = avg_buy_price
                ps = "Unavailable" if not auth.get("authenticated") else "DATA UNAVAILABLE"
                daily_change = 0.0
                pct_chg = 0.0
            else:
                current_price = ltp
                daily_change = _safe_float(q.get("price_change"), 0.0)
                pct_chg = _safe_float(q.get("price_change_percent"), 0.0)

            current_val = shares * current_price
            profit = current_val - total_cost
            roi = (profit / total_cost * 100) if total_cost > 0 else 0.0
            today_profit = shares * daily_change

            total_investment += total_cost
            total_current_value += current_val
            total_today_profit += today_profit

            holdings_list.append({
                "symbol": sym,
                "shares": round(shares, 4),
                "avg_buy_price": round(avg_buy_price, 2),
                "total_cost": round(total_cost, 2),
                "current_price": round(current_price, 2),
                "current_value": round(current_val, 2),
                "profit": round(profit, 2),
                "roi_percent": round(roi, 2),
                "today_profit": round(today_profit, 2),
                "today_pct_change": round(pct_chg, 2),
                "sector": q.get("sector") or holding["sector"],
                "price_source": ps,
                "exchange_timestamp": q.get("exchange_timestamp"),
            })

        total_profit = total_current_value - total_investment
        total_roi = (total_profit / total_investment * 100) if total_investment > 0 else 0.0

        sector_allocation = {}
        for h in holdings_list:
            sec = h["sector"]
            sector_allocation[sec] = sector_allocation.get(sec, 0.0) + h["current_value"]
        if total_current_value > 0:
            sector_allocation = {k: round(v / total_current_value * 100, 2) for k, v in sector_allocation.items()}

        stock_allocation = {
            h["symbol"]: round(h["current_value"] / total_current_value * 100, 2) if total_current_value > 0 else 0.0
            for h in holdings_list
        }

        # 7-day valuation history from Upstox daily candles
        history_curve = []
        data_note = None
        if auth.get("authenticated"):
            try:
                series_by_sym = {}
                for sym in symbols:
                    hres = StockService.get_stock_history(sym, "1M")
                    candles = hres.get("data", [])
                    if candles:
                        s = pd.DataFrame(candles).drop_duplicates("date_str").set_index("date_str")["close"].astype(float)
                        series_by_sym[sym] = s
                if series_by_sym:
                    close_df = pd.DataFrame(series_by_sym).ffill().dropna(how="all").tail(7)
                    for dt_str, row in close_df.iterrows():
                        val = 0.0
                        cost = 0.0
                        for sym in symbols:
                            sh = active_holdings[sym]["shares"]
                            bp_total = active_holdings[sym]["total_cost"]
                            cp = _safe_float(row.get(sym), 0.0)
                            if cp <= 0:
                                cp = bp_total / sh if sh > 0 else 0.0
                            val += sh * cp
                            cost += bp_total
                        history_curve.append({"date": dt_str, "valuation": round(val, 2), "profit": round(val - cost, 2)})
            except Exception as e:
                print(f"[PortfolioService] Upstox history error: {e}")

        unavail = [h["symbol"] for h in holdings_list if h["price_source"] in ("Unavailable", "DATA UNAVAILABLE")]
        if unavail:
            data_note = f"Live Upstox quote unavailable for: {', '.join(unavail)} ({auth.get('status')}). Shown at cost price."

        return {
            "total_investment": round(total_investment, 2),
            "current_value": round(total_current_value, 2),
            "today_profit": round(total_today_profit, 2),
            "total_profit": round(total_profit, 2),
            "roi_percent": round(total_roi, 2),
            "holdings": holdings_list,
            "sector_allocation": sector_allocation,
            "stock_allocation": stock_allocation,
            "asset_allocation": {"stocks": 100.0 if total_current_value > 0 else 0.0, "cash": 0.0, "cash_value": 0.0},
            "history": history_curve,
            "data_status": auth.get("status", "API_DISCONNECTED"),
            "data_note": data_note,
        }

    @staticmethod
    def sell_holding(user_id, symbol, shares):
        if db.portfolio is None:
            return {"error": "Database is offline. Portfolio actions unavailable."}, 503

        symbol = symbol.upper().strip()
        shares = float(shares)
        if shares <= 0:
            return {"error": "Shares count must be greater than zero."}, 400

        txs = list(db.portfolio.find({"user_id": ObjectId(user_id), "symbol": symbol}))
        total_active_shares = sum(tx["shares"] for tx in txs)
        if total_active_shares < shares:
            return {"error": f"Insufficient shares to sell. Active shares: {round(total_active_shares, 4)}"}, 400

        profile = StockService.get_stock_profile(symbol)
        sector = profile.get("sector", "N/A") if isinstance(profile, dict) else "N/A"
        live_price = _safe_float(profile.get("live_price"), 0.0) if isinstance(profile, dict) else 0.0

        doc = PortfolioModel.create_holding_document(user_id, symbol, -shares, live_price, sector)
        db.portfolio.insert_one(doc)
        return {"message": f"Successfully sold {shares} shares of {symbol} at ₹{live_price:.2f}"}, 200

    @staticmethod
    def delete_all_transactions(user_id, symbol):
        if db.portfolio is None:
            return {"error": "Database is offline."}, 503
        db.portfolio.delete_many({"user_id": ObjectId(user_id), "symbol": symbol.upper().strip()})
        return {"message": f"Deleted all transactions for {symbol}"}, 200
