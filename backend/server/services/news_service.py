import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from backend.server.database.mongodb import db
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.sentiment_service import SentimentService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))

# Representative NSE flagship equity instrument keys (max 30 per Upstox /v2/news call)
_MARKET_BASKET_KEYS = [
    "NSE_EQ|INE002A01018",  # RELIANCE
    "NSE_EQ|INE467B01029",  # TCS
    "NSE_EQ|INE009A01021",  # INFY
    "NSE_EQ|INE040A01034",  # HDFCBANK
    "NSE_EQ|INE090A01021",  # ICICIBANK
    "NSE_EQ|INE062A01020",  # SBIN
    "NSE_EQ|INE154A01025",  # ITC
    "NSE_EQ|INE397D01024",  # BHARTIARTL
    "NSE_EQ|INE155A01022",  # TATAMOTORS
    "NSE_EQ|INE075A01022",  # WIPRO
    "NSE_EQ|INE860A01027",  # HCLTECH
    "NSE_EQ|INE238A01034",  # AXISBANK
    "NSE_EQ|INE237A01028",  # KOTAKBANK
    "NSE_EQ|INE018A01030",  # LT
    "NSE_EQ|INE585B01010",  # MARUTI
    "NSE_EQ|INE296A01024",  # BAJFINANCE
    "NSE_EQ|INE001A01036",  # SUNPHARMA
    "NSE_EQ|INE081A01020",  # TATASTEEL
]

_INDEX_BASKET_KEYS = {
    "BANK NIFTY": [
        "NSE_EQ|INE040A01034", "NSE_EQ|INE090A01021", "NSE_EQ|INE062A01020",
        "NSE_EQ|INE238A01034", "NSE_EQ|INE237A01028",
    ],
    "FINNIFTY": [
        "NSE_EQ|INE040A01034", "NSE_EQ|INE090A01021", "NSE_EQ|INE296A01024",
        "NSE_EQ|INE237A01028", "NSE_EQ|INE238A01034",
    ],
    "NIFTY IT": [
        "NSE_EQ|INE467B01029", "NSE_EQ|INE009A01021", "NSE_EQ|INE075A01022",
        "NSE_EQ|INE860A01027",
    ],
    "NIFTY AUTO": [
        "NSE_EQ|INE155A01022", "NSE_EQ|INE585B01010",
    ],
    "NIFTY PHARMA": [
        "NSE_EQ|INE001A01036",
    ],
    "NIFTY METAL": [
        "NSE_EQ|INE081A01020",
    ],
    "NIFTY ENERGY": [
        "NSE_EQ|INE002A01018",
    ],
}


def _format_age_label(age_hours: Optional[float], is_outdated: bool) -> str:
    if age_hours is None:
        return "Timestamp unavailable"
    if age_hours < 1.0:
        mins = max(1, int(round(age_hours * 60)))
        return f"{mins}m ago"
    if age_hours < 24.0:
        return f"{int(round(age_hours))}h ago"
    days = int(round(age_hours / 24.0))
    if is_outdated:
        return f"Outdated ({days}d ago)"
    return f"{days}d ago"


