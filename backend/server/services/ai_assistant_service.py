import re
from backend.server.services.stock_service import StockService
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.prediction_service import PredictionService
from backend.server.services.dashboard_service import DashboardService
from backend.server.services.news_service import NewsService

# ---------------------------------------------------------------------------
# Symbol / name resolver (alias → canonical Yahoo Finance ticker)
# ---------------------------------------------------------------------------
ALIAS_MAP = {
    # Indian stocks
    "reliance": "RELIANCE.NS",
    "reliance industries": "RELIANCE.NS",
    "ril": "RELIANCE.NS",
    "tcs": "TCS.NS",
    "tata consultancy": "TCS.NS",
    "tata consultancy services": "TCS.NS",
    "infosys": "INFY.NS",
    "infy": "INFY.NS",
    "hdfc": "HDFCBANK.NS",
    "hdfc bank": "HDFCBANK.NS",
    "hdfcbank": "HDFCBANK.NS",
    "icici": "ICICIBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "sbi": "SBIN.NS",
    "state bank": "SBIN.NS",
    "state bank of india": "SBIN.NS",
    "airtel": "BHARTIARTL.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "bharti": "BHARTIARTL.NS",
    "itc": "ITC.NS",
    "tata motors": "TATAMOTORS.NS",
    "wipro": "WIPRO.NS",
    "hcl": "HCLTECH.NS",
    "maruti": "MARUTI.NS",
    "kotak": "KOTAKBANK.NS",
    "bajaj finance": "BAJFINANCE.NS",
    "bajaj": "BAJFINANCE.NS",
    "axis bank": "AXISBANK.NS",
    "axis": "AXISBANK.NS",
    # Indices
    "nifty": "^NSEI",
    "nifty 50": "^NSEI",
    "nifty50": "^NSEI",
    "nse": "^NSEI",
    "sensex": "^BSESN",
    "bse": "^BSESN",
    "bse sensex": "^BSESN",
    "bank nifty": "^NSEBANK",
    "banknifty": "^NSEBANK",
    "india vix": "^INDIAVIX",
    "indiavix": "^INDIAVIX",
    "vix": "^INDIAVIX",
    # US stocks
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "meta": "META",
}

# Words that must NEVER be treated as stock tickers
_STOPWORDS = {
    "AND", "BUY", "THE", "FOR", "GET", "HOW", "ARE", "YOU", "CAN", "HAS",
    "HAD", "WAS", "NOT", "YES", "SHOULD", "ANALYZE", "ANALYSIS", "CURRENT",
    "MARKET", "TODAY", "TREND", "SHOW", "TELL", "GIVE", "WHAT", "WHICH",
    "WHEN", "WHO", "WHERE", "EXPLAIN", "COMPARE", "SUMMARIZE", "ABOUT",
    "WITH", "FROM", "THAT", "THIS", "WILL", "DOES", "MAKE", "INTO", "INDIA",
    "STOCK", "PRICE", "DATA", "HELP", "INFO", "NEWS", "LOOK", "FIND", "TOP",
    "BEST", "GOOD", "BAD", "HIGH", "LOW", "OPEN", "CLOSE", "SIDE", "SIDE",
    "GIVE", "SOME", "MORE", "LESS", "VERY", "MUCH", "MANY", "FEW",
    "PORTFOLIO", "HOLDING", "HOLDINGS", "VOLATILE", "VOLATILITY",
    "PERFORMING", "PERFORMER",
}


def _resolve_symbol(text):
    """Return a canonical Yahoo Finance ticker or None."""
    t = text.lower().strip()

    # 1. Check exact multi-word aliases first (longest match wins)
    for alias in sorted(ALIAS_MAP.keys(), key=len, reverse=True):
        if alias in t:
            return ALIAS_MAP[alias]

    # 2. Try direct .NS / .BO suffix tickers in the original text
    m = re.search(r'\b([A-Z]{2,12}(?:\.NS|\.BO))\b', text, re.IGNORECASE)
    if m:
        return m.group(1).upper()

    # 3. Try bare uppercase ticker (3-10 chars) that is NOT a stop-word
    m = re.search(r'\b([A-Z]{3,10})\b', text)
    if m:
        tok = m.group(1).upper()
        if tok not in _STOPWORDS:
            return tok

    return None


