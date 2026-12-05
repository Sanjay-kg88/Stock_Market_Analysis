import os
import sys
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import pytest

os.environ["QUANTUM_DISABLE_BG_THREADS"] = "1"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from upstox_client.feeder.proto import MarketDataFeedV3_pb2 as pb
from backend.server.app import app
from backend.server.ml.train_model import train_classification_model
from backend.server.services.explainability_service import ExplainabilityService
from backend.server.services.fno_service import FnoService
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.news_service import NewsService
from backend.server.services.prediction_scheduler import PredictionScheduler
from backend.server.services.prediction_service import _round_probabilities_to_100
from backend.server.services.sentiment_service import SentimentService
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.services.upstox_ws_service import decode_feed_v3_binary, normalize_ws_feed_entry
from backend.server.utils.config import Config


def _make_ohlcv_fixture(n: int = 240, base: float = 2500.0, seed: int = 42, with_volume: bool = True) -> pd.DataFrame:
    """Isolated deterministic test fixture strictly for offline ML & indicator unit tests."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2025-01-01", periods=n, freq="B")
    rets = rng.normal(0.0005, 0.015, size=n)
    close = base * np.cumprod(1.0 + rets)
    open_p = close * (1.0 + rng.normal(0.0, 0.004, size=n))
    high = np.maximum(open_p, close) * (1.0 + rng.uniform(0.001, 0.01, size=n))
    low = np.minimum(open_p, close) * (1.0 - rng.uniform(0.001, 0.01, size=n))
    vol = rng.integers(500_000, 3_000_000, size=n) if with_volume else np.zeros(n, dtype=int)
    return pd.DataFrame({
        "time": [d.strftime("%Y-%m-%d") for d in dates],
        "date_str": [d.strftime("%Y-%m-%d") for d in dates],
        "open": np.round(open_p, 2),
        "high": np.round(high, 2),
        "low": np.round(low, 2),
        "close": np.round(close, 2),
        "volume": vol,
        "has_volume": with_volume,
    })


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_flask_health_and_safe_connection_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "healthy"

    conn_resp = client.get("/api/market/connection")
    assert conn_resp.status_code == 200
    conn = conn_resp.get_json()
    assert conn["provider"] == "Upstox"
    # Ensure zero credentials leaked in connection response
    raw_text = str(conn)
    assert "UPSTOX_API_SECRET=" not in raw_text
    assert "access_token" not in str(conn["credentials"]).lower() or isinstance(conn["credentials"]["has_access_token"], bool)


def test_instrument_resolution_and_search():
    rel = InstrumentService.resolve_instrument("RELIANCE")
    tcs = InstrumentService.resolve_instrument("TCS.NS")
    vix = InstrumentService.resolve_instrument("^INDIAVIX")
    nifty = InstrumentService.resolve_instrument("NIFTY 50")
    sensex = InstrumentService.resolve_instrument("^BSESN")

    assert rel is not None and rel["instrument_key"] == "NSE_EQ|INE002A01018"
    assert tcs is not None and tcs["instrument_key"] == "NSE_EQ|INE467B01029"
    assert vix is not None and vix["instrument_key"] == "NSE_INDEX|India VIX"
    assert nifty is not None and nifty["instrument_key"] == "NSE_INDEX|Nifty 50"
    assert sensex is not None and sensex["instrument_key"] == "BSE_INDEX|SENSEX"

    results = InstrumentService.search_instruments("Reliance")
    assert any(r["trading_symbol"] == "RELIANCE" for r in results)


def test_upstox_protobuf_v3_decoding_and_normalization():
    resp_msg = pb.FeedResponse()
    resp_msg.type = pb.Type.Value("live_feed") if hasattr(pb, "Type") else 1
    resp_msg.currentTs = 1733220000000

    feed = resp_msg.feeds["NSE_EQ|INE002A01018"]
    feed.fullFeed.marketFF.ltpc.ltp = 1315.45
    feed.fullFeed.marketFF.ltpc.cp = 1300.00
    feed.fullFeed.marketFF.ltpc.ltq = 25
    feed.fullFeed.marketFF.ltpc.ltt = 1733220000000
    feed.fullFeed.marketFF.vtt = 4500120

    raw_bytes = resp_msg.SerializeToString()
    decoded = decode_feed_v3_binary(raw_bytes)
    assert "feeds" in decoded
    norm = normalize_ws_feed_entry("NSE_EQ|INE002A01018", decoded["feeds"]["NSE_EQ|INE002A01018"], decoded.get("currentTs"))
    assert norm["live_price"] == pytest.approx(1315.45)
    assert norm["previous_close"] == pytest.approx(1300.00)
    assert norm["price_change"] == pytest.approx(15.45)
    assert norm["volume"] == 4500120
    assert norm["provider"] == "Upstox"


def test_candle_normalization_dedup_and_5m_to_10m_aggregation():
    raw = [
        ["2026-12-03T09:20:00+05:30", 101.0, 103.0, 100.5, 102.0, 1200, 0],
        ["2026-12-03T09:15:00+05:30", 100.0, 101.5, 99.5, 101.0, 1000, 0],
        ["2026-12-03T09:15:00+05:30", 100.0, 101.5, 99.5, 101.0, 1000, 0],  # duplicate
    ]
    norm = UpstoxClientService._normalize_candles(raw, "NSE_EQ|INE002A01018")
    assert len(norm) == 2
    assert norm[0]["time"] < norm[1]["time"]

    agg = StockService._aggregate_candles(norm, bucket_minutes=10)
    assert len(agg) == 1
    assert agg[0]["open"] == 100.0
    assert agg[0]["high"] == 103.0
    assert agg[0]["low"] == 99.5
    assert agg[0]["close"] == 102.0
    assert agg[0]["volume"] == 2200

    # Index without volume must not fabricate volume
    idx_norm = UpstoxClientService._normalize_candles(
        [["2026-12-03T09:15:00+05:30", 24000, 24100, 23950, 24050, 0, 0]],
        "NSE_INDEX|Nifty 50",
    )
    assert idx_norm[0]["has_volume"] is False
    assert idx_norm[0]["volume"] is None


def test_token_expiration_and_stale_data_detection():
    UpstoxAuthService.mark_token_expired("Simulated 401 expiry")
    state = UpstoxAuthService.get_status(check_env_reload=False)
    assert state["authenticated"] is False
    assert state["status"] == "TOKEN_EXPIRED"

    stale_status = StockService._compute_data_status(
        {"authenticated": True, "market_open": True},
        ws_quote={"received_epoch": 1.0},  # very old
    )
    assert stale_status == "STALE DATA"

    closed_status = StockService._compute_data_status(
        {"authenticated": True, "market_open": False},
        ws_quote=None,
    )
    assert closed_status == "MARKET CLOSED"


def test_technical_indicators_all_categories_and_index_volume_exclusion():
    eq_df = _make_ohlcv_fixture(240, base=2500.0, seed=10, with_volume=True)
    res_eq = IndicatorService.calculate_indicators("RELIANCE.NS", history_data=eq_df.to_dict("records"), timeframe="1Y")
    assert "error" not in res_eq
    ind = res_eq["indicators"]
    for key in ("SMA_5", "SMA_20", "SMA_200", "EMA_9", "EMA_20", "MACD", "RSI", "Stoch_K", "ADX", "Supertrend", "BB_Upper", "Keltner_Upper", "ATR", "Historical_Volatility", "Relative_Volume", "VWAP", "MFI"):
        assert ind[key] is not None

    idx_df = _make_ohlcv_fixture(120, base=24000.0, seed=20, with_volume=False)
    res_idx = IndicatorService.calculate_indicators("^NSEI", history_data=idx_df.to_dict("records"), timeframe="6M")
    assert res_idx["has_volume"] is False
    assert res_idx["indicators"]["Relative_Volume"] is None
    assert res_idx["indicators"]["VWAP"] is None


def test_news_sentiment_dedup_leakage_and_unavailable_handling():
    pos = SentimentService.analyze_text("Reliance Industries profit surges on strong quarterly earnings growth")
    neg = SentimentService.analyze_text("Stock crashes amid regulatory penalty and weak revenue")
    assert pos["label"] == "POSITIVE"
    assert neg["label"] == "NEGATIVE"

    now_utc = datetime.now(timezone.utc)
    raw_arts = [
        {
            "heading": "TCS wins major deal",
            "summary": "Strong revenue growth in cloud services",
            "article_link": "https://upstox.com/news/tcs-1",
            "thumbnail": "https://assets.upstox.com/tcs.webp",
            "published_time": int((now_utc - timedelta(hours=2)).timestamp() * 1000),
        },
        {
            "heading": "TCS wins major deal!",
            "summary": "Duplicate headline",
            "article_link": "https://upstox.com/news/tcs-2",
            "published_time": int((now_utc - timedelta(hours=1)).timestamp() * 1000),
        },
        {
            "heading": "Old stale TCS news",
            "summary": "Published 12 days ago",
            "article_link": "https://upstox.com/news/tcs-old",
            "published_time": int((now_utc - timedelta(days=12)).timestamp() * 1000),
        },
        {
            "heading": "Future leaked article",
            "summary": "Should be excluded",
            "article_link": "https://upstox.com/news/tcs-future",
            "published_time": int((now_utc + timedelta(hours=5)).timestamp() * 1000),
        },
    ]
    processed = NewsService._process_articles(raw_arts, ["tcs"], as_of=now_utc)
    # Future article excluded, duplicate excluded, outdated kept tagged as is_outdated=True
    assert len(processed) == 2
    assert processed[0]["title"] == "TCS wins major deal"
    assert processed[0]["is_outdated"] is False
    assert processed[1]["title"] == "Old stale TCS news"
    assert processed[1]["is_outdated"] is True

    # Aggregate must exclude outdated articles from active sample_size
    agg = SentimentService.aggregate_article_sentiments(processed, ["tcs"])
    assert agg["sample_size"] == 1
    assert agg["outdated_count"] == 1

    # When Upstox tokens are empty, must report unavailable rather than fabricating articles
    orig_ana = Config.UPSTOX_ANALYTICS_TOKEN
    orig_acc = Config.UPSTOX_ACCESS_TOKEN
    Config.UPSTOX_ANALYTICS_TOKEN = ""
    Config.UPSTOX_ACCESS_TOKEN = ""
    NewsService.invalidate_cache()
    try:
        res = NewsService.get_company_news("RELIANCE.NS", as_of=now_utc)
        assert res["available"] is False
        assert res["news"] == []
    finally:
        Config.UPSTOX_ANALYTICS_TOKEN = orig_ana
        Config.UPSTOX_ACCESS_TOKEN = orig_acc
        NewsService.invalidate_cache()


def test_ml_training_calibration_shap_and_probability_summing(tmp_path, monkeypatch):
    import backend.server.ml.train_model as tm
    monkeypatch.setattr(tm, "MODELS_DIR", str(tmp_path))

    rel_df = _make_ohlcv_fixture(260, base=2600.0, seed=101, with_volume=True)
    tcs_df = _make_ohlcv_fixture(260, base=3900.0, seed=202, with_volume=True)
    vix_df = _make_ohlcv_fixture(260, base=14.5, seed=303, with_volume=False)
    nifty_df = _make_ohlcv_fixture(260, base=23500.0, seed=404, with_volume=False)

    meta_rel = train_classification_model("RELIANCE.NS", df=rel_df, vix_df=vix_df, nifty_df=nifty_df, horizon_minutes=15, has_volume=True)
    meta_tcs = train_classification_model("TCS.NS", df=tcs_df, vix_df=vix_df, nifty_df=nifty_df, horizon_minutes=15, has_volume=True)

    assert meta_rel["symbol"] == "RELIANCE.NS"
    assert meta_tcs["symbol"] == "TCS.NS"
    assert "accuracy" in meta_rel["metrics"]
    assert "brier_score" in meta_rel["metrics"]
    assert "backtest" in meta_rel["metrics"]

    # Load saved model and verify SHAP TreeExplainer + news_sentiment_score inclusion
    import joblib
    bundle = joblib.load(tm._safe_model_filename("RELIANCE.NS"))
    rf = bundle["rf_model"]
    cols = bundle["feature_columns"]
    assert "news_sentiment_score" in cols
    X_sample = pd.DataFrame([np.zeros(len(cols))], columns=cols)
    expl = ExplainabilityService.explain_prediction(
        rf,
        X_sample,
        2,
        {
            "close_price": 2650.0,
            "has_volume": True,
            "indicators": {"RSI": 58.2, "MACD": 4.1, "MACD_Signal": 2.9, "SMA_20": 2610, "SMA_50": 2580, "EMA_9": 2635, "EMA_20": 2615, "BB_Upper": 2700, "BB_Lower": 2540, "ADX": 29.4, "Relative_Volume": 1.35},
            "price_action": {"breakout_signal": "CONSOLIDATION"},
            "levels": {"support_30d": 2510, "resistance_30d": 2695},
            "india_vix": {"vix_value": 14.2, "regime": "MODERATE"},
            "news_sentiment": {"available": False, "overall_sentiment": "UNAVAILABLE"},
            "broader_market": {"change_percent": 0.42},
        },
    )
    assert expl["method"] == "SHAP TreeExplainer"
    assert len(expl["factors"]) >= 10

    probs = _round_probabilities_to_100(0.123, 0.056, 0.821)
    assert round(probs["buy"] + probs["sell"] + probs["hold"], 1) == 100.0


def test_option_chain_max_pain_and_scheduler_settings(client):
    rows = [
        {"strike_price": 24000.0, "call": {"oi": 1000}, "put": {"oi": 5000}},
        {"strike_price": 24100.0, "call": {"oi": 3000}, "put": {"oi": 3000}},
        {"strike_price": 24200.0, "call": {"oi": 6000}, "put": {"oi": 1000}},
    ]
    mp = FnoService._compute_max_pain(rows)
    assert mp == 24100.0

    r_put = client.put("/api/ml/settings", json={"interval_minutes": 10, "horizon_minutes": 15})
    assert r_put.status_code == 200
    assert r_put.get_json()["interval_minutes"] == 10

    r_bad = client.put("/api/ml/settings", json={"interval_minutes": 7})
    assert r_bad.status_code == 400
    PredictionScheduler.update_settings(interval_minutes=15)