class NewsService:
    """
    Official Upstox News V2 & NLTK VADER sentiment pipeline.
    - Endpoint: GET https://api.upstox.com/v2/news
    - Auth: UPSTOX_ANALYTICS_TOKEN from backend/.env (no separate NEWS_API_KEY required)
    - Refresh interval: 2 minutes (120s TTL), subject to Upstox API rate limits
    - Deduplicates headlines & URLs, detects outdated (>7d) news, prevents future leakage
    - Never fabricates fake news or fake sentiment when the API fails or returns empty
    """

    _cache: Dict[str, Any] = {}
    _lock = threading.Lock()
    _ttl = 120  # 2 minutes

    @classmethod
    def invalidate_cache(cls):
        with cls._lock:
            cls._cache.clear()

    @staticmethod
    def _extract_raw_articles(data_obj: Any, preferred_keys: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Flatten Upstox /v2/news `data` dict (instrument_key -> list[article]) into raw article dicts,
        preserving instrument_key attribution and sorting newest-first prior to deduplication.
        """
        items: List[Dict[str, Any]] = []
        if isinstance(data_obj, dict):
            ordered_keys = []
            for k in (preferred_keys or []):
                if k in data_obj:
                    ordered_keys.append(k)
            for k in data_obj.keys():
                if k not in ordered_keys:
                    ordered_keys.append(k)

            for k in ordered_keys:
                arr = data_obj.get(k) or []
                if not isinstance(arr, list):
                    continue
                for art in arr:
                    if isinstance(art, dict):
                        copy_art = dict(art)
                        copy_art.setdefault("_instrument_key", k)
                        items.append(copy_art)
        elif isinstance(data_obj, list):
            for art in data_obj:
                if isinstance(art, dict):
                    items.append(dict(art))

        # Sort newest first so deduplication preserves freshest article
        def _sort_key(a: Dict[str, Any]) -> float:
            dt = SentimentService.parse_timestamp(
                a.get("published_time") or a.get("published_timestamp") or a.get("publishedAt") or a.get("time")
            )
            return dt.timestamp() if dt else 0.0

        items.sort(key=_sort_key, reverse=True)
        return items

    @staticmethod
    def _process_articles(
        raw_articles: List[Dict[str, Any]],
        keywords: List[str],
        as_of: Optional[datetime] = None,
        include_outdated: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Normalize Upstox /v2/news articles, remove duplicates, filter future-dated items,
        detect outdated (>7 days) articles, and score sentiment via NLTK VADER.
        """
        ref_now = SentimentService.parse_timestamp(as_of) or datetime.now(timezone.utc)
        seen_titles = set()
        seen_urls = set()
        processed: List[Dict[str, Any]] = []

        for art in raw_articles or []:
            title = (
                art.get("heading")
                or art.get("headline")
                or art.get("title")
                or ""
            ).strip()
            url = (
                art.get("article_link")
                or art.get("article_url")
                or art.get("url")
                or ""
            ).strip()
            if not title or title == "[Removed]":
                continue

            norm_title = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
            norm_url = url.split("#")[0].rstrip("/").lower() if url else ""
            if not norm_title or norm_title in seen_titles or (norm_url and norm_url in seen_urls):
                continue

            raw_ts = (
                art.get("published_time")
                or art.get("published_timestamp")
                or art.get("publishedAt")
                or art.get("time")
            )
            pub_dt = SentimentService.parse_timestamp(raw_ts)
            if pub_dt is not None:
                # Prevent future-data leakage (5-min clock skew tolerance)
                if pub_dt > ref_now + timedelta(minutes=5):
                    continue
                pub_iso_utc = pub_dt.isoformat()
                pub_iso_ist = pub_dt.astimezone(IST).isoformat()
                pub_epoch_ms = int(pub_dt.timestamp() * 1000)
            else:
                pub_iso_utc = ""
                pub_iso_ist = ""
                pub_epoch_ms = None

            seen_titles.add(norm_title)
            if norm_url:
                seen_urls.add(norm_url)

            summary = (art.get("summary") or art.get("description") or "").strip()
            thumbnail = (art.get("thumbnail") or art.get("thumbnail_url") or art.get("urlToImage") or "").strip()
            source_name = (
                (art.get("source") or {}).get("name")
                if isinstance(art.get("source"), dict)
                else (art.get("source") or "Upstox News")
            )

            sentiment = SentimentService.analyze_text(f"{title}. {summary}" if summary else title)
            rf = SentimentService.compute_relevance_and_freshness(
                {
                    "title": title,
                    "summary": summary,
                    "published_epoch_ms": pub_epoch_ms,
                    "time": pub_iso_utc,
                },
                keywords,
                as_of=ref_now,
            )

            if not include_outdated and rf["is_outdated"]:
                continue

            processed.append({
                "title": title,
                "headline": title,
                "summary": summary,
                "url": url,
                "article_url": url,
                "source": source_name,
                "time": pub_iso_ist or pub_iso_utc,
                "published_at": pub_iso_utc,
                "published_ist": pub_iso_ist,
                "published_epoch_ms": pub_epoch_ms,
                "image": thumbnail,
                "thumbnail": thumbnail,
                "instrument_key": art.get("_instrument_key"),
                "sentiment": sentiment,
                "relevance": rf["relevance"],
                "freshness": rf["freshness"],
                "age_hours": rf["age_hours"],
                "age_label": _format_age_label(rf["age_hours"], rf["is_outdated"]),
                "freshness_status": rf["freshness_status"],
                "is_outdated": rf["is_outdated"],
            })

        return processed

    @classmethod
    def _fetch_upstox_news(
        cls,
        instrument_keys: List[str],
        page_size: int = 50,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        if Config.has_env_changed():
            Config.reload()
            cls.invalidate_cache()

        token = (Config.UPSTOX_ANALYTICS_TOKEN or Config.UPSTOX_ACCESS_TOKEN or "").strip()
        if not token:
            return {
                "available": False,
                "status": "TOKEN_MISSING",
                "error": "UPSTOX_ANALYTICS_TOKEN is not configured in backend/.env. Live news unavailable.",
                "data": {},
            }

        cache_key = f"upstox_news:{','.join(instrument_keys)}:{page_size}"
        if not force_refresh:
            with cls._lock:
                hit = cls._cache.get(cache_key)
                if hit and time.time() < hit["exp"]:
                    return hit["val"]

        res = UpstoxClientService.get_news(
            category="instrument_keys",
            instrument_keys=instrument_keys,
            page_number=1,
            page_size=page_size,
            force_refresh=force_refresh,
        )

        if not res.get("ok"):
            return {
                "available": False,
                "status": res.get("status", "UPSTOX_NEWS_ERROR"),
                "error": res.get("error") or "Upstox News API request failed.",
                "data": {},
            }

        out = {
            "available": True,
            "status": "OK",
            "error": None,
            "data": res.get("data") or {},
            "metadata": res.get("metadata") or {},
            "fetched_at": datetime.now(IST).isoformat(),
        }
        with cls._lock:
            cls._cache[cache_key] = {"val": out, "exp": time.time() + cls._ttl}
        return out

    @staticmethod
    def _resolve_keys_for_query(query: str) -> List[str]:
        """Resolve search query to matching Upstox equity instrument keys + market basket."""
        keys = list(_MARKET_BASKET_KEYS)
        q_clean = (query or "").strip()
        if q_clean and q_clean.lower() not in ("stock market", "indian market", "market", "all"):
            matches = InstrumentService.search_instruments(q_clean, limit=6)
            extra = [
                m["instrument_key"]
                for m in matches
                if m.get("instrument_key") and ("_EQ|" in m["instrument_key"])
            ]
            # Put matched instruments first, keep within Upstox's 30-key limit
            keys = list(dict.fromkeys(extra + keys))[:30]
        return keys

    @staticmethod
    def get_market_news(query: str = "stock market", force_refresh: bool = False) -> List[Dict[str, Any]]:
        detailed = NewsService.get_market_news_detailed(query=query, force_refresh=force_refresh)
        return detailed.get("news", [])

    @staticmethod
    def get_market_news_detailed(query: str = "stock market", force_refresh: bool = False) -> Dict[str, Any]:
        keys = NewsService._resolve_keys_for_query(query)
        res = NewsService._fetch_upstox_news(keys, page_size=50, force_refresh=force_refresh)

        if not res["available"]:
            return {
                "available": False,
                "provider": "Upstox",
                "status": res["status"],
                "error": res["error"],
                "news": [],
                "sentiment_summary": SentimentService.aggregate_article_sentiments([]),
                "refresh_interval_seconds": NewsService._ttl,
                "last_updated": datetime.now(IST).isoformat(),
            }

        raw_articles = NewsService._extract_raw_articles(res["data"])
        q_clean = (query or "").strip()
        is_generic = not q_clean or q_clean.lower() in ("stock market", "indian market", "market", "all")

        keywords = ["nifty", "sensex", "india", "rbi", "market", "economy", "earnings", "sebi"]
        if not is_generic:
            terms = [t.lower() for t in re.split(r"[\s,]+", q_clean) if len(t) >= 2 and t.lower() not in ("or", "and")]
            keywords = terms + keywords

        articles = NewsService._process_articles(raw_articles, keywords)

        if not is_generic:
            terms = [t.lower() for t in re.split(r"[\s,]+", q_clean) if len(t) >= 2 and t.lower() not in ("or", "and")]
            if terms:
                filtered = [
                    a for a in articles
                    if any(t in f"{a['title']} {a['summary']}".lower() for t in terms)
                ]
                if filtered:
                    articles = filtered

        summary = SentimentService.aggregate_article_sentiments(articles, keywords)
        return {
            "available": True,
            "provider": "Upstox",
            "status": "OK",
            "error": None,
            "news": articles,
            "sentiment_summary": summary,
            "outdated_count": summary.get("outdated_count", 0),
            "refresh_interval_seconds": NewsService._ttl,
            "last_updated": res.get("fetched_at") or datetime.now(IST).isoformat(),
        }

    @staticmethod
    def get_company_news(
        symbol: str,
        as_of: Optional[datetime] = None,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        rec = InstrumentService.resolve_instrument(symbol)
        tsym = rec["trading_symbol"] if rec else symbol.upper().replace(".NS", "").replace(".BO", "").strip()
        canonical_sym = (rec.get("legacy_symbol") or tsym) if rec else symbol.upper().strip()
        company_name = rec["name"] if rec else tsym
        inst_key = rec.get("instrument_key") if rec else None

        # Check short MongoDB cache (2 min = 120s) when live & not forced
        token = (Config.UPSTOX_ANALYTICS_TOKEN or Config.UPSTOX_ACCESS_TOKEN or "").strip()
        if as_of is None and not force_refresh and db.news_cache is not None and token:
            try:
                cached = db.news_cache.find_one({"symbol": tsym})
                if cached and (datetime.utcnow() - cached.get("updated_at", datetime.min)).total_seconds() < NewsService._ttl:
                    return {
                        "symbol": canonical_sym,
                        "trading_symbol": tsym,
                        "instrument_key": inst_key,
                        "name": company_name,
                        "provider": "Upstox",
                        "available": True,
                        "status": "OK",
                        "error": None,
                        "news": cached.get("news", []),
                        "sentiment_summary": cached.get("sentiment_summary", {}),
                        "refresh_interval_seconds": NewsService._ttl,
                        "last_updated": cached.get("last_updated") or datetime.now(IST).isoformat(),
                    }
            except Exception:
                pass

        if not rec:
            return {
                "symbol": symbol,
                "provider": "Upstox",
                "available": False,
                "status": "INSTRUMENT_NOT_FOUND",
                "error": f"Instrument '{symbol}' was not found in the Upstox NSE/BSE master.",
                "news": [],
                "sentiment_summary": SentimentService.aggregate_article_sentiments([]),
                "refresh_interval_seconds": NewsService._ttl,
            }

        is_index = inst_key.startswith("NSE_INDEX|") or inst_key.startswith("BSE_INDEX|")
        if is_index:
            query_keys = _INDEX_BASKET_KEYS.get(tsym, _MARKET_BASKET_KEYS)
        else:
            query_keys = [inst_key]

        res = NewsService._fetch_upstox_news(query_keys, page_size=50, force_refresh=force_refresh)
        if not res["available"]:
            return {
                "symbol": canonical_sym,
                "trading_symbol": tsym,
                "instrument_key": inst_key,
                "name": company_name,
                "provider": "Upstox",
                "available": False,
                "status": res["status"],
                "error": res["error"],
                "news": [],
                "sentiment_summary": SentimentService.aggregate_article_sentiments([]),
                "refresh_interval_seconds": NewsService._ttl,
                "last_updated": datetime.now(IST).isoformat(),
            }

        raw_articles = NewsService._extract_raw_articles(res["data"], preferred_keys=query_keys)
        name_words = [
            w.lower() for w in re.sub(r"\b(Limited|Ltd|India|Industries)\b", "", company_name, flags=re.IGNORECASE).split()
            if len(w) > 2
        ]
        keywords = list(dict.fromkeys([tsym.lower(), *name_words[:3], "india", "earnings"]))
        articles = NewsService._process_articles(raw_articles, keywords, as_of=as_of)
        summary = SentimentService.aggregate_article_sentiments(articles, keywords)
        last_updated = res.get("fetched_at") or datetime.now(IST).isoformat()

        if as_of is None and db.news_cache is not None and articles:
            try:
                db.news_cache.update_one(
                    {"symbol": tsym},
                    {
                        "$set": {
                            "symbol": tsym,
                            "instrument_key": inst_key,
                            "news": articles,
                            "sentiment_summary": summary,
                            "last_updated": last_updated,
                            "updated_at": datetime.utcnow(),
                        }
                    },
                    upsert=True,
                )
            except Exception:
                pass

        return {
            "symbol": canonical_sym,
            "trading_symbol": tsym,
            "instrument_key": inst_key,
            "name": company_name,
            "provider": "Upstox",
            "available": True,
            "status": "OK",
            "error": None,
            "news": articles,
            "sentiment_summary": summary,
            "outdated_count": summary.get("outdated_count", 0),
            "refresh_interval_seconds": NewsService._ttl,
            "last_updated": last_updated,
        }