# ---------------------------------------------------------------------------
# Intent classifier
# ---------------------------------------------------------------------------
def _classify_intent(message):
    m = message.lower()

    if re.search(r'\bcompare\b', m):
        return "compare"
    if re.search(r'\b(portfolio|my holdings|my stocks|my positions)\b', m):
        return "portfolio"
    if re.search(r'\b(top.performing|best.stocks|top.stocks|top.gainers|top.losers)\b', m):
        return "top_stocks"
    if re.search(r'\b(today.s.volatility|volatility.today|how.volatile|market.volatile)\b', m):
        return "volatility_today"
    if re.search(r'\b(india.vix|vix.impact|impact.of.vix|what.is.vix|explain.vix|how.vix)\b', m):
        return "explain_vix"
    if re.search(r'\b(macd|moving average convergence)\b', m):
        return "explain_macd"
    if re.search(r'\b(rsi|relative strength)\b', m):
        return "explain_rsi"
    if re.search(r'\b(bollinger|bands|bb)\b', m):
        return "explain_bb"
    if re.search(r'\b(fibonacci|fib)\b', m):
        return "explain_fibonacci"
    if re.search(r'\b(hedge|options|puts|calls|hedging)\b', m):
        return "explain_vix"
    if re.search(r'\b(market|nifty|sensex|indices|index|current.*market|market.*trend|market.*status)\b', m):
        return "market_summary"
    if re.search(r'\b(nifty 50|nifty50|^nsei)\b', m):
        return "analyze_index"
    # Stock analysis — must have a recognisable symbol
    sym = _resolve_symbol(message)
    if sym:
        return "analyze_stock"

    # Is ASCII printable? If mostly non-ASCII → politely decline
    printable_ratio = sum(1 for c in message if c.isascii() and c.isprintable()) / max(len(message), 1)
    if printable_ratio < 0.6:
        return "non_english"

    return "unknown"


