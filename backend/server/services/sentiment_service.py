import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class SentimentService:
    _vader_analyzer = None
    _nltk_ready = False

    # Domain-specific financial adjustments added gently to VADER lexicon
    _FINANCE_WORDS = {
        "bullish": 2.2,
        "bearish": -2.2,
        "outperform": 1.8,
        "underperform": -1.8,
        "upgrade": 1.7,
        "downgrade": -1.8,
        "breakout": 1.5,
        "slump": -1.8,
        "rally": 1.9,
        "surge": 1.8,
        "plunge": -2.1,
        "plummet": -2.2,
        "dividend": 1.2,
        "buyback": 1.4,
        "default": -2.0,
        "bankruptcy": -2.8,
        "ebitda": 0.4,
        "headwind": -1.4,
        "tailwind": 1.4,
    }

    @classmethod
    def _initialize_vader(cls):
        if cls._nltk_ready:
            return
        try:
            import nltk
            from nltk.sentiment.vader import SentimentIntensityAnalyzer
            try:
                cls._vader_analyzer = SentimentIntensityAnalyzer()
            except LookupError:
                nltk.download("vader_lexicon", quiet=True)
                cls._vader_analyzer = SentimentIntensityAnalyzer()
            cls._vader_analyzer.lexicon.update(cls._FINANCE_WORDS)
            cls._nltk_ready = True
        except Exception as e:
            print(f"[SentimentService] NLTK VADER unavailable ({e}); using rule-based financial lexicon.")
            cls._nltk_ready = False

    @staticmethod
    def analyze_text(text: str) -> Dict[str, Any]:
        if not text:
            return {"positive": 0.0, "negative": 0.0, "neutral": 1.0, "compound": 0.0, "label": "NEUTRAL", "engine": "empty"}

        SentimentService._initialize_vader()
        if SentimentService._nltk_ready and SentimentService._vader_analyzer:
            try:
                scores = SentimentService._vader_analyzer.polarity_scores(text)
                compound = float(scores["compound"])
                label = "POSITIVE" if compound >= 0.05 else ("NEGATIVE" if compound <= -0.05 else "NEUTRAL")
                return {
                    "positive": round(float(scores["pos"]), 3),
                    "negative": round(float(scores["neg"]), 3),
                    "neutral": round(float(scores["neu"]), 3),
                    "compound": round(compound, 3),
                    "label": label,
                    "engine": "NLTK_VADER",
                }
            except Exception:
                pass

        # Deterministic financial rule-based fallback
        pos_words = {
            "buy", "bullish", "profit", "surge", "gain", "rise", "growth", "upbeat", "expand",
            "positive", "win", "high", "outperform", "beat", "rally", "upgrade", "strong",
            "dividend", "revenue", "earnings", "buyback", "tailwind",
        }
        neg_words = {
            "sell", "bearish", "loss", "drop", "slide", "panic", "plummet", "fall", "plunge",
            "negative", "fail", "underperform", "miss", "crash", "downgrade", "risk", "weak",
            "debt", "fine", "penalty", "lawsuit", "slump", "decline", "headwind", "default",
        }
        words = re.findall(r"\b\w+\b", text.lower())
        p_cnt = sum(1 for w in words if w in pos_words)
        n_cnt = sum(1 for w in words if w in neg_words)
        total = max(len(words), 1)
        diff = p_cnt - n_cnt
        compound = max(-1.0, min(1.0, diff * 0.2))
        label = "POSITIVE" if compound >= 0.05 else ("NEGATIVE" if compound <= -0.05 else "NEUTRAL")
        pos_s = round(p_cnt / total, 3)
        neg_s = round(n_cnt / total, 3)
        neu_s = round(max(0.0, 1.0 - pos_s - neg_s), 3)
        return {"positive": pos_s, "negative": neg_s, "neutral": neu_s, "compound": round(compound, 3), "label": label, "engine": "Lexicon"}

    @staticmethod
    def parse_timestamp(raw_ts: Any) -> Optional[datetime]:
        """Parse Unix ms/s epoch or ISO-8601 timestamp into timezone-aware UTC datetime."""
        if raw_ts is None or raw_ts == "":
            return None
        if isinstance(raw_ts, datetime):
            return raw_ts.astimezone(timezone.utc) if raw_ts.tzinfo else raw_ts.replace(tzinfo=timezone.utc)
        try:
            if isinstance(raw_ts, (int, float)) or (isinstance(raw_ts, str) and raw_ts.strip().isdigit()):
                val = float(raw_ts)
                if val > 1e11:  # Unix milliseconds
                    val /= 1000.0
                if val <= 0:
                    return None
                return datetime.fromtimestamp(val, tz=timezone.utc)
            dt = datetime.fromisoformat(str(raw_ts).strip().replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except Exception:
            return None

    @staticmethod
    def compute_relevance_and_freshness(article: Dict[str, Any], keywords: List[str], as_of: Optional[datetime] = None) -> Dict[str, Any]:
        ref_now = SentimentService.parse_timestamp(as_of) or datetime.now(timezone.utc)
        text_blob = f"{article.get('title', '')} {article.get('summary', '')}".lower()

        if not keywords:
            relevance = 0.5
        else:
            hits = sum(1 for kw in keywords if kw.lower() in text_blob)
            relevance = min(1.0, 0.35 + 0.65 * (hits / max(len(keywords), 1)))

        freshness = 0.5
        age_hours: Optional[float] = None
        freshness_status = "UNKNOWN"
        is_outdated = False

        pub_raw = (
            article.get("published_epoch_ms")
            or article.get("published_time")
            or article.get("published_timestamp")
            or article.get("time")
            or article.get("publishedAt")
        )
        dt = SentimentService.parse_timestamp(pub_raw)
        if dt is not None:
            age_hours = round(max(0.0, (ref_now - dt).total_seconds() / 3600.0), 2)
            # Exponential decay with 24h half-life
            freshness = math.exp(-age_hours / 24.0)
            if age_hours <= 24.0:
                freshness_status = "FRESH"
            elif age_hours <= 72.0:
                freshness_status = "RECENT"
            elif age_hours <= 168.0:
                freshness_status = "AGING"
            else:
                freshness_status = "OUTDATED"
                is_outdated = True

        return {
            "relevance": round(relevance, 3),
            "freshness": round(freshness, 3),
            "age_hours": age_hours,
            "freshness_status": freshness_status,
            "is_outdated": is_outdated,
        }

    @staticmethod
    def aggregate_article_sentiments(articles: List[Dict[str, Any]], keywords: Optional[List[str]] = None) -> Dict[str, Any]:
        active_articles = [a for a in (articles or []) if not a.get("is_outdated")]
        outdated_count = sum(1 for a in (articles or []) if a.get("is_outdated"))

        if not active_articles:
            return {
                "sentiment_score": 0.0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "positive_percent": 0.0,
                "negative_percent": 0.0,
                "neutral_percent": 0.0,
                "overall_sentiment": "OUTDATED_ONLY" if outdated_count > 0 else "UNAVAILABLE",
                "average_relevance": 0.0,
                "average_freshness": 0.0,
                "sample_size": 0,
                "outdated_count": outdated_count,
                "engine": "NLTK_VADER" if SentimentService._nltk_ready else "VADER_Lexicon",
            }

        pos_count = neg_count = neu_count = 0
        weighted_sum = 0.0
        weight_total = 0.0
        rel_list = []
        fresh_list = []
        engines = set()

        for art in active_articles:
            sent = art.get("sentiment") or SentimentService.analyze_text(f"{art.get('title', '')}. {art.get('summary', '')}")
            if sent.get("engine"):
                engines.add(sent["engine"])
            lbl = sent.get("label", "NEUTRAL")
            if lbl == "POSITIVE":
                pos_count += 1
            elif lbl == "NEGATIVE":
                neg_count += 1
            else:
                neu_count += 1

            rf = SentimentService.compute_relevance_and_freshness(art, keywords or [])
            rel = art.get("relevance", rf["relevance"])
            fresh = art.get("freshness", rf["freshness"])
            rel_list.append(rel)
            fresh_list.append(fresh)

            w = max(0.1, rel * (0.4 + 0.6 * fresh))
            weighted_sum += float(sent.get("compound", 0.0)) * w
            weight_total += w

        total = len(active_articles)
        pos_pct = round((pos_count / total) * 100.0, 1)
        neg_pct = round((neg_count / total) * 100.0, 1)
        neu_pct = round((neu_count / total) * 100.0, 1)
        score = round(weighted_sum / weight_total, 4) if weight_total > 0 else 0.0

        if score >= 0.05:
            overall = "POSITIVE"
        elif score <= -0.05:
            overall = "NEGATIVE"
        else:
            overall = "NEUTRAL"

        return {
            "sentiment_score": score,
            "positive_count": pos_count,
            "negative_count": neg_count,
            "neutral_count": neu_count,
            "positive_percent": pos_pct,
            "negative_percent": neg_pct,
            "neutral_percent": neu_pct,
            "overall_sentiment": overall,
            "average_relevance": round(sum(rel_list) / len(rel_list), 3),
            "average_freshness": round(sum(fresh_list) / len(fresh_list), 3),
            "sample_size": total,
            "outdated_count": outdated_count,
            "engine": ", ".join(sorted(engines)) if engines else "NLTK_VADER",
        }

    @staticmethod
    def build_causal_sentiment_series(
        articles: List[Dict[str, Any]],
        bar_times: List[Any],
        lookback_hours: float = 72.0,
    ) -> List[float]:
        """
        Compute a strictly causal news sentiment score for each bar timestamp:
        only articles published on or before the bar timestamp (and within lookback_hours)
        contribute, weighted by relevance and exponential age decay.
        Returns 0.0 when no qualifying articles exist for a bar.
        """
        if not bar_times:
            return []
        if not articles:
            return [0.0] * len(bar_times)

        parsed_arts = []
        for art in articles:
            dt = SentimentService.parse_timestamp(
                art.get("published_epoch_ms") or art.get("published_time") or art.get("time") or art.get("publishedAt")
            )
            if dt is None:
                continue
            sent = art.get("sentiment") or SentimentService.analyze_text(f"{art.get('title', '')}. {art.get('summary', '')}")
            compound = float(sent.get("compound", 0.0) or 0.0)
            rel = float(art.get("relevance", 0.6) or 0.6)
            parsed_arts.append((dt, compound, rel))

        if not parsed_arts:
            return [0.0] * len(bar_times)

        series: List[float] = []
        for bt in bar_times:
            bar_dt = SentimentService.parse_timestamp(bt)
            if bar_dt is None:
                series.append(0.0)
                continue
            # For daily bars ("YYYY-MM-DD" parsed as 00:00 UTC), extend end-of-day IST (15:30 IST = 10:00 UTC)
            if isinstance(bt, str) and len(bt.strip()) == 10:
                bar_dt = bar_dt.replace(hour=10, minute=0, second=0)

            w_sum = 0.0
            w_tot = 0.0
            for art_dt, comp, rel in parsed_arts:
                age_h = (bar_dt - art_dt).total_seconds() / 3600.0
                if 0.0 <= age_h <= lookback_hours:
                    fresh = math.exp(-age_h / 24.0)
                    w = max(0.1, rel * (0.4 + 0.6 * fresh))
                    w_sum += comp * w
                    w_tot += w
            series.append(round(w_sum / w_tot, 4) if w_tot > 0 else 0.0)

        return series

    @staticmethod
    def aggregate_sentiments(headlines: List[str]) -> Dict[str, Any]:
        articles = [{"title": h, "summary": "", "sentiment": SentimentService.analyze_text(h)} for h in (headlines or []) if h]
        return SentimentService.aggregate_article_sentiments(articles)
