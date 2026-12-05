"""
One-time migration script to fix invalid portfolio symbols in MongoDB.
Run from the project root: python backend/migrate_portfolio.py
"""
from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/stock_market_platform"

c = MongoClient(MONGO_URI)
db = c["stock_market_platform"]

print("=== Portfolio Migration ===")
print(f"Total records before: {db.portfolio.count_documents({})}")

# 1. Fix INFOSIS -> INFY.NS
result = db.portfolio.update_many(
    {"symbol": "INFOSIS"},
    {"$set": {"symbol": "INFY.NS", "sector": "Information Technology"}}
)
print(f"Fixed INFOSIS -> INFY.NS: {result.modified_count} records updated")

# 2. Fix bare RELIANCE -> RELIANCE.NS
result = db.portfolio.update_many(
    {"symbol": "RELIANCE"},
    {"$set": {"symbol": "RELIANCE.NS", "sector": "Energy"}}
)
print(f"Fixed RELIANCE -> RELIANCE.NS: {result.modified_count} records updated")

# 3. Show all current portfolio records
print("\nCurrent portfolio records:")
docs = list(db.portfolio.find({}, {"symbol": 1, "shares": 1, "buy_price": 1, "sector": 1, "_id": 0}))
for d in docs:
    print(f"  {d}")

print(f"\nTotal records after: {db.portfolio.count_documents({})}")
print("Migration complete.")
