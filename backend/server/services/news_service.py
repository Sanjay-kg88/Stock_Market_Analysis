import requests
import yfinance as yf
import random
from datetime import datetime, timedelta
from backend.server.utils.config import Config
from backend.server.services.sentiment_service import SentimentService
from backend.server.database.mongodb import db
from backend.server.utils.circuit_breaker import CircuitBreaker

class NewsService:
    # High-quality mock headlines for when network queries are throttled
    FALLBACK_MARKET_NEWS = [
        {
            "title": "RBI Monetary Policy Committee keeps repo rate steady at 6.5%; focus remains on curbing CPI inflation.",
            "summary": "The Reserve Bank of India decided to hold rates unchanged for the seventh consecutive policy review cycle.",
            "source": "Economic Times",
            "url": "https://economictimes.indiatimes.com"
        },
        {
            "title": "Indian stock benchmarks Nifty 50 and Sensex touch record closing highs led by banks and automotive gainers.",
            "summary": "Renewed foreign portfolio investment inflows and stable earnings profiles push blue-chips to new territory.",
            "source": "MoneyControl",
            "url": "https://www.moneycontrol.com"
        },
        {
            "title": "Global equities slide as US Fed hints at keeping lending benchmarks elevated for longer duration.",
            "summary": "Treasury yields spike after macroeconomic prints indicate sticky manufacturing and employment statistics.",
            "source": "Bloomberg Finance",
            "url": "https://www.bloomberg.com"
        },
        {
            "title": "India VIX slips 8% back to 13.4, signaling return of stability and bullish accumulation.",
            "summary": "Volatility contracts as traders unwind short options contracts ahead of regional settlements.",
            "source": "Financial Express",
            "url": "https://www.financialexpress.com"
        },
        {
            "title": "Tech stocks rally: Infosys and TCS lead gains as software services export volumes show recovery signs.",
            "summary": "Enterprise cloud migrations and dynamic AI-integration pipelines support deal wins in North American sectors.",
            "source": "LiveMint",
            "url": "https://www.livemint.com"
        }
    ]

    @staticmethod
    def get_market_news(query="stock market"):
        # 1. Try NewsAPI if configured
        if Config.NEWS_API_KEY:
            try:
                url = f"https://newsapi.org/v2/everything?q={query}&language=en&sortBy=publishedAt&pageSize=12&apiKey={Config.NEWS_API_KEY}"
                res = requests.get(url, timeout=5)
                if res.status_code == 200:
                    articles = res.json().get("articles", [])
                    news_list = []
                    for art in articles:
                        headline = art.get("title", "")
                        sentiment = SentimentService.analyze_text(headline)
                        news_list.append({
                            "title": headline,
                            "summary": art.get("description", ""),
                            "url": art.get("url", ""),
                            "source": art.get("source", {}).get("name", "News"),
                            "time": art.get("publishedAt", ""),
                            "image": art.get("urlToImage", ""),
                            "sentiment": sentiment
                        })
                    return news_list
            except Exception as e:
                print(f"NewsAPI query failed: {str(e)}")

        # 2. Check Circuit Breaker
        if CircuitBreaker.is_tripped():
            news_list = []
            for idx, item in enumerate(NewsService.FALLBACK_MARKET_NEWS):
                title = item["title"]
                sentiment = SentimentService.analyze_text(title)
                news_list.append({
                    "title": title,
                    "summary": item["summary"],
                    "url": item["url"],
                    "source": item["source"],
                    "time": (datetime.now() - timedelta(hours=idx*2)).isoformat(),
                    "image": "",
                    "sentiment": sentiment
                })
            return news_list

        # 3. Try Yahoo Finance news
        try:
            session = CircuitBreaker.get_session()
            ticker = yf.Ticker("^NSEI", session=session)
            raw_news = ticker.news or []
            
            if not raw_news:
                ticker = yf.Ticker("SPY", session=session)
                raw_news = ticker.news or []
                
            if not raw_news:
                raise ValueError("Yahoo news is empty")

            news_list = []
            for item in raw_news[:12]:
                title = item.get("title", "")
                sentiment = SentimentService.analyze_text(title)
                
                pub_time = item.get("providerPublishTime", "")
                if isinstance(pub_time, int):
                    pub_time = datetime.fromtimestamp(pub_time).isoformat()
                    
                news_list.append({
                    "title": title,
                    "summary": item.get("publisher", "Financial News Feed"),
                    "url": item.get("link", ""),
                    "source": item.get("publisher", "Yahoo Finance"),
                    "time": pub_time,
                    "image": item.get("thumbnail", {}).get("resolutions", [{}])[0].get("url", ""),
                    "sentiment": sentiment
                })
            return news_list
        except Exception as e:
            print(f"Yahoo News fetch throttled ({str(e)}). Pulling pre-compiled news.")
            CircuitBreaker.record_failure()
            
            # Map mock list
            news_list = []
            for idx, item in enumerate(NewsService.FALLBACK_MARKET_NEWS):
                title = item["title"]
                sentiment = SentimentService.analyze_text(title)
                news_list.append({
                    "title": title,
                    "summary": item["summary"],
                    "url": item["url"],
                    "source": item["source"],
                    "time": (datetime.now() - timedelta(hours=idx*2)).isoformat(),
                    "image": "",
                    "sentiment": sentiment
                })
            return news_list

    @staticmethod
    def get_company_news(symbol):
        symbol = symbol.upper().strip()
        # Check database cache first
        if db.news_cache:
            try:
                cached = db.news_cache.find_one({"symbol": symbol})
                if cached:
                    time_diff = datetime.utcnow() - cached.get("updated_at", datetime.min)
                    if time_diff.total_seconds() < 3600:
                        return cached.get("news", [])
            except Exception:
                pass
                    
        # Check Circuit Breaker
        if CircuitBreaker.is_tripped():
            return NewsService._get_mock_company_news(symbol)

        # Fetch fresh news from Yahoo Finance
        try:
            session = CircuitBreaker.get_session()
            ticker = yf.Ticker(symbol, session=session)
            raw_news = ticker.news or []
            
            if not raw_news:
                raise ValueError("Company news is empty")
            
            news_list = []
            headlines = []
            for item in raw_news[:10]:
                title = item.get("title", "")
                sentiment = SentimentService.analyze_text(title)
                headlines.append(title)
                
                pub_time = item.get("providerPublishTime", "")
                if isinstance(pub_time, int):
                    pub_time = datetime.fromtimestamp(pub_time).isoformat()
                    
                news_list.append({
                    "title": title,
                    "summary": item.get("publisher", "Corporate Action Update"),
                    "url": item.get("link", ""),
                    "source": item.get("publisher", "Yahoo Finance"),
                    "time": pub_time,
                    "image": item.get("thumbnail", {}).get("resolutions", [{}])[0].get("url", ""),
                    "sentiment": sentiment
                })
                
            sentiment_summary = SentimentService.aggregate_sentiments(headlines)
            
            # Cache results in MongoDB
            if db.news_cache and news_list:
                try:
                    db.news_cache.update_one(
                        {"symbol": symbol},
                        {
                            "$set": {
                                "symbol": symbol,
                                "news": news_list,
                                "sentiment_summary": sentiment_summary,
                                "updated_at": datetime.utcnow()
                            }
                        },
                        upsert=True
                    )
                except Exception:
                    pass
                
            return {
                "news": news_list,
                "sentiment_summary": sentiment_summary
            }
        except Exception as e:
            print(f"Company news throttled for {symbol} ({str(e)}). Serving simulated updates.")
            CircuitBreaker.record_failure()
            return NewsService._get_mock_company_news(symbol)

    @staticmethod
    def _get_mock_company_news(symbol):
        # Generate simulated company-specific news
        sim_titles = [
            f"{symbol} announces strategic collaboration with global cloud operators to deploy AI clusters.",
            f"Market regulators inspect trading volume spikes in {symbol} call options; stability expected.",
            f"Board of directors at {symbol} schedules dividend payouts following positive fiscal performance indicators."
        ]
        
        news_list = []
        for idx, title in enumerate(sim_titles):
            sentiment = SentimentService.analyze_text(title)
            news_list.append({
                "title": title,
                "summary": "The corporate steering committee released disclosures detailing fiscal outlooks and product integrations.",
                "url": "https://finance.yahoo.com",
                "source": "Yahoo Finance (Simulated)",
                "time": (datetime.now() - timedelta(hours=idx*4)).isoformat(),
                "image": "",
                "sentiment": sentiment
            })
            
        sentiment_summary = SentimentService.aggregate_sentiments(sim_titles)
        return {
            "news": news_list,
            "sentiment_summary": sentiment_summary
        }
