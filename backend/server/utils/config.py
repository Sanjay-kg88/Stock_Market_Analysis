import os
import threading
from pathlib import Path
from dotenv import load_dotenv

# Resolve backend/.env explicitly regardless of current working directory
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_PATH = _BACKEND_DIR / ".env"

# Load initial environment variables
if _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH, override=False)
else:
    load_dotenv(override=False)


class Config:
    _lock = threading.Lock()
    _last_env_mtime = _ENV_PATH.stat().st_mtime if _ENV_PATH.exists() else 0.0

    ENV_PATH = str(_ENV_PATH)

    # Server & MongoDB
    PORT = int(os.getenv("PORT", 5000))
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/stock_market_platform")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "super_secret_jwt_key_for_stock_analysis_platform_123")
    JWT_EXPIRY_DAYS = int(os.getenv("JWT_EXPIRY_DAYS", 7))

    # Upstox API Configuration (Credentials must NEVER be logged or exposed)
    UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "").strip()
    UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "").strip()
    UPSTOX_ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()
    UPSTOX_ANALYTICS_TOKEN = os.getenv("UPSTOX_ANALYTICS_TOKEN", "").strip()
    UPSTOX_BASE_URL = "https://api.upstox.com"
    UPSTOX_TIMEZONE = "Asia/Kolkata"

    # NewsAPI
    NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()

    # ML Prediction Settings
    ML_PREDICTION_INTERVAL_MINUTES = int(os.getenv("ML_PREDICTION_INTERVAL_MINUTES", 15))
    ML_PREDICTION_HORIZON_MINUTES = int(os.getenv("ML_PREDICTION_HORIZON_MINUTES", 15))

    # Canonical Upstox Instrument Keys for Primary Indian Indices
    INDIA_VIX_KEY = "NSE_INDEX|India VIX"
    NIFTY_50_KEY = "NSE_INDEX|Nifty 50"
    BANK_NIFTY_KEY = "NSE_INDEX|Nifty Bank"
    SENSEX_KEY = "BSE_INDEX|SENSEX"
    FINNIFTY_KEY = "NSE_INDEX|Nifty Fin Service"
    NIFTY_IT_KEY = "NSE_INDEX|Nifty IT"
    NIFTY_MIDCAP_KEY = "NSE_INDEX|NIFTY MIDCAP 50"
    NIFTY_SMALLCAP_KEY = "NSE_INDEX|NIFTY SMLCAP 100"

    # Legacy symbol constants preserved for compatibility
    INDIA_VIX_TICKER = "^INDIAVIX"
    NIFTY_50_TICKER = "^NSEI"
    BANK_NIFTY_TICKER = "^NSEBANK"
    SENSEX_TICKER = "^BSESN"

    @classmethod
    def reload(cls) -> bool:
        """
        Securely reload configuration from backend/.env.
        Returns True if the env file was loaded/updated.
        """
        with cls._lock:
            if _ENV_PATH.exists():
                load_dotenv(dotenv_path=_ENV_PATH, override=True)
                cls._last_env_mtime = _ENV_PATH.stat().st_mtime
            else:
                load_dotenv(override=True)

            cls.PORT = int(os.getenv("PORT", cls.PORT))
            cls.MONGO_URI = os.getenv("MONGO_URI", cls.MONGO_URI)
            cls.JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", cls.JWT_SECRET_KEY)
            cls.JWT_EXPIRY_DAYS = int(os.getenv("JWT_EXPIRY_DAYS", cls.JWT_EXPIRY_DAYS))

            cls.UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "").strip()
            cls.UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "").strip()
            cls.UPSTOX_ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()
            cls.UPSTOX_ANALYTICS_TOKEN = os.getenv("UPSTOX_ANALYTICS_TOKEN", "").strip()
            cls.NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()

            cls.ML_PREDICTION_INTERVAL_MINUTES = int(os.getenv("ML_PREDICTION_INTERVAL_MINUTES", 15))
            cls.ML_PREDICTION_HORIZON_MINUTES = int(os.getenv("ML_PREDICTION_HORIZON_MINUTES", 15))
            return True

    @classmethod
    def has_env_changed(cls) -> bool:
        """Check whether backend/.env has been modified on disk since last load."""
        if not _ENV_PATH.exists():
            return False
        current_mtime = _ENV_PATH.stat().st_mtime
        return current_mtime > cls._last_env_mtime

    @classmethod
    def get_active_upstox_token(cls):
        """
        Returns (token, token_type) for Upstox API calls.
        Supports either UPSTOX_ACCESS_TOKEN or UPSTOX_ANALYTICS_TOKEN without requiring both.
        """
        if cls.UPSTOX_ACCESS_TOKEN:
            return cls.UPSTOX_ACCESS_TOKEN, "access_token"
        if cls.UPSTOX_ANALYTICS_TOKEN:
            return cls.UPSTOX_ANALYTICS_TOKEN, "analytics_token"
        return "", None

    @classmethod
    def get_safe_status(cls) -> dict:
        """Return non-sensitive credential configuration flags (never raw secrets)."""
        token, token_type = cls.get_active_upstox_token()
        return {
            "upstox_configured": bool(token),
            "active_token_type": token_type,
            "has_api_key": bool(cls.UPSTOX_API_KEY),
            "has_api_secret": bool(cls.UPSTOX_API_SECRET),
            "has_access_token": bool(cls.UPSTOX_ACCESS_TOKEN),
            "has_analytics_token": bool(cls.UPSTOX_ANALYTICS_TOKEN),
            "upstox_news_configured": bool(cls.UPSTOX_ANALYTICS_TOKEN or cls.UPSTOX_ACCESS_TOKEN),
            "has_news_api_key": bool(cls.NEWS_API_KEY),
            "ml_prediction_interval_minutes": cls.ML_PREDICTION_INTERVAL_MINUTES,
            "ml_prediction_horizon_minutes": cls.ML_PREDICTION_HORIZON_MINUTES,
        }