# ---------------------------------------------------------------------------
# Main service class
# ---------------------------------------------------------------------------
class AIAssistantService:

    @staticmethod
    def get_response(message):
        """
        Classify the user message and route to the appropriate handler.
        Returns a Markdown string.
        """
        raw = message.strip()
        intent = _classify_intent(raw)

        handlers = {
            "compare":          lambda: AIAssistantService._handle_comparison(raw),
            "portfolio":        lambda: AIAssistantService._handle_portfolio_analysis(),
            "top_stocks":       lambda: AIAssistantService._handle_top_stocks(),
            "volatility_today": lambda: AIAssistantService._handle_volatility_today(),
            "explain_vix":      lambda: AIAssistantService._explain_vix(),
            "explain_macd":     lambda: AIAssistantService._explain_macd(),
            "explain_rsi":      lambda: AIAssistantService._explain_rsi(),
            "explain_bb":       lambda: AIAssistantService._explain_bb(),
            "explain_fibonacci":lambda: AIAssistantService._explain_fibonacci(),
            "market_summary":   lambda: AIAssistantService._handle_market_summary(),
            "analyze_index":    lambda: AIAssistantService._handle_market_summary(),
            "analyze_stock":    lambda: AIAssistantService._handle_stock_analysis(
                                    _resolve_symbol(raw), raw),
            "non_english":      lambda: AIAssistantService._handle_non_english(raw),
            "unknown":          lambda: AIAssistantService._handle_unknown(raw),
        }

        try:
            return handlers[intent]()
        except Exception as exc:
            return (
                f"### ⚠️ Service Error\n\n"
                f"An error occurred while processing your request: **{type(exc).__name__}**.\n\n"
                f"Details: `{str(exc)[:200]}`\n\n"
                f"Please try again or choose a different query."
            )

    # -----------------------------------------------------------------------
    # Stock analysis
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_stock_analysis(symbol, message):
        if not symbol:
            return AIAssistantService._get_help_response()

        # Fetch profile
        try:
            profile = StockService.get_stock_profile(symbol)
        except Exception as e:
            return (
                f"### Data Unavailable\n\n"
                f"Could not fetch profile for **{symbol}**: `{str(e)[:150]}`\n\n"
                f"The market data provider may be temporarily unavailable. Try again shortly."
            )

        if isinstance(profile, dict) and "error" in profile:
            return (
                f"### Symbol Not Found\n\n"
                f"**{symbol}** could not be found. Please use a valid NSE ticker "
                f"(e.g. `RELIANCE.NS`, `INFY.NS`, `TCS.NS`)."
            )

        name = profile.get("name", symbol)
        price = profile.get("live_price", 0.0)
        currency = profile.get("currency", "INR")
        chg = profile.get("price_change", 0.0)
        chg_pct = profile.get("price_change_percent", 0.0)
        sign = "+" if chg >= 0 else ""

        # Fetch indicators (non-fatal)
        tech_rec, tech_conf, tech_reasons = "HOLD", 50.0, []
        rsi_val = "N/A"
        try:
            indicators = IndicatorService.calculate_indicators(symbol)
            if isinstance(indicators, dict) and "error" not in indicators:
                tech_rec = indicators.get("signal", {}).get("recommendation", "HOLD")
                tech_conf = indicators.get("signal", {}).get("confidence", 50.0)
                tech_reasons = indicators.get("signal", {}).get("reasons", [])
                rsi_val = indicators.get("indicators", {}).get("RSI", "N/A")
        except Exception:
            pass

        # Fetch ML prediction (non-fatal)
        ml_pred_summary, ml_trend, ml_conf, ml_reasons = "N/A", "HOLD", 0.0, []
        ml_probs = {}
        try:
            prediction = PredictionService.get_prediction(symbol)
            if isinstance(prediction, dict) and "error" not in prediction:
                ml_trend = prediction.get("prediction", prediction.get("trend", "HOLD"))
                ml_conf = prediction.get("confidence_score", 0.0)
                ml_probs = prediction.get("probabilities", {})
                ml_reasons = prediction.get("reasons", [])
                ml_pred_summary = f"BUY {ml_probs.get('BUY', 0)}% | SELL {ml_probs.get('SELL', 0)}% | HOLD {ml_probs.get('HOLD', 0)}%"
        except Exception:
            pass

        # Fetch news sentiment (non-fatal)
        news_sentiment, pos_pct, neg_pct = "NEUTRAL", 0.0, 0.0
        try:
            news_data = NewsService.get_company_news(symbol)
            if isinstance(news_data, dict) and "sentiment_summary" in news_data:
                ss = news_data["sentiment_summary"]
                news_sentiment = ss.get("overall_sentiment", "NEUTRAL")
                pos_pct = ss.get("positive_percent", 0.0)
                neg_pct = ss.get("negative_percent", 0.0)
        except Exception:
            pass

        # Consensus
        scores = {"BUY": 1, "HOLD": 0, "SELL": -1}
        consensus_val = scores.get(tech_rec, 0) + scores.get(ml_trend, 0)
        if news_sentiment == "POSITIVE":
            consensus_val += 0.5
        elif news_sentiment == "NEGATIVE":
            consensus_val -= 0.5
        if consensus_val >= 1.0:
            consensus_action = "🟢 BULLISH — BUY"
        elif consensus_val <= -1.0:
            consensus_action = "🔴 BEARISH — SELL"
        else:
            consensus_action = "🟡 NEUTRAL — HOLD"

        reasons_text = "\n".join(f"{i+1}. {r}" for i, r in enumerate(tech_reasons[:2])) if tech_reasons else "- No specific observations."
        ml_reasons_text = "\n".join(f"{i+1}. {r}" for i, r in enumerate(ml_reasons[:2])) if ml_reasons else "- Model running in fallback mode."

        response = f"""### AI Analytical Report: {name} ({symbol})

#### Market Position

| Metric | Value |
| :--- | :--- |
| **Live Price** | {currency} {price:,.2f} ({sign}{chg_pct:.2f}%) |
| **Sector** | {profile.get("sector", "N/A")} |
| **Industry** | {profile.get("industry", "N/A")} |
| **52-Week Range** | {currency} {profile.get("fifty_two_week_low", 0.0):,.2f} – {currency} {profile.get("fifty_two_week_high", 0.0):,.2f} |
| **RSI (14)** | {rsi_val} |

---

#### 1. Technical Indicator Summary

- **Signal:** **{tech_rec}** (Confidence: {tech_conf:.1f}%)
- **Observations:**

{reasons_text}

---

#### 2. ML Signal Forecast (Calibrated Random Forest)

- **Signal:** **{ml_trend}** ({ml_pred_summary})
- **Signal Probability:** {ml_conf:.1f}%
- **SHAP Insights:**

{ml_reasons_text}

---

#### 3. News & Sentiment

- **Overall Sentiment:** **{news_sentiment}** (Positive: {pos_pct:.1f}% | Negative: {neg_pct:.1f}%)

---

### Consensus Recommendation: {consensus_action}

*Disclaimer: AI-generated analysis for educational purposes only. Not financial advice.*
"""
        return response

    # -----------------------------------------------------------------------
    # Comparison
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_comparison(message):
        # Extract up to 2 symbols
        m = message.lower()
        found = []
        for alias in sorted(ALIAS_MAP.keys(), key=len, reverse=True):
            if alias in m and ALIAS_MAP[alias] not in found:
                found.append(ALIAS_MAP[alias])
            if len(found) == 2:
                break

        # Fall back to regex for explicit .NS tickers
        if len(found) < 2:
            tickers = re.findall(r'\b([A-Za-z]{2,12}\.(?:NS|BO))\b', message, re.IGNORECASE)
            for t in tickers:
                u = t.upper()
                if u not in found:
                    found.append(u)
                if len(found) == 2:
                    break

        if len(found) < 2:
            found = ["TCS.NS", "INFY.NS"]

        s1, s2 = found[0], found[1]

        # Fetch data
        try:
            p1 = StockService.get_stock_profile(s1)
            p2 = StockService.get_stock_profile(s2)
        except Exception as e:
            return f"### Comparison Unavailable\n\nCould not fetch data: `{str(e)[:150]}`"

        if "error" in p1 or "error" in p2:
            return (
                f"### Comparison Error\n\n"
                f"One or both symbols could not be found (**{s1}**, **{s2}**). "
                f"Please use valid NSE tickers like `TCS.NS` and `INFY.NS`."
            )

        try:
            ind1 = IndicatorService.calculate_indicators(s1)
            ind2 = IndicatorService.calculate_indicators(s2)
        except Exception:
            ind1, ind2 = {}, {}

        try:
            pred1 = PredictionService.get_prediction(s1)
            pred2 = PredictionService.get_prediction(s2)
        except Exception:
            pred1, pred2 = {}, {}

        def _safe_pct(d, key, default=0.0):
            v = d.get(key, default)
            return float(v) if v is not None else default

        return f"""### Stock Comparison: {p1.get('name', s1)} vs {p2.get('name', s2)}

| Metric | {s1} | {s2} |
| :--- | :--- | :--- |
| **Price** | {p1.get('currency','INR')} {p1.get('live_price', 0.0):,.2f} | {p2.get('currency','INR')} {p2.get('live_price', 0.0):,.2f} |
| **Daily Change %** | {_safe_pct(p1,'price_change_percent'):+.2f}% | {_safe_pct(p2,'price_change_percent'):+.2f}% |
| **Market Cap** | ₹{p1.get('market_cap',0):,} | ₹{p2.get('market_cap',0):,} |
| **RSI (14)** | {ind1.get('indicators', {}).get('RSI', 'N/A')} | {ind2.get('indicators', {}).get('RSI', 'N/A')} |
| **Technical Signal** | {ind1.get('signal', {}).get('recommendation', 'N/A')} | {ind2.get('signal', {}).get('recommendation', 'N/A')} |
| **ML BUY / SELL / HOLD** | {pred1.get('probabilities', {}).get('BUY', '—')}% / {pred1.get('probabilities', {}).get('SELL', '—')}% / {pred1.get('probabilities', {}).get('HOLD', '—')}% | {pred2.get('probabilities', {}).get('BUY', '—')}% / {pred2.get('probabilities', {}).get('SELL', '—')}% / {pred2.get('probabilities', {}).get('HOLD', '—')}% |
| **ML Trend** | {pred1.get('prediction', pred1.get('trend', 'N/A'))} | {pred2.get('prediction', pred2.get('trend', 'N/A'))} |
| **Sector** | {p1.get('sector', 'N/A')} | {p2.get('sector', 'N/A')} |

#### Summary

- **Technical Strength:** {s1} shows a **{ind1.get('signal', {}).get('recommendation', 'N/A')}** signal vs {s2} showing **{ind2.get('signal', {}).get('recommendation', 'N/A')}**.
- **ML Signal:** {s1} -> **{pred1.get('prediction', 'N/A')}** ({pred1.get('confidence_score', 'N/A')}%); {s2} -> **{pred2.get('prediction', 'N/A')}** ({pred2.get('confidence_score', 'N/A')}%).

*Not financial advice. Data sourced from Upstox API.*
"""

    # -----------------------------------------------------------------------
    # Market Summary
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_market_summary():
        try:
            data = DashboardService.get_market_overview()
        except Exception as e:
            return f"### Market Data Unavailable\n\nCould not fetch market overview: `{str(e)[:150]}`"

        indices = data.get("indices", {})
        vix = indices.get("INDIA_VIX", {})
        sentiment = data.get("market_sentiment", {})

        def _fmt(d, key, fmt=".2f"):
            v = d.get(key)
            if v is None:
                return "N/A"
            try:
                return f"{v:{fmt}}"
            except Exception:
                return str(v)

        return f"""### Today's Indian Stock Market Summary

#### Major Indices

| Index | Level | Change % |
| :--- | ---: | ---: |
| **NIFTY 50** | {_fmt(indices.get('NIFTY_50', {}), 'value', ',.0f')} | {_fmt(indices.get('NIFTY_50', {}), 'change_percent', '+.2f')}% |
| **SENSEX** | {_fmt(indices.get('SENSEX', {}), 'value', ',.0f')} | {_fmt(indices.get('SENSEX', {}), 'change_percent', '+.2f')}% |
| **BANK NIFTY** | {_fmt(indices.get('BANK_NIFTY', {}), 'value', ',.0f')} | {_fmt(indices.get('BANK_NIFTY', {}), 'change_percent', '+.2f')}% |

#### India VIX (Volatility Index)

- **Current VIX Level:** **{vix.get('vix_value', 'N/A')}**
- **Status:** **{vix.get('status', 'N/A')}**
- **Assessment:** {vix.get('description', 'No assessment available.')}

#### News Sentiment

- **Consensus:** **{sentiment.get('overall_sentiment', 'NEUTRAL')}**
- Positive: {sentiment.get('positive_percent', 0.0):.1f}% | Negative: {sentiment.get('negative_percent', 0.0):.1f}% | Neutral: {sentiment.get('neutral_percent', 0.0):.1f}%

> VIX and Nifty correlate inversely. Rising VIX typically signals increasing hedging demand. Consider reducing high-beta positions when VIX exceeds 18.
"""

    # -----------------------------------------------------------------------
    # Portfolio analysis
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_portfolio_analysis():
        try:
            from backend.server.database.mongodb import db
            if db.portfolio is None:
                return (
                    "### Portfolio Analysis Unavailable\n\n"
                    "The database is currently offline. Portfolio data cannot be retrieved."
                )
        except Exception:
            return "### Portfolio Analysis Unavailable\n\nDatabase connection failed."

        return """### Analyze My Portfolio

To analyze your personal portfolio holdings, please navigate to the **My Portfolio** page where you can:

1. **View real-time P&L** — current value vs. your average buy price for each holding.
2. **See sector allocation** — how your investments are spread across Energy, Technology, Banking, etc.
3. **Check ML predictions** — click any holding in the portfolio to load ML predictions for that stock on the ML Predictions page.
4. **Monitor 7-day trend** — a valuation curve built from actual closing prices × your held quantities.

**Quick links in the sidebar:**
- **My Portfolio** — full holdings and P&L
- **ML Predictions** — select a stock to run the Random Forest forecast
- **AI Assistant** — ask me: *"Analyze RELIANCE.NS"* for a specific stock report

> To get a specific stock analysis, ask me: **"Analyze RELIANCE.NS"** or **"Should I buy INFY?"**
"""

    # -----------------------------------------------------------------------
    # Top stocks
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_top_stocks():
        watchlist = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS"]
        rows = []
        for sym in watchlist:
            try:
                p = StockService.get_stock_profile(sym)
                if isinstance(p, dict) and "error" not in p:
                    chg = p.get("price_change_percent", 0.0)
                    rows.append((sym, p.get("name", sym), p.get("live_price", 0.0), chg, p.get("sector", "N/A")))
            except Exception:
                pass

        if not rows:
            return "### Top Stocks\n\nMarket data is currently unavailable. Please try again shortly."

        rows.sort(key=lambda x: x[3], reverse=True)
        table = "| Ticker | Name | Price | Change % | Sector |\n| :--- | :--- | ---: | ---: | :--- |\n"
        for sym, name, price, chg, sector in rows:
            sign = "+" if chg >= 0 else ""
            table += f"| **{sym}** | {name} | ₹{price:,.2f} | {sign}{chg:.2f}% | {sector} |\n"

        return f"""### Top Performing Stocks (Nifty Large-Cap Snapshot)

{table}

> Data sourced from NSE/yFinance. Sorted by today's price change. For detailed analysis, ask: **"Analyze RELIANCE.NS"**
"""

    # -----------------------------------------------------------------------
    # Volatility today
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_volatility_today():
        try:
            from backend.server.services.india_vix_service import IndiaVixService
            vix_data = IndiaVixService.get_vix_data()
        except Exception as e:
            return f"### Volatility Data Unavailable\n\n`{str(e)[:150]}`"

        vix_val = vix_data.get("vix_value", None)
        status = vix_data.get("status", "UNKNOWN")
        desc = vix_data.get("description", "")

        if vix_val is None:
            return "### Today's Volatility\n\nIndia VIX data is currently unavailable. Check back during NSE market hours (9:15 AM – 3:30 PM IST)."

        if vix_val <= 13:
            regime = "🟢 Low Volatility (Complacent)"
            advice = "Market participants are complacent. Option premiums are cheap — good time to buy protective puts at low cost."
        elif vix_val <= 18:
            regime = "🟡 Normal Volatility"
            advice = "Normal market swings. Standard swing trading parameters apply. Maintain balanced sector allocations."
        elif vix_val <= 25:
            regime = "🟠 Elevated Volatility"
            advice = "Caution advised. Consider reducing high-beta positions. Covered calls can capture elevated option premiums."
        else:
            regime = "🔴 High Volatility (Fear / Panic)"
            advice = "Market in panic mode. Increase cash allocation. Avoid leveraged positions. Protective puts on Nifty are recommended."

        return f"""### Today's Market Volatility

#### India VIX Live Reading

| Metric | Value |
| :--- | :--- |
| **India VIX Level** | **{vix_val:.2f}** |
| **Status** | **{status}** |
| **Volatility Regime** | {regime} |

**Assessment:** {desc}

#### Portfolio Recommendation

{advice}

#### VIX Reference Levels

1. **VIX ≤ 13 (Complacent):** Low hedging costs. Good for accumulation.
2. **13 < VIX ≤ 18 (Normal):** Standard swing trade parameters apply.
3. **18 < VIX ≤ 25 (Elevated):** Increase cash, reduce leverage.
4. **VIX > 25 (High Fear):** Defensive posture. Capital preservation over returns.
"""

    # -----------------------------------------------------------------------
    # Indicators
    # -----------------------------------------------------------------------
    @staticmethod
    def _explain_rsi():
        return """### Relative Strength Index (RSI) Explained

The **RSI** is a momentum oscillator that measures the speed and magnitude of price movements. It oscillates between **0 and 100**.

#### How to Read RSI

1. **Oversold (< 30):** The asset has experienced severe selling pressure and may be trading at a discount. This is a potential **buy/reversal signal**.
2. **Overbought (> 70):** The price has run up quickly and may be overvalued. This is a potential **pullback/sell signal**.
3. **Neutral (30–70):** Momentum is consolidated and steady. No strong directional bias.

#### Key Limitations

- In strong trends, RSI can remain overbought or oversold for extended periods.
- Best used in **ranging/oscillating markets**, not strong trending ones.
- Combine with MACD and Bollinger Bands for confirmation.

#### Example

If RELIANCE.NS has RSI = 72, the stock is **overbought** — consider waiting for a pullback before entering a long position.
"""

    @staticmethod
    def _explain_macd():
        return """### MACD (Moving Average Convergence Divergence) Explained

**MACD** is a trend-following momentum indicator showing the relationship between two EMAs.

#### Key Components

1. **MACD Line:** 12-day EMA minus 26-day EMA — measures immediate momentum.
2. **Signal Line:** 9-day EMA of the MACD Line — acts as the trigger.
3. **Histogram:** MACD Line minus Signal Line — shows convergence/divergence strength.

#### Trading Rules

- **Bullish Crossover:** MACD crosses **above** Signal Line → Momentum turning upward → **BUY signal**
- **Bearish Crossover:** MACD crosses **below** Signal Line → Momentum turning downward → **SELL signal**
- **Zero-Line Crossover:** MACD crossing above 0 is bullish; below 0 is bearish.
- **Histogram Divergence:** Price making new highs while histogram falls = weakening momentum (warning).
"""

    @staticmethod
    def _explain_vix():
        try:
            from backend.server.services.india_vix_service import IndiaVixService
            vix_data = IndiaVixService.get_vix_data()
            vix_val = vix_data.get("vix_value", None)
            status = vix_data.get("status", "UNKNOWN")
            desc = vix_data.get("description", "")
        except Exception:
            vix_val, status, desc = None, "Unavailable", ""

        vix_display = f"**{vix_val:.2f}** — {status}" if vix_val is not None else "**Unavailable** (check market hours)"

        if vix_val and vix_val <= 13.0:
            advice = "Current VIX is low — option premiums are cheap. Consider buying protective puts at low cost."
        elif vix_val and vix_val <= 18.0:
            advice = "VIX is in normal range. Standard swing trading parameters apply."
        else:
            advice = "VIX is elevated! Avoid high-beta leverage. Increase cash allocation, write covered calls for premium."

        return f"""### India VIX (Volatility Index) Explained

**India VIX** is NSE's fear gauge — it represents investor expectations of Nifty 50 volatility over the next 30 calendar days. Computed from Nifty option bid-ask quotes.

#### Live VIX Reading

- **Current VIX:** {vix_display}
- **Assessment:** {desc or 'Real-time data not available.'}

#### VIX Interpretation

1. **VIX ≤ 13 (Complacent):** Low volatility. Market is calm. Protective puts are cheap.
2. **13 < VIX ≤ 18 (Normal):** Normal market volatility. Sector rotation strategy works well.
3. **18 < VIX ≤ 25 (Elevated):** Fear increasing. Reduce leverage. Buy insurance puts.
4. **VIX > 25 (High Fear):** Panic. Capital preservation mode. Covered calls, defensive sectors.

#### Portfolio & Options Strategy

{advice}

#### Key Insight

> India VIX and Nifty 50 are **negatively correlated** — when VIX rises sharply, Nifty typically falls. Use VIX spikes as a contrarian buying opportunity after the volatility subsides.
"""

    @staticmethod
    def _explain_fibonacci():
        return """### Fibonacci Retracement Explained

**Fibonacci Retracement** levels mark potential support and resistance zones based on the Fibonacci sequence.

#### Key Retracement Levels

- **23.6%** — Shallow correction in a strong trend
- **38.2%** — Common retracement in an active trend
- **50.0%** — Psychological midpoint (not a Fibonacci number, but widely watched)
- **61.8%** — The "Golden Ratio" — strongest retracement support level
- **78.6%** — Deep correction; last line before trend reversal

#### How to Apply

1. Identify a significant price swing (swing high to swing low or vice versa).
2. Draw Fibonacci levels from the swing low to swing high (for an uptrend).
3. Watch for price to bounce at these levels with supporting candlestick patterns.

#### Example

If NIFTY 50 rallied from 21,000 to 24,000, the 61.8% retracement level is at ~22,146 — a strong potential support zone.
"""

    @staticmethod
    def _explain_bb():
        return """### Bollinger Bands Explained

**Bollinger Bands** are volatility bands placed above and below a moving average. They expand during high volatility and contract during low volatility.

#### Structure

- **Middle Band:** 20-day Simple Moving Average (SMA)
- **Upper Band:** Middle Band + 2 Standard Deviations
- **Lower Band:** Middle Band − 2 Standard Deviations

#### How to Use

1. **The Squeeze:** When bands narrow sharply, low volatility precedes a breakout. Direction is confirmed by other indicators.
2. **Band Touch — Overbought:** Price touching the upper band signals potential overbought conditions.
3. **Band Touch — Oversold:** Price touching the lower band signals potential oversold conditions.
4. **Walking the Band:** In strong trends, price can "walk" along the upper or lower band for extended periods.

#### Combined Strategy

Combine Bollinger Band squeezes with RSI to identify both the breakout direction and confirm momentum.
"""

    # -----------------------------------------------------------------------
    # Unknown / Non-English / Help
    # -----------------------------------------------------------------------
    @staticmethod
    def _handle_non_english(raw):
        return """### I Didn't Understand That

It looks like your message may be in a non-English script or contained unrecognised characters.

**VOLATIQ AI Analyst** currently supports **English queries**. Here are some examples you can try:

- *"Analyze INFY"*
- *"Should I buy Reliance?"*
- *"Compare TCS and Infosys"*
- *"Explain RSI"*
- *"What is India VIX?"*
- *"Summarize today's market"*
"""

    @staticmethod
    def _handle_unknown(raw):
        return f"""### I'm Not Sure What You Mean

I received: *"{raw[:100]}"*

I couldn't identify a stock ticker, index, or recognised command in your message. Here's what I can help with:

#### Try One of These

1. **Analyze a stock** — *"Analyze RELIANCE.NS"* or *"How is TCS looking?"*
2. **Buy/sell guidance** — *"Should I buy Infosys?"*
3. **Compare two stocks** — *"Compare TCS and Infosys"*
4. **Market overview** — *"Summarize today's market"* or *"Current NIFTY 50 level"*
5. **India VIX** — *"What is India VIX?"* or *"Today's volatility"*
6. **Technical indicators** — *"Explain RSI"*, *"Explain MACD"*, *"Bollinger Bands"*
7. **My portfolio** — *"Analyze my portfolio"*

If you're looking for a specific stock, use the NSE ticker format: `SYMBOL.NS` (e.g., `INFY.NS`, `HDFCBANK.NS`).
"""

    @staticmethod
    def _get_help_response():
        return """### VOLATIQ AI Analyst

I am your intelligent stock robo-advisor for Indian markets. I can query real-time NSE/BSE data, analyze technical indicators, run ML predictions, and check India VIX correlations.

#### Commands You Can Try

1. **Analyze a Stock:** *"Should I buy Reliance?"* or *"Analyze INFY"* or *"How is TCS looking?"*
2. **Compare Stocks:** *"Compare TCS and Infosys"* or *"Compare Reliance and HDFC"*
3. **Market Summary:** *"Summarize today's market"* or *"Current NIFTY 50"*
4. **India VIX:** *"What is India VIX?"* or *"Today's volatility"*
5. **Technical Explanations:** *"Explain RSI"*, *"Explain MACD"*, *"Bollinger Bands"*
6. **Top Stocks:** *"Show top performing stocks"*
7. **My Portfolio:** *"Analyze my portfolio"*
"""
