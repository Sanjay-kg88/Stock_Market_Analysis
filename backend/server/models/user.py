from datetime import datetime
from bson import ObjectId
import bcrypt

class User:
    @staticmethod
    def create_user_document(username, email, password):
        # Hash password using bcrypt
        salt = bcrypt.gensalt(rounds=12)
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
        
        return {
            "username": username.strip(),
            "email": email.strip().lower(),
            "password_hash": password_hash,
            "created_at": datetime.utcnow(),
            "settings": {
                "theme": "dark",
                "currency": "INR",
                "notifications": True,
                "chart_preference": "candlestick",
                "default_timeframe": "1D"
            }
        }
        
    @staticmethod
    def verify_password(password, password_hash):
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception:
            return False

    @staticmethod
    def serialize_user(user_doc):
        if not user_doc:
            return None
        return {
            "id": str(user_doc["_id"]),
            "username": user_doc["username"],
            "email": user_doc["email"],
            "created_at": user_doc["created_at"].isoformat() if "created_at" in user_doc else None,
            "settings": user_doc.get("settings", {})
        }
