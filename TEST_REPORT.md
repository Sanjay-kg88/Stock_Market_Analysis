# QUANTUM Stock Platform — Test & Verification Report

**Test Date:** 2026-12-03  
**Environment:** Windows, Python 3.12.2, Node.js v22.12.0, Vite v8.1.3, scikit-learn 1.9.1, shap 0.54.1, upstox-python-sdk 2.31.0, pytest 9.2.0.

---

## 1. Automated Tests Executed & Passed

### A. Backend Unit & Integration Suite (`pytest -v backend/tests/test_upstox_ml_integration.py`)
**Result:** `9 passed` in `33.55s`

| Test Case | Scope | Status |
| :--- | :--- | :--- |
| `test_flask_health_and_safe_connection_endpoint` | Flask app startup, `/health`, `/api/market/connection`, secret masking | PASSED |
| `test_instrument_resolution_and_search` | Upstox instrument key mapping (`RELIANCE`, `TCS.NS`, `^INDIAVIX`, `NIFTY 50`, `^BSESN`) & search | PASSED |
| `test_upstox_protobuf_v3_decoding_and_normalization` | Upstox Market Data Feed V3 binary Protobuf (`FeedResponse`) decode & tick normalization | PASSED |
| `test_candle_normalization_dedup_and_5m_to_10m_aggregation` | Asia/Kolkata ISO timestamps, deduplication, 09:15 IST-anchored 5m->10m aggregation, index volume exclusion | PASSED |
| `test_token_expiration_and_stale_data_detection` | 401 token expiry state transition, stale tick detection (`>180s`), market-closed status | PASSED |
| `test_technical_indicators_all_categories_and_index_volume_exclusion` | Trend, Momentum, Volatility, Volume (equity vs index exclusion), Price Action indicators | PASSED |
| `test_news_sentiment_dedup_leakage_and_unavailable_handling` | NLTK VADER scoring, headline deduplication, future-timestamp filtering, missing-key unavailable response | PASSED |
| `test_ml_training_calibration_shap_and_probability_summing` | Chronological split, `TimeSeriesSplit` CV, `CalibratedClassifierCV(FrozenEstimator(RF))`, SHAP `TreeExplainer`, 100% probability sum (isolated deterministic fixture) | PASSED |
| `test_option_chain_max_pain_and_scheduler_settings` | Option Chain Max Pain calculation, `/api/ml/settings` 10m/15m validation | PASSED |

### B. React Frontend Build & Lint
- **Production Build (`npm --prefix frontend run build`):** `PASS` (`733 modules transformed`, built in `3.45s`, 0 errors).
- **Linter (`npm --prefix frontend run lint`):** `PASS` (`0 errors`, 37 pre-existing/minor warnings across 51 files).

---

## 2. Tests Pending Live Credentials / Local Services

The following tests require live authenticated credentials in `backend/.env` (`UPSTOX_ACCESS_TOKEN` or `UPSTOX_ANALYTICS_TOKEN`, and `NEWS_API_KEY`) and/or a running local MongoDB service (`mongodb://localhost:27017`) outside the isolated sandbox:

1. **MongoDB Live Connection Test:** `pymongo` ping to `localhost:27017` timed out inside the sandbox (`ServerSelectionTimeoutError`). Verify `mongod` is running locally when starting Flask.
2. **Upstox Authenticated Live API Tests (Pending User Credentials):**
   - Upstox token validation (`/v2/market/status/NSE`)
   - Live India VIX (`NSE_INDEX|India VIX`), NIFTY 50, BANK NIFTY, SENSEX quotes
   - Live RELIANCE, TCS, INFY, and dynamic NSE/BSE stock quotes & market depth
   - Live Historical & Intraday Candle V3 endpoints
   - Live Upstox Market Data Feed V3 WebSocket (`wss://api.upstox.com/v3/feed/market-data-feed`) streaming & reconnect
   - Live Futures & Option Chain (`/v2/option/contract`, `/v2/option/chain`, `/v3/market-quote/option-greek`)
   - Live NewsAPI article retrieval (`NEWS_API_KEY`)
   - Live credential reload activation (`POST /api/market/reload-config`)
   - Live ML model training & 10/15-minute scheduled inference against Upstox candles

> **Note:** All offline ML and indicator tests used isolated deterministic synthetic fixtures (`_make_ohlcv_fixture`) strictly inside `pytest` and never exposed fixture data as live market data in the application.
