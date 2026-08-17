import sys
from pymongo import MongoClient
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
        self.news_cache = None
        self.settings = None

    def connect(self):
        try:
            # Connect to MongoDB with a 3-second server selection timeout
            print(f"Connecting to MongoDB at: {Config.MONGO_URI} ...")
            self.client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=3000)
            
            # Trigger connection check
            self.client.admin.command('ping')
            
            # Extract database name from URI, default to 'stock_market_platform'
            db_name = Config.MONGO_URI.split('/')[-1] if '/' in Config.MONGO_URI.split('//')[-1] else 'stock_market_platform'
            if '?' in db_name:
                db_name = db_name.split('?')[0]
            if not db_name:
                db_name = 'stock_market_platform'
                
            self.db = self.client[db_name]
            
            # Setup collection references
            self.users = self.db['users']
            self.portfolio = self.db['portfolio']
            self.watchlist = self.db['watchlist']
            self.predictions = self.db['predictions']
            self.news_cache = self.db['news_cache']
            self.settings = self.db['settings']
            
            # Ensure unique constraints on username and email
            self.users.create_index("email", unique=True)
            self.users.create_index("username", unique=True)
            
            print(f"Successfully connected to MongoDB database: {db_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            print("\n" + "="*80)
            print("DATABASE CONNECTION ERROR:")
            print(f"Could not connect to MongoDB at {Config.MONGO_URI}")
            print("Please ensure MongoDB is installed and running locally, or check your MONGO_URI in .env.")
            print("Continuing in mock-fallback/offline mode (database modifications will fail, but API will load).")
            print("="*80 + "\n")
            
            # We don't crash, but set collections to None or create a mock interface
            # so the application can start up.
            self.db = None
            return False

# Export singleton database instance
db = Database()
