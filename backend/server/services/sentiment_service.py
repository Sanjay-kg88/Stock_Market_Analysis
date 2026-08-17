import re

class SentimentService:
    _vader_analyzer = None
    _nltk_ready = False

    @classmethod
    def _initialize_vader(cls):
        if cls._nltk_ready:
            return
        try:
            import nltk
            from nltk.sentiment.vader import SentimentIntensityAnalyzer
            
            # Silently download vader_lexicon
            nltk.download('vader_lexicon', quiet=True)
            cls._vader_analyzer = SentimentIntensityAnalyzer()
            cls._nltk_ready = True
            print("NLTK VADER Sentiment Analyzer successfully initialized.")
        except Exception as e:
            print(f"NLTK VADER initialization failed ({str(e)}). Falling back to rule-based keyword analyzer.")
            cls._nltk_ready = False

    @staticmethod
    def analyze_text(text):
        """
        Analyzes a single string and returns positive, negative, and neutral scores.
        """
        if not text:
            return {"positive": 0.0, "negative": 0.0, "neutral": 1.0, "compound": 0.0, "label": "NEUTRAL"}
            
        # Try to initialize VADER if not done yet
        SentimentService._initialize_vader()
        
        if SentimentService._nltk_ready and SentimentService._vader_analyzer:
            try:
                scores = SentimentService._vader_analyzer.polarity_scores(text)
                compound = scores['compound']
                
                if compound >= 0.05:
                    label = "POSITIVE"
                elif compound <= -0.05:
                    label = "NEGATIVE"
                else:
                    label = "NEUTRAL"
                    
                return {
                    "positive": round(scores['pos'], 2),
                    "negative": round(scores['neg'], 2),
                    "neutral": round(scores['neu'], 2),
                    "compound": round(compound, 2),
                    "label": label
                }
            except Exception as e:
                print(f"VADER runtime error: {str(e)}. Using fallback model.")
                
        # Safe Fallback: Rule-based Keyword Lexicon
        positive_keywords = {
            "buy", "bullish", "profit", "surge", "gain", "rise", "growth", "upbeat", "expand", 
            "positive", "win", "high", "success", "outperform", "beat", "rally", "upgrade", 
            "recommend", "strong", "higher", "acquire", "dividend", "revenue", "earnings"
        }
        negative_keywords = {
            "sell", "bearish", "loss", "drop", "slide", "panic", "plummet", "fall", "contract", 
            "negative", "fail", "low", "defeat", "underperform", "miss", "crash", "downgrade", 
            "risk", "weak", "lower", "debt", "fine", "penalty", "lawsuit", "slump", "decline"
        }
        
        words = re.findall(r'\b\w+\b', text.lower())
        pos_count = sum(1 for w in words if w in positive_keywords)
        neg_count = sum(1 for w in words if w in negative_keywords)
        
        total = len(words) if words else 1
        pos_score = pos_count / total
        neg_score = neg_count / total
        
        # Calculate a simulated compound
        diff = pos_count - neg_count
        if diff > 0:
            compound = min(0.1 * diff, 1.0)
            label = "POSITIVE"
        elif diff < 0:
            compound = max(0.1 * diff, -1.0)
            label = "NEGATIVE"
        else:
            compound = 0.0
            label = "NEUTRAL"
            
        neu_score = 1.0 - (pos_score + neg_score)
        
        return {
            "positive": round(pos_score, 2),
            "negative": round(neg_score, 2),
            "neutral": round(neu_score, 2),
            "compound": round(compound, 2),
            "label": label
        }

    @staticmethod
    def aggregate_sentiments(headlines):
        """
        Takes a list of headlines, calculates sentiments, and returns distribution metrics.
        """
        if not headlines:
            return {"positive_percent": 0.0, "negative_percent": 0.0, "neutral_percent": 100.0, "overall_sentiment": "NEUTRAL"}
            
        results = [SentimentService.analyze_text(h) for h in headlines]
        
        pos_count = sum(1 for r in results if r["label"] == "POSITIVE")
        neg_count = sum(1 for r in results if r["label"] == "NEGATIVE")
        neu_count = sum(1 for r in results if r["label"] == "NEUTRAL")
        
        total = len(results)
        
        pos_pct = round((pos_count / total) * 100, 1)
        neg_pct = round((neg_count / total) * 100, 1)
        neu_pct = round((neu_count / total) * 100, 1)
        
        # Determine overall consensus
        if pos_pct > neg_pct and pos_pct >= 40.0:
            overall = "POSITIVE"
        elif neg_pct > pos_pct and neg_pct >= 40.0:
            overall = "NEGATIVE"
        else:
            overall = "NEUTRAL"
            
        return {
            "positive_percent": pos_pct,
            "negative_percent": neg_pct,
            "neutral_percent": neu_pct,
            "overall_sentiment": overall,
            "sample_size": total
        }
