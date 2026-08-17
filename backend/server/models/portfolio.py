from datetime import datetime
from bson import ObjectId

class PortfolioModel:
    @staticmethod
    def create_holding_document(user_id, symbol, shares, buy_price, sector="N/A", purchase_date=None):
        return {
            "user_id": ObjectId(user_id),
            "symbol": symbol.strip().upper(),
            "shares": float(shares),
            "buy_price": float(buy_price),
            "sector": sector,
            "purchase_date": purchase_date or datetime.utcnow()
        }

    @staticmethod
    def serialize_holding(holding_doc):
        if not holding_doc:
            return None
        return {
            "id": str(holding_doc["_id"]),
            "user_id": str(holding_doc["user_id"]),
            "symbol": holding_doc["symbol"],
            "shares": holding_doc["shares"],
            "buy_price": holding_doc["buy_price"],
            "sector": holding_doc.get("sector", "N/A"),
            "purchase_date": holding_doc["purchase_date"].isoformat() if isinstance(holding_doc["purchase_date"], datetime) else holding_doc["purchase_date"]
        }
