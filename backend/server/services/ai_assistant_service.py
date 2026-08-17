import re
from backend.server.services.stock_service import StockService
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.prediction_service import PredictionService
from backend.server.services.dashboard_service import DashboardService
from backend.server.services.news_service import NewsService

class AIAssistantService:
    @staticmethod
    def get_response(message):
        """
        Parses user message and routes to domain-specific handlers (Stock analysis,
        Indicators explanation, Market summary, comparison) returning markdown.
        """
        message = message.lower().strip()
        
        # 1. Match comparison patterns, e.g., "compare TCS and Infosys"
        if "compare" in message:
            return AIAssistantService._handle_comparison(message)
            
        # 2. Match educational indicator explanations
        if "rsi" in message:
            return AIAssistantService._explain_rsi()
        if "macd" in message:
            return AIAssistantService._explain_macd()
        if "vix" in message or "volatility" in message or "hedge" in message or "options" in message:
            return AIAssistantService._explain_vix()
        if "fibonacci" in message:
            return AIAssistantService._explain_fibonacci()
        if "bollinger" in message or "bb" in message:
            return AIAssistantService._explain_bb()

        # 3. Match stock specific queries (e.g., "Reliance", "INFY", "TCS", "should I buy...")
        stock_match = AIAssistantService._detect_stock(message)
        if stock_match:
            return AIAssistantService._handle_stock_analysis(stock_match, message)
            
        # 4. Match market overview queries (e.g. "summarize today's market", "market summary")
        if "market" in message or "summary" in message or "today" in message:
            return AIAssistantService._handle_market_summary()
            
        # 5. Default Fallback response
        return AIAssistantService._get_help_response()

    @staticmethod
    def _detect_stock(message):
        # Dictionary mapping keywords to Yahoo Finance tickers
        symbol_map = {
            "reliance": "RELIANCE.NS",
            "tcs": "TCS.NS",
            "tata consultancy": "TCS.NS",
            "infosys": "INFY.NS",
            "infy": "INFY.NS",
            "hdfc": "HDFCBANK.NS",
            "icici": "ICICIBANK.NS",
            "sbi": "SBIN.NS",
            "state bank": "SBIN.NS",
            "airtel": "BHARTIARTL.NS",
            "bharti": "BHARTIARTL.NS",
            "itc": "ITC.NS",
            "tata motors": "TATAMOTORS.NS",
            "apple": "AAPL",
            "microsoft": "MSFT",
            "google": "GOOGL",
            "alphabet": "GOOGL",
            "amazon": "AMZN",
            "tesla": "TSLA",
            "nvidia": "NVDA"
        }
        
        # Check explicit ticker pattern (capital letters, potentially ending in .NS)
        ticker_match = re.search(r'\b([a-zA-Z]{3,10}(?:\.ns|\.bo)?)\b', message)
        if ticker_match:
            ticker = ticker_match.group(1).upper()
            if ticker in ["AND", "BUY", "THE", "FOR", "GET", "RSI", "VIX", "HOW"]:
                pass # skip common words
            else:
                return ticker

        for keyword, symbol in symbol_map.items():
            if keyword in message:
                return symbol
                
        return None

    @staticmethod
    def _handle_stock_analysis(symbol, message):
        """
        Gathers profile, indicators, predictions, and news for a specific stock
        and compiles a cohesive report.
        """
        # Fetch data
        profile = StockService.get_stock_profile(symbol)
        if "error" in profile:
            return f"### Analysis Error\nI tried to look up the symbol **{symbol}** but could not find it. Please specify a valid ticker (e.g. `RELIANCE.NS`, `INFY.NS`, `AAPL`)."

        indicators = IndicatorService.calculate_indicators(symbol)
        prediction = PredictionService.get_prediction(symbol)
        news_data = NewsService.get_company_news(symbol)

        name = profile.get("name", symbol)
        price = profile.get("live_price", 0.0)
        currency = profile.get("currency", "INR")
        chg = profile.get("price_change", 0.0)
        chg_pct = profile.get("price_change_percent", 0.0)
        
        # Format change
        sign = "+" if chg >= 0 else ""
        color = "emerald" if chg >= 0 else "rose"
        
        # Technical analysis results
        tech_rec = "HOLD"
        tech_conf = 50.0
        tech_reasons = []
        if not isinstance(indicators, dict) or "error" not in indicators:
            tech_rec = indicators["signal"]["recommendation"]
            tech_conf = indicators["signal"]["confidence"]
            tech_reasons = indicators["signal"]["reasons"]

        # ML prediction results
        ml_pred_price = price
        ml_trend = "HOLD"
        ml_conf = 50.0
        ml_reasons = []
        if not isinstance(prediction, dict) or "error" not in prediction:
            ml_pred_price = prediction["predicted_price_tomorrow"]
            ml_trend = prediction["trend"]
            ml_conf = prediction["confidence_score"]
            ml_reasons = prediction["reasons"]

        # Sentiment summary
        news_sentiment = "NEUTRAL"
        pos_pct, neg_pct = 0.0, 0.0
        if isinstance(news_data, dict) and "sentiment_summary" in news_data:
            sentiment_summary = news_data["sentiment_summary"]
            news_sentiment = sentiment_summary.get("overall_sentiment", "NEUTRAL")
            pos_pct = sentiment_summary.get("positive_percent", 0.0)
            neg_pct = sentiment_summary.get("negative_percent", 0.0)

        # Consensus score calculation
        scores = {"BUY": 1, "HOLD": 0, "SELL": -1}
        consensus_val = scores.get(tech_rec, 0) + scores.get(ml_trend, 0)
        if news_sentiment == "POSITIVE":
            consensus_val += 0.5
        elif news_sentiment == "NEGATIVE":
            consensus_val -= 0.5

        if consensus_val >= 1.0:
            consensus_action = "BULLISH (BUY)"
        elif consensus_val <= -1.0:
            consensus_action = "BEARISH (SELL)"
        else:
            consensus_action = "NEUTRAL (HOLD)"

        # Compile response
        response = f"""### AI Analytical Report: **{name} ({symbol})**

#### **Market Position**
- **Live Price:** {currency} {price:,.2f} ({sign}{chg_pct:.2f}%)
- **Sector:** {profile.get("sector", "N/A")} | **Industry:** {profile.get("industry", "N/A")}
- **52 Week Range:** {currency} {profile.get("fifty_two_week_low", 0.0):,.2f} - {currency} {profile.get("fifty_two_week_high", 0.0):,.2f}

---

#### **1. Technical Indicator Summary**
- **Consensus Signal:** **{tech_rec}** (Confidence: {tech_conf}%)
- **Key Levels:** Support: {indicators.get('levels', {}).get('support_30d', 0.0):,.2f} | Resistance: {indicators.get('levels', {}).get('resistance_30d', 0.0):,.2f}
- **RSI:** {indicators.get('indicators', {}).get('RSI', 'N/A')}
- **Bollinger Bands:** Price is currently trading relative to bands.
- **Observations:**
"""
        for r in tech_reasons[:2]:
            response += f"  - {r}\n"
            
        response += f"""
#### **2. AI Price Prediction (Random Forest Model)**
- **Tomorrow's Forecast:** **{currency} {ml_pred_price:,.2f}** ({ml_trend})
- **Projected Change:** {((ml_pred_price - price)/price)*100:+.2f}% (Model Confidence: {ml_conf}%)
- **ML Insights:**
"""
        for r in ml_reasons[:2]:
            response += f"  - {r}\n"
            
        response += f"""
#### **3. News & Sentiment Analysis**
- **Overall Sentiment:** **{news_sentiment}** (Positive: {pos_pct}% | Negative: {neg_pct}%)
- News headlines reflect stable operating conditions and trading sentiment.
"""
        
        response += f"""
---

### **Consensus Recommendation: {consensus_action}**
*Disclaimer: AI generated advice. Please perform your own diligence before taking financial positions.*
"""
        return response

    @staticmethod
    def _handle_comparison(message):
        """
        Compares two stock symbols side by side.
        """
        # Search for tickers in the query
        symbols = []
        words = re.findall(r'\b[a-zA-Z\.\-]{3,12}\b', message)
        
        # Simple extraction
        mapping = {"reliance": "RELIANCE.NS", "tcs": "TCS.NS", "infosys": "INFY.NS", "infy": "INFY.NS", "hdfc": "HDFCBANK.NS", "apple": "AAPL", "microsoft": "MSFT"}
        
        for w in words:
            w_lower = w.lower()
            if w_lower in mapping:
                symbols.append(mapping[w_lower])
            elif len(w) >= 3 and w.upper() not in ["AND", "BUY", "THE", "FOR", "GET", "RSI", "VIX", "HOW", "COMPARE"]:
                # Check if it could be a ticker
                try:
                    symbols.append(w.upper())
                except Exception:
                    pass
                    
        # Remove duplicates
        symbols = list(dict.fromkeys(symbols))[:2]
        
        if len(symbols) < 2:
            # Add default comparison
            symbols = ["TCS.NS", "INFY.NS"]
            
        s1, s2 = symbols[0], symbols[1]
        
        p1 = StockService.get_stock_profile(s1)
        p2 = StockService.get_stock_profile(s2)
        
        if "error" in p1 or "error" in p2:
            return f"### Comparison Error\nI wanted to compare **{s1}** and **{s2}** but one of them was not found. Try comparing `TCS.NS` and `INFY.NS`."
            
        ind1 = IndicatorService.calculate_indicators(s1)
        ind2 = IndicatorService.calculate_indicators(s2)
        
        pred1 = PredictionService.get_prediction(s1)
        pred2 = PredictionService.get_prediction(s2)

        return f"""### Stock Comparison: **{p1['name']}** vs **{p2['name']}**

| Metric | {s1} | {s2} |
| :--- | :--- | :--- |
| **Price** | {p1.get('currency')} {p1.get('live_price'):,.2f} | {p2.get('currency')} {p2.get('live_price'):,.2f} |
| **Price Change %** | {p1.get('price_change_percent'):+}% | {p2.get('price_change_percent'):+}% |
| **Market Cap** | {p1.get('market_cap'):,} | {p2.get('market_cap'):,} |
| **Technical Indicator Signal** | {ind1.get('signal', {}).get('recommendation', 'N/A')} | {ind2.get('signal', {}).get('recommendation', 'N/A')} |
| **RSI (14)** | {ind1.get('indicators', {}).get('RSI', 'N/A')} | {ind2.get('indicators', {}).get('RSI', 'N/A')} |
| **AI Pred Tomorrow Change %** | {pred1.get('predicted_change_percent', 0.0):+}% | {pred2.get('predicted_change_percent', 0.0):+}% |
| **ML Forecast Trend** | {pred1.get('trend', 'N/A')} | {pred2.get('trend', 'N/A')} |
| **ML Model Confidence** | {pred1.get('confidence_score', 0.0)}% | {pred2.get('confidence_score', 0.0)}% |

#### **Summary Analysis**
- **Technical Strength:** {s1} shows a `{ind1.get('signal', {}).get('recommendation')}` consensus, while {s2} displays a `{ind2.get('signal', {}).get('recommendation')}`.
- **Short-Term AI Trend:** According to our Random Forest models, `{s1}` is predicted to move `{pred1.get('trend')}` tomorrow ({pred1.get('predicted_change_percent', 0.0):+}%), while `{s2}` is predicted to move `{pred2.get('trend')}` ({pred2.get('predicted_change_percent', 0.0):+}%).
"""

    @staticmethod
    def _handle_market_summary():
        data = DashboardService.get_market_overview()
        indices = data.get("indices", {})
        vix = indices.get("INDIA_VIX", {})
        sentiment = data.get("market_sentiment", {})
        
        return f"""### **Stock Market Summary**

#### **Major Indian Indices**
- **NIFTY 50:** {indices.get('NIFTY_50', {}).get('value')} ({indices.get('NIFTY_50', {}).get('change_percent'):+i}%)
- **BANK NIFTY:** {indices.get('BANK_NIFTY', {}).get('value')} ({indices.get('BANK_NIFTY', {}).get('change_percent'):+i}%)
- **SENSEX:** {indices.get('SENSEX', {}).get('value')} ({indices.get('SENSEX', {}).get('change_percent'):+i}%)

#### **Market Volatility Index (INDIA VIX)**
- **India VIX Level:** **{vix.get('vix_value', 'N/A')}** ({vix.get('change_percent'):+i}%)
- **Status:** **{vix.get('status', 'N/A')}**
- **Analysis:** {vix.get('description', '')}

#### **Overall Market Sentiment**
- **Consensus Sentiment:** **{sentiment.get('overall_sentiment', 'NEUTRAL')}**
- **Positive Articles:** {sentiment.get('positive_percent', 0.0)}%
- **Negative Articles:** {sentiment.get('negative_percent', 0.0)}%
- **Neutral Articles:** {sentiment.get('neutral_percent', 0.0)}%
- **AI Recommendation:** Volatility indices correlate closely with Nifty returns. {vix.get('description', '')} Use caution when building new positions.
"""

    @staticmethod
    def _explain_rsi():
        return """### **Relative Strength Index (RSI) Explained**

The **Relative Strength Index (RSI)** is a momentum oscillator that measures the speed and change of price movements. It ranges from **0 to 100**.

#### **How to read RSI:**
1. **Oversold (< 30):** Indicates that the asset has experienced severe selling pressure and is trading at an discount. This is a potential **buy/reversal signal**.
2. **Overbought (> 70):** Indicates that the price has run up too quickly and is overvalued. This is a potential **pullback/sell signal**.
3. **Neutral (30 to 70):** Indicates that momentum is consolidated and steady.

*RSI is best used in ranging/oscillating markets. In strong trends, RSI can stay overbought/oversold for a long period.*
"""

    @staticmethod
    def _explain_macd():
        return """### **MACD (Moving Average Convergence Divergence) Explained**

**MACD** is a trend-following momentum indicator that shows the relationship between two moving averages of an asset's price.

#### **Key Components:**
1. **MACD Line:** (12-day EMA - 26-day EMA). Measures immediate momentum.
2. **Signal Line:** 9-day EMA of the MACD Line. Acts as the triggers line.
3. **Histogram:** (MACD Line - Signal Line). Shows the convergence/divergence.

#### **Trading Rules:**
- **Bullish Crossover:** MACD crosses **above** the Signal Line (Momentum is turning upward - **BUY**).
- **Bearish Crossover:** MACD crosses **below** the Signal Line (Momentum is turning downward - **SELL**).
- **Zero Line Crossover:** MACD crossing above 0 is bullish, crossing below 0 is bearish.
"""

    @staticmethod
    def _explain_vix():
        from backend.server.services.india_vix_service import IndiaVixService
        vix_data = IndiaVixService.get_vix_data()
        vix_val = vix_data.get("vix_value", 14.25)
        status = vix_data.get("status", "NORMAL")
        desc = vix_data.get("description", "")
        
        # Dynamically formulate VIX-Aware assistant options/hedging recommendations
        if vix_val <= 13.0:
            advice = "Current VIX is low, reflecting high complacency. Hedging is cheap—consider buying protective indices puts at low cost. You can write far out-of-the-money puts to capture steady option premium."
        elif vix_val <= 18.0:
            advice = "VIX is within normal ranges. Standard swing trading parameters apply. Maintain balanced sector-allocations and moderate option writing."
        else:
            advice = "WARNING: India VIX has spiked! Avoid high-beta leverage. Increase cash allocation, write covered calls to capture high premiums, and buy defensive put options on Nifty or Bank Nifty."

        return f"""### **India VIX (Volatility Index) Live Insights**

**India VIX** is India's premier volatility index, representing investor expectations of market volatility over the next 30 calendar days. It is calculated by the NSE using Nifty option bid-ask quotes.

#### **Live Volatility Stats:**
- **Current VIX Value:** **{vix_val:.2f}**
- **System Status:** **{status}**
- **Assessment:** {desc}

#### **VIX-Aware Portfolio & Options Strategy:**
- **Advice Action:** {advice}

#### **Interpretation guidelines:**
- **VIX <= 13 (Complacent):** Low hedging costs, standard bullish accumulation.
- **13 < VIX <= 18 (Normal):** Normal trading swings. Sector rotation focus.
- **VIX > 18 (Elevated/High):** Panic and heavy fluctuations. Reduce high-beta stock allocations.
"""

    @staticmethod
    def _explain_fibonacci():
        return """### **Fibonacci Retracement Explained**

**Fibonacci Retracement** levels are horizontal lines indicating where support and resistance are likely to occur. They are based on Fibonacci numbers.

#### **Key Retracement Levels:**
- **23.6%, 38.2%, 50.0%, 61.8%, 78.6%**

#### **Usage:**
After a significant price run-up or run-down, the price often retraces to one of these levels before resuming its main trend. 
- **61.8% ("Golden Pocket"):** Highly watched support level in a correction.
- **38.2%:** Strong support in an active, aggressive trend.
"""

    @staticmethod
    def _explain_bb():
        return """### **Bollinger Bands Explained**

**Bollinger Bands** are volatility bands placed above and below a moving average. Volatility is based on the standard deviation, which changes as volatility increases or decreases.

#### **Structure:**
- **Middle Band:** 20-day Simple Moving Average (SMA).
- **Upper Band:** Middle Band + 2 Standard Deviations.
- **Lower Band:** Middle Band - 2 Standard Deviations.

#### **How to use:**
- **The Squeeze:** When the bands narrow, it indicates low volatility. This is often followed by a sharp breakout.
- **Overbought/Oversold:** Price touching the upper band indicates overbought conditions; price touching the lower band indicates oversold conditions.
"""

    @staticmethod
    def _get_help_response():
        return """### **AI Chat Analyst Assistant**

I am your intelligent stock robo-advisor. I can query real-time stock details, analyze technical indicators, run machine learning predictions, check news sentiment, and check India VIX volatility correlations.

#### **Here are some commands you can try:**
- **Analyze a Stock:** `"Should I buy Reliance?"` or `"Analyze INFY"` or `"How is TCS looking?"`
- **Compare Stocks:** `"Compare TCS and Infosys"` or `"Compare Reliance and HDFC"`
- **Market Summary:** `"Summarize today's market"` or `"Market status"`
- **Technical Explanations:** `"Explain RSI"`, `"Explain MACD"`, `"What is India VIX?"`
"""
