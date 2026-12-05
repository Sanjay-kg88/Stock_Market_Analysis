from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from backend.server.utils.config import Config


class Database:
    def __init__(self):
        self.client = None
        self.db = None
        self.users = None
        self.portfolio = None
        self.watchlist = None
        self.predictions = None
        self.predictions_log = None
        self.news_cache = None
        self.settings = None
        self.historical_candles = None
        self.india_vix_history = None
        self.market_snapshots = None
        self.model_metadata = None
        self.model_performance = None
        self.feature_importance = None
        self.market_alerts = None
        self.instruments = None

    def connect(self):
        try:
            print(f"Connecting to MongoDB at: {Config.MONGO_URI} ...")
            self.client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=3000)
            self.client.admin.command("ping")

            db_name = Config.MONGO_URI.split("/")[-1] if "/" in Config.MONGO_URI.split("//")[-1] else "stock_market_platform"
            if "?" in db_name:
                db_name = db_name.split("?")[0]
            if not db_name:
                db_name = "stock_market_platform"

            self.db = self.client[db_name]

            # Core collections
            self.users = self.db["users"]
            self.portfolio = self.db["portfolio"]
            self.watchlist = self.db["watchlist"]
            self.predictions = self.db["predictions"]
            self.predictions_log = self.db["predictions_log"]
            self.news_cache = self.db["news_cache"]
            self.settings = self.db["settings"]

            # Upstox & ML analytics collections
            self.historical_candles = self.db["historical_candles"]
            self.india_vix_history = self.db["india_vix_history"]
            self.market_snapshots = self.db["market_snapshots"]
            self.model_metadata = self.db["model_metadata"]
            self.model_performance = self.db["model_performance"]
            self.feature_importance = self.db["feature_importance"]
            self.market_alerts = self.db["market_alerts"]
            self.instruments = self.db["instruments"]

            self._ensure_indexes()

            print(f"Successfully connected to MongoDB database: {db_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError):
            print("\n" + "=" * 80)
            print("DATABASE CONNECTION ERROR:")
            print(f"Could not connect to MongoDB at {Config.MONGO_URI}")
            print("Please ensure MongoDB is installed and running locally, or check your MONGO_URI in .env.")
            print("Continuing in offline mode (database operations unavailable, API still loads).")
            print("=" * 80 + "\n")
            self.db = None
            return False

    def _ensure_indexes(self):
        """Create indexes and TTL retention policies safely."""
        try:
            self.users.create_index("email", unique=True)
            self.users.create_index("username", unique=True)

            self.portfolio.create_index([("user_id", ASCENDING), ("symbol", ASCENDING)])
            self.watchlist.create_index([("user_id", ASCENDING), ("symbol", ASCENDING)], unique=True)

            self.predictions.create_index([("symbol", ASCENDING), ("created_at", DESCENDING)])
            self.predictions_log.create_index([("symbol", ASCENDING), ("timestamp", DESCENDING)])

            self.historical_candles.create_index(
                [("instrument_key", ASCENDING), ("timeframe", ASCENDING), ("timestamp", ASCENDING)],
                unique=True,
            )
            self.india_vix_history.create_index(
                [("interval", ASCENDING), ("timestamp", ASCENDING)],
                unique=True,
            )
            # Retain periodic market snapshots for 7 days (never store raw WS tick firehose indefinitely)
            self.market_snapshots.create_index("captured_at", expireAfterSeconds=7 * 86400)
            self.market_snapshots.create_index([("instrument_key", ASCENDING), ("captured_at", DESCENDING)])

            self.news_cache.create_index("symbol")
            self.news_cache.create_index("updated_at", expireAfterSeconds=24 * 3600)

            self.model_metadata.create_index("symbol", unique=True)
            self.model_performance.create_index([("symbol", ASCENDING), ("evaluated_at", DESCENDING)])
            self.feature_importance.create_index([("symbol", ASCENDING), ("updated_at", DESCENDING)])
            self.market_alerts.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
            self.instruments.create_index("instrument_key", unique=True)
            self.instruments.create_index([("trading_symbol", ASCENDING), ("exchange", ASCENDING)])
        except Exception as e:
            print(f"[MongoDB] Index creation notice: {e}")


# Export singleton database instance
db = Database()
