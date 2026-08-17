from datetime import datetime
from bson import ObjectId

class WatchlistModel:
    @staticmethod
    def create_watchlist_document(user_id, symbol, target_price=None, stop_loss=None, notes=""):
        return {
            "user_id": ObjectId(user_id),
            "symbol": symbol.strip().upper(),
            "target_price": float(target_price) if target_price is not None else None,
            "stop_loss": float(stop_loss) if stop_loss is not None else None,
            "notes": str(notes),
            "added_at": datetime.utcnow()
        }

    @staticmethod
    def serialize_watchlist(watchlist_doc):
        if not watchlist_doc:
            return None
        return {
            "id": str(watchlist_doc["_id"]),
            "user_id": str(watchlist_doc["user_id"]),
            "symbol": watchlist_doc["symbol"],
            "target_price": watchlist_doc.get("target_price"),
            "stop_loss": watchlist_doc.get("stop_loss"),
            "notes": watchlist_doc.get("notes", ""),
            "added_at": watchlist_doc["added_at"].isoformat() if isinstance(watchlist_doc["added_at"], datetime) else watchlist_doc["added_at"]
        }
