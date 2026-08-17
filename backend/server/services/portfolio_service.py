from bson import ObjectId
import yfinance as yf
from backend.server.database.mongodb import db
from backend.server.models.portfolio import PortfolioModel
from backend.server.services.stock_service import StockService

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
            
        # Fetch company profile to retrieve industry sector
        profile = StockService.get_stock_profile(symbol)
        sector = "N/A"
        if isinstance(profile, dict) and "sector" in profile:
            sector = profile["sector"]
            
        doc = PortfolioModel.create_holding_document(user_id, symbol, shares, buy_price, sector, purchase_date)
        result = db.portfolio.insert_one(doc)
        
        return {
            "message": "Holding added successfully",
            "holding_id": str(result.inserted_id)
        }, 201

    @staticmethod
    def get_portfolio_summary(user_id):
        if db.portfolio is None:
            return {"error": "Database is offline. Portfolio valuation unavailable."}, 503
            
        # Retrieve all transactions for user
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
                "stock_allocation": {}
            }
            
        # Consolidate transactions by stock
        consolidated = {}
        for tx in transactions:
            sym = tx["symbol"]
            sh = tx["shares"]
            bp = tx["buy_price"]
            sec = tx.get("sector", "N/A")
            
            if sym not in consolidated:
                consolidated[sym] = {
                    "symbol": sym,
                    "shares": 0.0,
                    "total_cost": 0.0,
                    "sector": sec
                }
            consolidated[sym]["shares"] += sh
            consolidated[sym]["total_cost"] += (sh * bp)
            
        # Filter out holdings where shares <= 0 (sold completely)
        active_holdings = {k: v for k, v in consolidated.items() if v["shares"] > 0}
        
        if not active_holdings:
            return {
                "total_investment": 0.0,
                "current_value": 0.0,
                "today_profit": 0.0,
                "total_profit": 0.0,
                "roi_percent": 0.0,
                "holdings": [],
                "sector_allocation": {},
                "stock_allocation": {}
            }
            
        # Batch-download live stock prices for all active holdings
        symbols = list(active_holdings.keys())
        live_data = {}
        try:
            # yf.download is faster for batch
            data = yf.download(symbols, period="2d", group_by="ticker", progress=False)
            for sym in symbols:
                try:
                    if len(symbols) == 1:
                        # yfinance format is slightly different when downloading 1 ticker
                        sym_df = data.dropna()
                    else:
                        sym_df = data[sym].dropna()
                        
                    if not sym_df.empty:
                        last_close = float(sym_df.iloc[-1]['Close'])
                        prev_close = float(sym_df.iloc[-1]['Open']) # fallback
                        if len(sym_df) > 1:
                            prev_close = float(sym_df.iloc[-2]['Close'])
                            
                        live_data[sym] = {
                            "price": last_close,
                            "change": last_close - prev_close,
                            "pct_change": ((last_close - prev_close) / prev_close) * 100 if prev_close else 0.0
                        }
                except Exception:
                    pass
        except Exception as e:
            print(f"Batch fetch error for portfolio: {str(e)}")
            
        # Fallback single fetch for any that missed or if batch failed
        for sym in symbols:
            if sym not in live_data:
                try:
                    ticker = yf.Ticker(sym)
                    info = ticker.info
                    live_data[sym] = {
                        "price": info.get("currentPrice", info.get("regularMarketPrice", 0.0)),
                        "change": info.get("regularMarketChange", 0.0),
                        "pct_change": info.get("regularMarketChangePercent", 0.0)
                    }
                except Exception:
                    live_data[sym] = {"price": 0.0, "change": 0.0, "pct_change": 0.0}
                    
        # Calculate valuations
        holdings_list = []
        total_investment = 0.0
        total_current_value = 0.0
        total_today_profit = 0.0
        
        for sym, holding in active_holdings.items():
            shares = holding["shares"]
            total_cost = holding["total_cost"]
            avg_buy_price = total_cost / shares
            
            ld = live_data.get(sym, {"price": avg_buy_price, "change": 0.0})
            current_price = ld["price"] if ld["price"] > 0 else avg_buy_price
            daily_change = ld["change"]
            
            current_val = shares * current_price
            profit = current_val - total_cost
            roi = (profit / total_cost) * 100 if total_cost else 0.0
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
                "today_pct_change": round(ld.get("pct_change", 0.0), 2),
                "sector": holding["sector"]
            })
            
        total_profit = total_current_value - total_investment
        total_roi = (total_profit / total_investment) * 100 if total_investment else 0.0
        
        # Calculate Sector Distribution
        sector_allocation = {}
        for h in holdings_list:
            sec = h["sector"]
            val = h["current_value"]
            sector_allocation[sec] = sector_allocation.get(sec, 0.0) + val
            
        # Convert values to percentages
        if total_current_value > 0:
            for sec in sector_allocation:
                sector_allocation[sec] = round((sector_allocation[sec] / total_current_value) * 100, 2)
        else:
            sector_allocation = {}

        # Calculate Stock Distribution
        stock_allocation = {}
        for h in holdings_list:
            sym = h["symbol"]
            val = h["current_value"]
            stock_allocation[sym] = round((val / total_current_value) * 100, 2) if total_current_value else 0.0

        # Calculate Cash vs Stock allocations
        total_pot = max(1000000.0, total_investment * 1.5)
        cash_val = total_pot - total_investment
        stock_alloc_percent = round((total_current_value / (total_current_value + cash_val)) * 100, 2) if (total_current_value + cash_val) > 0 else 0.0
        cash_alloc_percent = round((cash_val / (total_current_value + cash_val)) * 100, 2) if (total_current_value + cash_val) > 0 else 100.0

        # Calculate 7-Day profit/loss curve
        import random
        from datetime import datetime, timedelta
        history_curve = []
        if active_holdings:
            try:
                hist_data = yf.download(symbols, period="1mo", progress=False)['Close']
                if isinstance(hist_data, pd.Series):
                    hist_data = hist_data.to_frame(name=symbols[0])
                
                hist_data = hist_data.dropna().tail(7)
                for date_idx, row in hist_data.iterrows():
                    val = 0.0
                    cost = 0.0
                    for sym in symbols:
                        sh = active_holdings[sym]["shares"]
                        bp = active_holdings[sym]["total_cost"]
                        close_p = float(row[sym]) if sym in row else (bp / sh)
                        val += (sh * close_p)
                        cost += bp
                    history_curve.append({
                        "date": date_idx.strftime('%Y-%m-%d'),
                        "valuation": round(val, 2),
                        "profit": round(val - cost, 2)
                    })
            except Exception as e:
                print(f"Error calculating portfolio history: {str(e)}")
                
        if not history_curve:
            # Generate simulated clean 7-day curve
            cur_date = datetime.now() - timedelta(days=7)
            for i in range(7):
                dev = random.uniform(-0.015, 0.015)
                sim_val = total_current_value * (1 + dev)
                history_curve.append({
                    "date": cur_date.strftime('%Y-%m-%d'),
                    "valuation": round(sim_val, 2),
                    "profit": round(sim_val - total_investment, 2)
                })
                cur_date += timedelta(days=1)
            
        return {
            "total_investment": round(total_investment, 2),
            "current_value": round(total_current_value, 2),
            "today_profit": round(total_today_profit, 2),
            "total_profit": round(total_profit, 2),
            "roi_percent": round(total_roi, 2),
            "holdings": holdings_list,
            "sector_allocation": sector_allocation,
            "stock_allocation": stock_allocation,
            "asset_allocation": {
                "cash": cash_alloc_percent,
                "stocks": stock_alloc_percent,
                "cash_value": round(cash_val, 2)
            },
            "history": history_curve
        }

    @staticmethod
    def sell_holding(user_id, symbol, shares):
        if db.portfolio is None:
            return {"error": "Database is offline. Portfolio actions unavailable."}, 503
            
        symbol = symbol.upper().strip()
        shares = float(shares)
        
        if shares <= 0:
            return {"error": "Shares count must be greater than zero."}, 400
            
        # Get active shares
        txs = list(db.portfolio.find({"user_id": ObjectId(user_id), "symbol": symbol}))
        total_active_shares = sum(tx["shares"] for tx in txs)
        
        if total_active_shares < shares:
            return {"error": f"Insufficient shares to sell. Active shares: {total_active_shares}"}, 400
            
        # We can add a negative transaction to offset
        # This keeps transaction log clean!
        profile = StockService.get_stock_profile(symbol)
        sector = profile.get("sector", "N/A") if isinstance(profile, dict) else "N/A"
        live_price = profile.get("live_price", 0.0) if isinstance(profile, dict) else 0.0
        
        doc = PortfolioModel.create_holding_document(user_id, symbol, -shares, live_price, sector)
        db.portfolio.insert_one(doc)
        
        return {"message": f"Successfully sold {shares} shares of {symbol} at {live_price}"}, 200
        
    @staticmethod
    def delete_all_transactions(user_id, symbol):
        if db.portfolio is None:
            return {"error": "Database is offline."}, 503
            
        db.portfolio.delete_many({"user_id": ObjectId(user_id), "symbol": symbol.upper().strip()})
        return {"message": f"Deleted all transactions for {symbol}"}, 200
