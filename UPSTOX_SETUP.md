# Upstox Live Market Data Setup Guide

This guide explains how to configure Upstox API credentials, MongoDB, NewsAPI, and reload the QUANTUM Stock Platform so every module automatically switches to live Upstox market data.

## 1. Prerequisites

- **Python 3.10+** (verified on Python 3.12)
- **Node.js 18+** & npm
- **MongoDB** running locally (`mongodb://localhost:27017`) or MongoDB Atlas URI
- **Upstox Developer Account** ([https://upstox.com/developer/api-documentation/](https://upstox.com/developer/api-documentation/))
- **NewsAPI Key** (optional, for live news sentiment: [https://newsapi.org/](https://newsapi.org/))

## 2. Install Dependencies

### Backend (Python)
```powershell
cd backend
pip install -r requirements.txt
```

### Frontend (React + Vite)
```powershell
cd frontend
npm install
```

## 3. Configure Environment Variables (`backend/.env`)

Copy `.env.example` keys into `backend/.env` and enter your credentials. **Never commit `.env` files to Git.**

```env
PORT=5000
MONGO_URI=mongodb://localhost:27017/stock_market_platform
JWT_SECRET_KEY=your_jwt_secret
JWT_EXPIRY_DAYS=7

UPSTOX_API_KEY=your_upstox_api_key
UPSTOX_API_SECRET=your_upstox_api_secret
UPSTOX_ACCESS_TOKEN=your_upstox_access_token
UPSTOX_ANALYTICS_TOKEN=your_upstox_analytics_token
NEWS_API_KEY=your_newsapi_key

ML_PREDICTION_INTERVAL_MINUTES=15
ML_PREDICTION_HORIZON_MINUTES=15
```

> **Token Note:** You only need **either** `UPSTOX_ACCESS_TOKEN` (standard OAuth token, daily validity) **or** `UPSTOX_ANALYTICS_TOKEN` (long-lived read-only token from Upstox Developer Console -> Analytics). You do **not** need both simultaneously.

## 4. Start MongoDB, Backend & Frontend

### Start MongoDB (Windows Service or manual)
```powershell
net start MongoDB
```

### Start Flask Backend
```powershell
python backend/server/app.py
```

### Start React Frontend
```powershell
cd frontend
npm run dev
```

## 5. Activate Credentials Without Code Changes

After pasting your credentials into `backend/.env`:
1. Either **restart Flask** (`python backend/server/app.py`), **or**
2. Click **Reload Credentials** inside the header status badge (`UPSTOX SETUP REQ` -> `Reload Credentials`), **or** call:
   ```powershell
   Invoke-RestMethod -Method POST -Uri http://localhost:5000/api/market/reload-config
   ```

The backend will automatically:
- Reload `backend/.env`
- Validate authentication via `/v2/market/status/NSE`
- Invalidate stale caches
- Load the official Upstox NSE/BSE/FO instrument master
- Connect Upstox Market Data Feed V3 WebSocket (Protobuf)
- Stream live updates to all React pages via SSE (`/api/market/stream`)
- Activate the ML prediction scheduler

## 6. Troubleshooting

- **`TOKEN_EXPIRED` / HTTP 401:** Upstox OAuth `UPSTOX_ACCESS_TOKEN` expires daily. Generate a new token (or use a valid `UPSTOX_ANALYTICS_TOKEN`), save `backend/.env`, and click **Reload Credentials**.
- **`CREDENTIALS_MISSING`:** Neither `UPSTOX_ACCESS_TOKEN` nor `UPSTOX_ANALYTICS_TOKEN` is populated in `backend/.env`.
- **`MARKET_CLOSED`:** Outside NSE trading hours (Mon–Fri 09:15–15:30 IST) or on exchange holidays, the app displays the latest verified Upstox closing prices with `MARKET CLOSED` status.
- **MongoDB Offline:** Check `MONGO_URI` and ensure `mongod` is running on port `27017`.
