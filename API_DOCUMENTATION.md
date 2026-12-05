# QUANTUM Stock Platform — Backend API Documentation

Base URL: `http://localhost:5000/api`

## Market Data & Upstox Endpoints (`/api/market`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/market/overview` | Live Indian indices, NSE gainers/losers, breadth, and VADER market news sentiment |
| `GET` | `/api/market/indices` | Major Indian indices (`INDIA VIX`, `NIFTY 50`, `BANK NIFTY`, `SENSEX`, `FINNIFTY`, `NIFTY IT`, `MIDCAP`) + full index directory |
| `GET` | `/api/market/india-vix` | Live India VIX metrics, intraday/historical series, IV vs Realized HV, spike detection, NIFTY correlation |
| `GET/POST` | `/api/market/quotes` | Batch quotes (`?symbols=RELIANCE.NS,TCS.NS` or JSON `{"symbols": [...]}`) |
| `GET` | `/api/market/stocks` | Paginated search across Upstox NSE/BSE instrument master |
| `GET` | `/api/market/search?q=...` | Dynamic autocomplete search across NSE/BSE equities & indices |
| `GET` | `/api/market/historical?symbol=...&timeframe=6M` | Historical OHLCV candles (`1D`, `1W`, `1M`, `3M`, `6M`, `1Y`, `3Y`, `5Y`, `MAX`) |
| `GET` | `/api/market/intraday?symbol=...&timeframe=5m` | Intraday candles (`1m`, `5m`, `10m`, `15m`, `30m`, `1h`) in `Asia/Kolkata` |
| `GET` | `/api/market/futures?underlying=NIFTY` | Active futures contracts with LTP, OI, volume, expiry |
| `GET` | `/api/market/expiries?underlying=NIFTY` | Available option expiry dates |
| `GET` | `/api/market/option-chain?underlying=NIFTY&expiry=YYYY-MM-DD` | Option chain with Call/Put LTP, OI, OI change, IV, Delta, Gamma, Theta, Vega, PCR, Max Pain |
| `GET` | `/api/market/status` | Upstox auth, market open/closed state, and WebSocket V3 status |
| `GET` | `/api/market/connection` | Safe credential flags, auth state, instrument stats, scheduler status |
| `POST` | `/api/market/reload-config` | Reload `backend/.env`, validate Upstox auth, clear caches, and activate WS + ML |
| `POST` | `/api/market/subscribe` | Dynamically subscribe instruments to WebSocket V3 (`{"symbols": [...], "mode": "full"}`) |
| `GET` | `/api/market/stream` | Server-Sent Events (SSE) live stream of WebSocket V3 ticks and status changes |

## Machine Learning Endpoints (`/api/ml` & `/api/prediction`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET/POST` | `/api/ml/predict` | Calibrated BUY/SELL/HOLD probabilities + SHAP explanation for any symbol |
| `POST` | `/api/ml/refresh` | Force-refresh quote, candles, VIX, news sentiment, and ML inference |
| `GET` | `/api/ml/probabilities?symbol=...` | Compact probability & countdown payload |
| `GET` | `/api/ml/explanation?symbol=...` | SHAP TreeExplainer factor attributions & top supporting/opposing factors |
| `GET` | `/api/ml/history?symbol=...` | MongoDB stored prediction history |
| `GET` | `/api/ml/performance?symbol=...` | Out-of-sample evaluation metrics & backtest summary |
| `POST` | `/api/ml/train` | Train/retrain calibrated Random Forest classifier for a symbol |
| `GET/PUT` | `/api/ml/settings` | Get or update auto-refresh interval (`10` or `15` minutes) & horizon |
| `GET` | `/api/prediction/<symbol>` | Legacy-compatible prediction endpoint returning full 3-class + SHAP payload |

## News & Sentiment Endpoints (`/api/news`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/news/market?q=...&detailed=true` | Indian & global financial news with VADER sentiment scores |
| `GET` | `/api/news/company/<symbol>` | Company/stock-specific news & weighted VADER sentiment summary |
| `GET` | `/api/news/sentiment?symbol=...` | Consolidated sentiment counts, score, relevance, and freshness |

## Preserved Platform Endpoints

- `/api/auth/*`: `POST /register`, `POST /login`, `GET /me`, `PUT /settings`, `PUT /change-password`
- `/api/stocks/*`: `GET /search`, `GET /profile/<symbol>`
- `/api/history/<symbol>`
- `/api/indicators/<symbol>`
- `/api/portfolio/*`: `GET /summary`, `POST /buy`, `POST /sell`, `DELETE /delete/<symbol>`
- `/api/watchlist/*`: `GET ''`, `POST /add`, `PUT /update/<symbol>`, `DELETE /remove/<symbol>`
- `/api/dashboard/*`: `GET /overview`, `GET /vix`, `GET /notifications`
- `/api/ai-assistant/*`: `POST /chat`, `GET /health`
