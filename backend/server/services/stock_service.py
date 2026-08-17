import yfinance as yf
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from backend.server.utils.circuit_breaker import CircuitBreaker

class StockService:
    SYMBOL_MAPPINGS = {
        "RELIANCE": "RELIANCE.NS",
        "RELIANCE INDUSTRIES": "RELIANCE.NS",
        "RELIANCE.NS": "RELIANCE.NS",
        "TCS": "TCS.NS",
        "INFOSYS": "INFY.NS",
        "INFY": "INFY.NS",
        "INFY.NS": "INFY.NS",
        "HDFC": "HDFCBANK.NS",
        "HDFCBANK": "HDFCBANK.NS",
        "HDFCBANK.NS": "HDFCBANK.NS",
        "SBIN": "SBIN.NS",
        "SBI": "SBIN.NS",
        "SBIN.NS": "SBIN.NS",
        "NIFTY": "^NSEI",
        "NIFTY50": "^NSEI",
        "NIFTY 50": "^NSEI",
        "BANKNIFTY": "^NSEBANK",
        "BANK NIFTY": "^NSEBANK",
        "FINNIFTY": "^CNXFIN",
        "FIN NIFTY": "^CNXFIN",
        "MIDCAP": "NIFTY_MIDCAP_50.NS",
        "SMALLCAP": "^CNXSC",
        "SENSEX": "^BSESN",
        "BSE": "^BSESN",
        "BTC": "BTC-USD",
        "GOLD": "GC=F",
        "SILVER": "SI=F",
        "CRUDE": "CL=F"
    }

    # Curated bases for standard stocks to keep fallbacks realistic
    STOCK_BASES = {
        "RELIANCE.NS": {"name": "Reliance Industries Limited", "price": 2450.0, "sector": "Energy", "industry": "Oil & Gas"},
        "TCS.NS": {"name": "Tata Consultancy Services Limited", "price": 3850.0, "sector": "Technology", "industry": "Software Services"},
        "INFY.NS": {"name": "Infosys Limited", "price": 1540.0, "sector": "Technology", "industry": "Software Services"},
        "HDFCBANK.NS": {"name": "HDFC Bank Limited", "price": 1620.0, "sector": "Financial Services", "industry": "Private Banks"},
        "ICICIBANK.NS": {"name": "ICICI Bank Limited", "price": 1120.0, "sector": "Financial Services", "industry": "Private Banks"},
        "SBIN.NS": {"name": "State Bank of India", "price": 830.0, "sector": "Financial Services", "industry": "Public Banks"},
        "BHARTIARTL.NS": {"name": "Bharti Airtel Limited", "price": 1420.0, "sector": "Communication Services", "industry": "Telecom Services"},
        "ITC.NS": {"name": "ITC Limited", "price": 430.0, "sector": "Consumer Defensive", "industry": "Tobacco & FMCG"},
        "TATAMOTORS.NS": {"name": "Tata Motors Limited", "price": 980.0, "sector": "Consumer Cyclical", "industry": "Auto Manufacturers"},
        "^NSEI": {"name": "NIFTY 50 Index", "price": 22300.0, "sector": "Indices", "industry": "Benchmark"},
        "^NSEBANK": {"name": "NIFTY Bank Index", "price": 47800.0, "sector": "Indices", "industry": "Benchmark"},
        "^CNXFIN": {"name": "NIFTY Financial Services Index", "price": 21300.0, "sector": "Indices", "industry": "Benchmark"},
        "NIFTY_MIDCAP_50.NS": {"name": "NIFTY Midcap 50 Index", "price": 8700.0, "sector": "Indices", "industry": "Benchmark"},
        "^CNXSC": {"name": "NIFTY Smallcap 100 Index", "price": 15400.0, "sector": "Indices", "industry": "Benchmark"},
        "^BSESN": {"name": "BSE SENSEX Index", "price": 73500.0, "sector": "Indices", "industry": "Benchmark"},
        "BTC-USD": {"name": "Bitcoin USD", "price": 63000.0, "sector": "Cryptocurrency", "industry": "Digital Assets"},
        "GC=F": {"name": "Gold Futures", "price": 2350.0, "sector": "Commodities", "industry": "Precious Metals"},
        "SI=F": {"name": "Silver Futures", "price": 28.5, "sector": "Commodities", "industry": "Precious Metals"},
        "CL=F": {"name": "Crude Oil Futures", "price": 82.5, "sector": "Commodities", "industry": "Energy Futures"},
        "AAPL": {"name": "Apple Inc.", "price": 182.5, "sector": "Technology", "industry": "Consumer Electronics"},
        "MSFT": {"name": "Microsoft Corporation", "price": 415.0, "sector": "Technology", "industry": "Software Infrastructure"},
        "GOOGL": {"name": "Alphabet Inc.", "price": 165.0, "sector": "Technology", "industry": "Internet Content"},
        "TSLA": {"name": "Tesla, Inc.", "price": 180.0, "sector": "Consumer Cyclical", "industry": "Auto Manufacturers"},
        "NVDA": {"name": "NVIDIA Corporation", "price": 125.0, "sector": "Technology", "industry": "Semiconductors"}
    }

    @staticmethod
    def resolve_symbol(symbol):
        if not symbol:
            return "RELIANCE.NS"
        sym_upper = symbol.upper().strip()
        # Look up directly
        if sym_upper in StockService.SYMBOL_MAPPINGS:
            return StockService.SYMBOL_MAPPINGS[sym_upper]
        return sym_upper

    @staticmethod
    def get_stock_profile(symbol):
        symbol = StockService.resolve_symbol(symbol)
        if CircuitBreaker.is_tripped():
            return StockService._get_mock_profile(symbol)
            
        try:
            session = CircuitBreaker.get_session()
            ticker = yf.Ticker(symbol, session=session)
            info = ticker.info
            
            # If rate-limited, yf.info will return empty or throw
            if not info or len(info) <= 5:
                raise ValueError("Throttled or empty info returned from API")
                
            profile = {
                "symbol": symbol,
                "name": info.get("longName", info.get("shortName", symbol)),
                "sector": info.get("sector", "N/A"),
                "industry": info.get("industry", "N/A"),
                "summary": info.get("longBusinessSummary", "No company summary available."),
                "website": info.get("website", ""),
                "live_price": info.get("currentPrice", info.get("regularMarketPrice", 0.0)),
                "previous_close": info.get("regularMarketPreviousClose", 0.0),
                "open": info.get("regularMarketOpen", 0.0),
                "day_high": info.get("regularMarketDayHigh", 0.0),
                "day_low": info.get("regularMarketDayLow", 0.0),
                "volume": info.get("regularMarketVolume", 0),
                "market_cap": info.get("marketCap", 0),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh", 0.0),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow", 0.0),
                "currency": info.get("currency", "INR" if symbol.endswith(".NS") else "USD"),
                # Extended Fields
                "pe_ratio": info.get("trailingPE", info.get("forwardPE", 0.0)) or 0.0,
                "eps": info.get("trailingEps", 0.0) or 0.0,
                "book_value": info.get("bookValue", 0.0) or 0.0,
                "beta": info.get("beta", 1.0) or 1.0,
                "dividend_yield": info.get("dividendYield", 0.0) or 0.0,
                "exchange": info.get("exchange", "NSE" if symbol.endswith(".NS") else "NASDAQ"),
                "ceo": info.get("companyOfficers", [{}])[0].get("name", "N/A") if info.get("companyOfficers") else "N/A",
                "headquarters": f"{info.get('city', 'N/A')}, {info.get('country', 'N/A')}",
                "face_value": info.get("faceValue", 10.0) or 10.0
            }
            
            # Calculate daily price fluctuations
            if profile["live_price"] > 0 and profile["previous_close"] > 0:
                change = profile["live_price"] - profile["previous_close"]
                pct_change = (change / profile["previous_close"]) * 100
                profile["price_change"] = round(change, 2)
                profile["price_change_percent"] = round(pct_change, 2)
            else:
                profile["price_change"] = 0.0
                profile["price_change_percent"] = 0.0
                
            return profile
            
        except Exception as e:
            print(f"yfinance profile rate-limited/failed for {symbol} ({str(e)}). Serving robust mock profile.")
            CircuitBreaker.record_failure()
            return StockService._get_mock_profile(symbol)

    @staticmethod
    def _get_mock_profile(symbol):
        symbol = symbol.upper().strip()
        meta = StockService.STOCK_BASES.get(symbol, {
            "name": f"{symbol} Corporation",
            "price": 500.0,
            "sector": "Industrials",
            "industry": "General Manufacturing"
        })
        
        # Calculate randomized daily fluctuations around base price
        base_price = meta["price"]
        pct_dev = random.uniform(-0.025, 0.025)
        live_price = base_price * (1 + pct_dev)
        prev_close = base_price
        change = live_price - prev_close
        pct_change = (change / prev_close) * 100
        
        return {
            "symbol": symbol,
            "name": meta["name"],
            "sector": meta["sector"],
            "industry": meta["industry"],
            "summary": f"This is a high-fidelity simulated corporate profile for {meta['name']} ({symbol}). Real-time data pipeline is operating in offline-fallback mode due to API rate-limits.",
            "website": f"https://www.simulated-{symbol.lower()}.com",
            "live_price": round(live_price, 2),
            "previous_close": round(prev_close, 2),
            "open": round(base_price * (1 + random.uniform(-0.005, 0.005)), 2),
            "day_high": round(max(live_price, prev_close) * (1 + random.uniform(0.002, 0.01)), 2),
            "day_low": round(min(live_price, prev_close) * (1 - random.uniform(0.002, 0.01)), 2),
            "volume": random.randint(500000, 10000000),
            "market_cap": random.randint(10000000000, 500000000000),
            "fifty_two_week_high": round(base_price * 1.3, 2),
            "fifty_two_week_low": round(base_price * 0.75, 2),
            "currency": "INR" if symbol.endswith(".NS") else "USD",
            "price_change": round(change, 2),
            "price_change_percent": round(pct_change, 2),
            # Mock extended fields
            "pe_ratio": round(random.uniform(15, 45), 2),
            "eps": round(random.uniform(10, 120), 2),
            "book_value": round(base_price * random.uniform(0.2, 0.5), 2),
            "beta": round(random.uniform(0.6, 1.5), 2),
            "dividend_yield": round(random.uniform(0.005, 0.03), 4),
            "exchange": "NSE" if symbol.endswith(".NS") else "NASDAQ",
            "ceo": "S. K. Gupta" if symbol.endswith(".NS") else "John Doe",
            "headquarters": "Mumbai, India" if symbol.endswith(".NS") else "New York, USA",
            "face_value": 10.0 if symbol.endswith(".NS") else 1.0
        }

    @staticmethod
    def get_stock_history(symbol, timeframe="1D"):
        symbol = StockService.resolve_symbol(symbol)
        timeframe_mapping = {
            "1D": {"period": "1d", "interval": "5m", "bars": 78}, # ~6.5 hours of 5m bars
            "1W": {"period": "5d", "interval": "15m", "bars": 130},
            "1M": {"period": "1mo", "interval": "1d", "bars": 22},
            "3M": {"period": "3mo", "interval": "1d", "bars": 64},
            "6M": {"period": "6mo", "interval": "1d", "bars": 128},
            "1Y": {"period": "1y", "interval": "1d", "bars": 252},
            "3Y": {"period": "3y", "interval": "1d", "bars": 756},
            "5Y": {"period": "5y", "interval": "1d", "bars": 1260},
            "MAX": {"period": "max", "interval": "1mo", "bars": 240}
        }
        
        tf_params = timeframe_mapping.get(timeframe.upper(), {"period": "1mo", "interval": "1d", "bars": 22})
        
        if CircuitBreaker.is_tripped():
            mock_data = StockService._generate_mock_history(symbol, tf_params["bars"], timeframe)
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "data": mock_data
            }
            
        try:
            session = CircuitBreaker.get_session()
            ticker = yf.Ticker(symbol, session=session)
            df = ticker.history(period=tf_params["period"], interval=tf_params["interval"])
            
            if df.empty:
                raise ValueError("No historical series returned from API")
                
            # Reset index to get dates
            df = df.reset_index()
            if 'Date' in df.columns:
                df['timestamp'] = df['Date'].dt.strftime('%Y-%m-%d')
            elif 'Datetime' in df.columns:
                df['timestamp'] = df['Datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                df['timestamp'] = df.iloc[:,0].dt.strftime('%Y-%m-%d')
                
            history_records = []
            for _, row in df.iterrows():
                history_records.append({
                    "time": row['timestamp'],
                    "open": float(row['Open']),
                    "high": float(row['High']),
                    "low": float(row['Low']),
                    "close": float(row['Close']),
                    "volume": int(row['Volume'])
                })
                
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "data": history_records
            }
        except Exception as e:
            print(f"yfinance history rate-limited/failed for {symbol} ({str(e)}). Generating mock candlestick series.")
            CircuitBreaker.record_failure()
            mock_data = StockService._generate_mock_history(symbol, tf_params["bars"], timeframe)
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "data": mock_data
            }

    @staticmethod
    def _generate_mock_history(symbol, bar_count, timeframe):
        meta = StockService.STOCK_BASES.get(symbol, {"price": 500.0})
        base = meta["price"]
        
        records = []
        current_date = datetime.now() - timedelta(days=bar_count)
        price = base * random.uniform(0.9, 1.1)
        
        # Build standard random walk with minor upward drift
        for i in range(bar_count):
            # Skip weekends if timeframe isn't intraday 1D
            if timeframe != "1D" and current_date.weekday() >= 5:
                current_date += timedelta(days=1)
                continue
                
            drift = 0.0002 # minor upward bias
            shock = random.uniform(-0.018, 0.018)
            pct_change = drift + shock
            
            open_p = price
            close_p = price * (1 + pct_change)
            high_p = max(open_p, close_p) * (1 + random.uniform(0.001, 0.006))
            low_p = min(open_p, close_p) * (1 - random.uniform(0.001, 0.006))
            vol = random.randint(200000, 8000000)
            
            records.append({
                "time": current_date.strftime('%Y-%m-%d' if timeframe != "1D" else '%Y-%m-%d %H:%M:%S'),
                "open": round(open_p, 2),
                "high": round(high_p, 2),
                "low": round(low_p, 2),
                "close": round(close_p, 2),
                "volume": vol
            })
            
            price = close_p
            current_date += timedelta(days=1 if timeframe != "1D" else 0.01) # incremental days/hours
            
        return records

    @staticmethod
    def search_stocks(query):
        curated_stocks = [
            {"symbol": "RELIANCE.NS", "name": "Reliance Industries Limited", "sector": "Energy"},
            {"symbol": "TCS.NS", "name": "Tata Consultancy Services Limited", "sector": "Technology"},
            {"symbol": "INFY.NS", "name": "Infosys Limited", "sector": "Technology"},
            {"symbol": "HDFCBANK.NS", "name": "HDFC Bank Limited", "sector": "Financial Services"},
            {"symbol": "ICICIBANK.NS", "name": "ICICI Bank Limited", "sector": "Financial Services"},
            {"symbol": "SBIN.NS", "name": "State Bank of India", "sector": "Financial Services"},
            {"symbol": "BHARTIARTL.NS", "name": "Bharti Airtel Limited", "sector": "Communication Services"},
            {"symbol": "ITC.NS", "name": "ITC Limited", "sector": "Consumer Defensive"},
            {"symbol": "TATAMOTORS.NS", "name": "Tata Motors Limited", "sector": "Consumer Cyclical"},
            {"symbol": "^NSEI", "name": "NIFTY 50 Index", "sector": "Indices"},
            {"symbol": "^NSEBANK", "name": "NIFTY Bank Index", "sector": "Indices"},
            {"symbol": "^CNXFIN", "name": "NIFTY Financial Services Index", "sector": "Indices"},
            {"symbol": "NIFTY_MIDCAP_50.NS", "name": "NIFTY Midcap 50 Index", "sector": "Indices"},
            {"symbol": "^CNXSC", "name": "NIFTY Smallcap 100 Index", "sector": "Indices"},
            {"symbol": "^BSESN", "name": "BSE SENSEX Index", "sector": "Indices"},
            {"symbol": "BTC-USD", "name": "Bitcoin USD", "sector": "Cryptocurrency"},
            {"symbol": "GC=F", "name": "Gold Futures", "sector": "Commodities"},
            {"symbol": "SI=F", "name": "Silver Futures", "sector": "Commodities"},
            {"symbol": "CL=F", "name": "Crude Oil Futures", "sector": "Commodities"},
            {"symbol": "AAPL", "name": "Apple Inc.", "sector": "Technology"},
            {"symbol": "MSFT", "name": "Microsoft Corporation", "sector": "Technology"},
            {"symbol": "GOOGL", "name": "Alphabet Inc.", "sector": "Technology"},
            {"symbol": "TSLA", "name": "Tesla, Inc.", "sector": "Consumer Cyclical"},
            {"symbol": "NVDA", "name": "NVIDIA Corporation", "sector": "Technology"}
        ]
        
        query = query.upper().strip()
        if not query:
            return curated_stocks
            
        # Check direct mapping
        resolved = StockService.resolve_symbol(query)
        
        # Filter matching items
        results = []
        for s in curated_stocks:
            if (query in s["symbol"] or 
                query in s["name"].upper() or 
                s["symbol"] == resolved or 
                (query in StockService.SYMBOL_MAPPINGS and StockService.SYMBOL_MAPPINGS[query] == s["symbol"])):
                results.append(s)
                
        # If no results and it matches mapping, add resolved
        if not results:
            results.append({
                "symbol": resolved,
                "name": f"{query} Asset",
                "sector": "Mapped Assets"
            })
            
        return results
