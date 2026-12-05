# ML Prediction Engine & Explainable AI Guide

## 1. Overview

The QUANTUM ML Prediction Engine upgrades the legacy regression script into a **calibrated 3-class Random Forest classifier** (`BUY`, `SELL`, `HOLD / WAIT`) powered by live Upstox market data, historical/intraday candles, India VIX volatility regime, NIFTY 50 trend, technical indicators, and NLTK VADER news sentiment.

## 2. Target & Classification Formulation

For a configurable prediction horizon (`ML_PREDICTION_HORIZON_MINUTES`, default `15` minutes):
- **BUY (`2`):** Future return exceeds a validated positive threshold (`+threshold`)
- **SELL (`0`):** Future return falls below `-threshold`
- **HOLD (`1`):** Future return remains inside `[-threshold, +threshold]` (or prediction confidence/margin is below threshold)

Probabilities are calibrated on a held-out chronological validation slice (`CalibratedClassifierCV` with `FrozenEstimator(RandomForestClassifier)`) and normalized so `BUY + SELL + HOLD = 100%`.

## 3. Feature Set (Strictly Causal, Zero Future Leakage)

- **Price & Returns:** 1, 2, 3, 5-bar returns, gap %
- **Trend:** SMA (5, 10, 20, 50, 100, 200), EMA (9, 12, 20, 26, 50, 200), MACD / Signal / Histogram, ADX (+DI / -DI), Supertrend, Ichimoku Cloud
- **Momentum:** RSI (14), Stochastic RSI, Stochastic %K/%D, ROC (12), Momentum (10), CCI (20), Williams %R (14)
- **Volatility:** India VIX level & change, Bollinger Bands position & width, ATR %, Realized Historical Volatility (20), Keltner Channels
- **Volume (Equities only; excluded for indices without valid volume):** Relative Volume (RVOL), VWAP distance, OBV, CMF, MFI (14)
- **Macro & Sentiment:** NIFTY 50 return & trend, NLTK VADER relevance/freshness-weighted news sentiment score

## 4. Training vs Live Inference Separation

- **Training (`backend/server/ml/train_model.py`):** Chronological 70% Train / 15% Calibration / 15% Out-of-Sample Test split, `TimeSeriesSplit` CV hyperparameter selection, importance-based feature selection, and transaction-cost-aware backtesting (5 bps assumed per trade).
- **Live Inference (`backend/server/services/prediction_service.py`):** Runs every **10 or 15 minutes** (user-configurable) via `PredictionScheduler` without retraining the Random Forest on every cycle. Automatically pauses intraday cycles when the market is closed or data is stale.

### Train / Retrain Manually
Via CLI:
```powershell
python -c "from backend.server.ml.train_model import train_classification_model; print(train_classification_model('RELIANCE.NS'))"
```
Or via API:
```powershell
Invoke-RestMethod -Method POST -Uri http://localhost:5000/api/ml/train -ContentType "application/json" -Body '{"symbol":"RELIANCE.NS","horizon_minutes":15}'
```

## 5. Right-Side Explainable AI Panel (SHAP)

`ExplainabilityService` uses `shap.TreeExplainer` on the trained `RandomForestClassifier` to compute exact per-feature Shapley attributions for the predicted class:
- Contribution percentages are normalized absolute SHAP magnitudes: `|SHAP_i| / sum(|SHAP|) * 100`.
- Each factor explicitly indicates whether it **SUPPORTS** or **OPPOSES** the predicted action.
- Feature contribution percentages measure attribution within the model's decision, **not** independent event probabilities.
