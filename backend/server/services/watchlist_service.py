from bson import ObjectId
from backend.server.database.mongodb import db
from backend.server.models.watchlist import WatchlistModel
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService


class WatchlistService:
    @staticmethod
    def add_to_watchlist(user_id, symbol, target_price=None, stop_loss=None, notes=""):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist actions unavailable."}, 503

        rec = StockService.resolve_instrument(symbol)
        if not rec:
            return {"error": f"Symbol '{symbol}' not found in Upstox NSE/BSE instrument master."}, 400

        canonical_sym = rec.get("legacy_symbol") or rec.get("trading_symbol")
        existing = db.watchlist.find_one({"user_id": ObjectId(user_id), "symbol": canonical_sym})
        if existing:
            return {"message": f"{canonical_sym} is already in your watchlist"}, 200

        doc = WatchlistModel.create_watchlist_document(user_id, canonical_sym, target_price, stop_loss, notes)
        db.watchlist.insert_one(doc)
        UpstoxWebSocketService.subscribe([rec["instrument_key"]], mode="full")
        return {"message": f"Successfully added {canonical_sym} to watchlist"}, 201

    @staticmethod
    def get_watchlist_items(user_id):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist unavailable."}, 503

        items = list(db.watchlist.find({"user_id": ObjectId(user_id)}))
        if not items:
            return []

        symbols = [item["symbol"] for item in items]
        batch = StockService.get_batch_quotes(symbols)
        quotes = batch.get("quotes", {})

        # Ensure watchlist instruments are subscribed to WS
        keys = [q.get("instrument_key") for q in quotes.values() if q.get("instrument_key")]
        if keys:
            UpstoxWebSocketService.subscribe(keys, mode="full")

        results = []
        for item in items:
            sym = item["symbol"]
            q = quotes.get(sym) or {}
            ltp = float(q.get("live_price") or 0.0)
            chg = float(q.get("price_change") or 0.0)
            pct = float(q.get("price_change_percent") or 0.0)

            tgt = item.get("target_price")
            sl = item.get("stop_loss")
            target_reached = bool(ltp > 0 and tgt is not None and ltp >= tgt)
            stop_loss_triggered = bool(ltp > 0 and sl is not None and ltp <= sl)

            results.append({
                "id": str(item["_id"]),
                "symbol": sym,
                "instrument_key": q.get("instrument_key"),
                "name": q.get("name", sym),
                "current_price": round(ltp, 2) if ltp > 0 else None,
                "change": round(chg, 2) if ltp > 0 else None,
                "change_percent": round(pct, 2) if ltp > 0 else None,
                "target_price": tgt,
                "stop_loss": sl,
                "notes": item.get("notes", ""),
                "target_reached": target_reached,
                "stop_loss_triggered": stop_loss_triggered,
                "data_source": q.get("source", "Upstox"),
                "data_status": q.get("data_status", batch.get("data_status")),
                "exchange_timestamp": q.get("exchange_timestamp"),
                "added_at": item["added_at"].isoformat() if "added_at" in item else None,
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

        result = db.watchlist.update_one({"user_id": ObjectId(user_id), "symbol": symbol}, {"$set": update_fields})
        if result.matched_count == 0:
            return {"error": f"{symbol} not found in watchlist"}, 404
        return {"message": f"Successfully updated targets/notes for {symbol}"}, 200

    @staticmethod
    def remove_from_watchlist(user_id, symbol):
        if db.watchlist is None:
            return {"error": "Database is offline. Watchlist actions unavailable."}, 503

        symbol = symbol.upper().strip()
        result = db.watchlist.delete_one({"user_id": ObjectId(user_id), "symbol": symbol})
        if result.deleted_count == 0:
            return {"error": f"{symbol} not found in watchlist"}, 404
        return {"message": f"Successfully removed {symbol} from watchlist"}, 200
