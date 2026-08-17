import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    PORT = int(os.getenv("PORT", 5000))
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/stock_market_platform")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "super_secret_jwt_key_for_stock_analysis_platform_123")
    JWT_EXPIRY_DAYS = int(os.getenv("JWT_EXPIRY_DAYS", 7))
    NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
    
    # India VIX ticker symbols and key indices
    INDIA_VIX_TICKER = "^INDIAVIX"
    NIFTY_50_TICKER = "^NSEI"
    BANK_NIFTY_TICKER = "^NSEBANK"
    SENSEX_TICKER = "^BSESN"
