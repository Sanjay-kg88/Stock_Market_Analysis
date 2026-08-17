from bson import ObjectId
import yfinance as yf
from backend.server.database.mongodb import db
from backend.server.models.watchlist import WatchlistModel
from backend.server.services.stock_service import StockService

class WatchlistService:
    @staticmethod
    def add_to_watchlist(user_id, symbol, target_price=None, stop_loss=None, notes=""):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist actions unavailable."}, 503
            
        symbol = symbol.upper().strip()
        
        # Check if already in watchlist
        existing = db.watchlist.find_one({
            "user_id": ObjectId(user_id),
            "symbol": symbol
        })
        if existing:
            return {"message": f"{symbol} is already in your watchlist"}, 200
            
        # Verify ticker validity
        profile = StockService.get_stock_profile(symbol)
        if isinstance(profile, dict) and "error" in profile:
            return {"error": f"Invalid stock symbol {symbol}"}, 400
            
        doc = WatchlistModel.create_watchlist_document(user_id, symbol, target_price, stop_loss, notes)
        db.watchlist.insert_one(doc)
        
        return {"message": f"Successfully added {symbol} to watchlist"}, 201

    @staticmethod
    def get_watchlist_items(user_id):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist unavailable."}, 503
            
        items = list(db.watchlist.find({"user_id": ObjectId(user_id)}))
        if not items:
            return []
            
        symbols = [item["symbol"] for item in items]
        
        # Batch query live price updates
        live_data = {}
        try:
            data = yf.download(symbols, period="1d", group_by="ticker", progress=False)
            for sym in symbols:
                try:
                    if len(symbols) == 1:
                        sym_df = data.dropna()
                    else:
                        sym_df = data[sym].dropna()
                        
                    if not sym_df.empty:
                        last_close = float(sym_df.iloc[-1]['Close'])
                        open_p = float(sym_df.iloc[-1]['Open'])
                        change = last_close - open_p
                        pct_change = (change / open_p) * 100 if open_p else 0.0
                        
                        live_data[sym] = {
                            "price": last_close,
                            "change": change,
                            "pct_change": pct_change
                        }
                except Exception:
                    pass
        except Exception:
            pass
            
        # Fallback individual checks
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
                    
        # Construct response items
        results = []
        for item in items:
            sym = item["symbol"]
            ld = live_data.get(sym, {"price": 0.0, "change": 0.0, "pct_change": 0.0})
            
            # Fetch company name from stock_service if cached or quickly lookup
            profile = StockService.get_stock_profile(sym)
            name = profile.get("name", sym) if isinstance(profile, dict) else sym
            
            # Fallback to profile price if live_data is throttled (0.0)
            final_price = ld["price"] if ld["price"] > 0 else (profile.get("live_price", 0.0) if isinstance(profile, dict) else 0.0)
            final_change = ld["change"] if ld["price"] > 0 else (profile.get("price_change", 0.0) if isinstance(profile, dict) else 0.0)
            final_pct = ld["pct_change"] if ld["price"] > 0 else (profile.get("price_change_percent", 0.0) if isinstance(profile, dict) else 0.0)
            
            # Detect target/stop-loss triggers
            tgt = item.get("target_price")
            sl = item.get("stop_loss")
            
            target_reached = False
            stop_loss_triggered = False
            
            if final_price > 0:
                if tgt is not None and final_price >= tgt:
                    target_reached = True
                if sl is not None and final_price <= sl:
                    stop_loss_triggered = True

            results.append({
                "id": str(item["_id"]),
                "symbol": sym,
                "name": name,
                "current_price": round(final_price, 2),
                "change": round(final_change, 2),
                "change_percent": round(final_pct, 2),
                "target_price": tgt,
                "stop_loss": sl,
                "notes": item.get("notes", ""),
                "target_reached": target_reached,
                "stop_loss_triggered": stop_loss_triggered,
                "added_at": item["added_at"].isoformat() if "added_at" in item else None
            })
            
        return results

    @staticmethod
    def update_watchlist_item(user_id, symbol, target_price=None, stop_loss=None, notes=""):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist actions unavailable."}, 503
            
        symbol = symbol.upper().strip()
        update_fields = {}
        
        if target_price is not None:
            update_fields["target_price"] = float(target_price) if target_price != "" else None
        if stop_loss is not None:
            update_fields["stop_loss"] = float(stop_loss) if stop_loss != "" else None
        if notes is not None:
            update_fields["notes"] = str(notes)
            
        if not update_fields:
            return {"message": "No fields to update"}, 200
            
        result = db.watchlist.update_one(
            {"user_id": ObjectId(user_id), "symbol": symbol},
            {"$set": update_fields}
        )
        
        if result.matched_count == 0:
            return {"error": f"{symbol} not found in watchlist"}, 404
            
        return {"message": f"Successfully updated targets/notes for {symbol}"}, 200

    @staticmethod
    def remove_from_watchlist(user_id, symbol):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist actions unavailable."}, 503
            
        symbol = symbol.upper().strip()
        result = db.watchlist.delete_one({
            "user_id": ObjectId(user_id),
            "symbol": symbol
        })
        
        if result.deleted_count == 0:
            return {"error": f"{symbol} not found in watchlist"}, 404
            
        return {"message": f"Successfully removed {symbol} from watchlist"}, 200
