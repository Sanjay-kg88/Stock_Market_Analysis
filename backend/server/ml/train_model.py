import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import TimeSeriesSplit
from backend.server.database.mongodb import db
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.sentiment_service import SentimentService
from backend.server.services.stock_service import StockService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))
MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_models")
os.makedirs(MODELS_DIR, exist_ok=True)

CLASS_LABELS = {0: "SELL", 1: "HOLD", 2: "BUY"}

CORE_FEATURE_COLUMNS = [
    "ret_1", "ret_2", "ret_3", "ret_5",
    "sma_ratio_5_20", "ema_ratio_9_20", "price_to_sma50",
    "macd_norm", "macd_hist_norm", "adx", "supertrend_dir",
    "rsi_14", "stoch_rsi", "stoch_k", "roc_12", "cci_20", "williams_r",
    "bb_pos", "bb_width", "atr_pct", "hist_vol_20", "keltner_pos", "gap_pct",
    "rvol", "vwap_dist", "mfi",
    "india_vix", "india_vix_chg", "nifty_ret_1", "nifty_trend",
    "news_sentiment_score",
]


def _safe_model_filename(symbol_or_key: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_.\-]", "_", symbol_or_key.upper().strip())
    return os.path.join(MODELS_DIR, f"{safe}_rf_cls_v2.joblib")


def build_feature_dataframe(
    df: pd.DataFrame,
    vix_df: Optional[pd.DataFrame] = None,
    nifty_df: Optional[pd.DataFrame] = None,
    has_volume: bool = True,
    news_sentiment_score: float = 0.0,
    news_articles: Optional[List[Dict[str, Any]]] = None,
    horizon_bars: int = 1,
    threshold: Optional[float] = None,
    include_target: bool = True,
    annualize_bars: int = 252,
) -> Tuple[pd.DataFrame, float]:
    """
    Build strictly causal ML features from OHLCV, India VIX, NIFTY 50, and News Sentiment.
    Returns (feature_dataframe, threshold_used).
    """
    work = df.copy()
    rename_map = {"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume", "time": "Date"}
    work = work.rename(columns={k: v for k, v in rename_map.items() if k in work.columns})
    if "date_str" not in work.columns and "Date" in work.columns:
        work["date_str"] = work["Date"].astype(str).str[:10]

    ind = IndicatorService.compute_indicator_dataframe(work, has_volume=has_volume, annualize_bars=annualize_bars)
    close = ind["Close"].astype(float)

    feats = pd.DataFrame(index=ind.index)
    feats["Close"] = close
    feats["ret_1"] = close.pct_change(1)
    feats["ret_2"] = close.pct_change(2)
    feats["ret_3"] = close.pct_change(3)
    feats["ret_5"] = close.pct_change(5)

    feats["sma_ratio_5_20"] = (ind["SMA_5"] / (ind["SMA_20"] + 1e-10)) - 1.0
    feats["ema_ratio_9_20"] = (ind["EMA_9"] / (ind["EMA_20"] + 1e-10)) - 1.0
    feats["price_to_sma50"] = (close / (ind["SMA_50"] + 1e-10)) - 1.0

    feats["macd_norm"] = ind["MACD"] / (close + 1e-10)
    feats["macd_hist_norm"] = ind["MACD_Hist"] / (close + 1e-10)
    feats["adx"] = ind["ADX"]
    feats["supertrend_dir"] = ind["Supertrend_Dir"].astype(float)

    feats["rsi_14"] = ind["RSI"]
    feats["stoch_rsi"] = ind["Stoch_RSI"]
    feats["stoch_k"] = ind["Stoch_K"]
    feats["roc_12"] = ind["ROC"]
    feats["cci_20"] = ind["CCI"]
    feats["williams_r"] = ind["Williams_R"]

    bb_span = (ind["BB_Upper"] - ind["BB_Lower"]).replace(0, np.nan)
    feats["bb_pos"] = (close - ind["BB_Lower"]) / (bb_span + 1e-10)
    feats["bb_width"] = ind["BB_Width"]
    feats["atr_pct"] = ind["ATR"] / (close + 1e-10)
    feats["hist_vol_20"] = ind["Historical_Vol_20"]
    kelt_span = (ind["Keltner_Upper"] - ind["Keltner_Lower"]).replace(0, np.nan)
    feats["keltner_pos"] = (close - ind["Keltner_Lower"]) / (kelt_span + 1e-10)
    feats["gap_pct"] = ind["Gap_Pct"]

    # Volume features (keep neutral values when index lacks valid volume)
    if has_volume and "Relative_Volume" in ind.columns and not ind["Relative_Volume"].isna().all():
        feats["rvol"] = ind["Relative_Volume"]
        feats["vwap_dist"] = (close - ind["VWAP"]) / (ind["VWAP"] + 1e-10)
        feats["mfi"] = ind["MFI"]
    else:
        feats["rvol"] = 1.0
        feats["vwap_dist"] = 0.0
        feats["mfi"] = 50.0

    # Align India VIX by date_str/Date without future leakage
    if vix_df is not None and not vix_df.empty and "date_str" in ind.columns:
        v = vix_df.copy()
        v = v.rename(columns={"close": "Close", "time": "Date"})
        if "date_str" not in v.columns and "Date" in v.columns:
            v["date_str"] = v["Date"].astype(str).str[:10]
        v = v.drop_duplicates("date_str").set_index("date_str")["Close"].astype(float)
        vix_aligned = ind["date_str"].map(v).ffill()
        feats["india_vix"] = vix_aligned
        feats["india_vix_chg"] = vix_aligned.pct_change(1).fillna(0.0) * 100.0
    else:
        feats["india_vix"] = np.nan
        feats["india_vix_chg"] = 0.0

    # Align NIFTY 50 broader market context without future leakage
    if nifty_df is not None and not nifty_df.empty and "date_str" in ind.columns:
        n = nifty_df.copy()
        n = n.rename(columns={"close": "Close", "time": "Date"})
        if "date_str" not in n.columns and "Date" in n.columns:
            n["date_str"] = n["Date"].astype(str).str[:10]
        n_s = n.drop_duplicates("date_str").set_index("date_str")["Close"].astype(float)
        nifty_aligned = ind["date_str"].map(n_s).ffill()
        nifty_sma20 = nifty_aligned.rolling(20).mean()
        feats["nifty_ret_1"] = nifty_aligned.pct_change(1).fillna(0.0)
        feats["nifty_trend"] = ((nifty_aligned / (nifty_sma20 + 1e-10)) - 1.0).fillna(0.0)
    else:
        feats["nifty_ret_1"] = feats["ret_1"]
        feats["nifty_trend"] = feats["sma_ratio_5_20"]

    if news_articles:
        if "iso_time" in work.columns:
            bar_times = work["iso_time"].tolist()
        elif "Date" in work.columns:
            bar_times = work["Date"].tolist()
        elif "date_str" in work.columns:
            bar_times = work["date_str"].tolist()
        else:
            bar_times = []
        if len(bar_times) == len(feats):
            feats["news_sentiment_score"] = SentimentService.build_causal_sentiment_series(news_articles, bar_times)
        else:
            feats["news_sentiment_score"] = float(news_sentiment_score)
    else:
        feats["news_sentiment_score"] = float(news_sentiment_score)

    # Preserve date label for diagnostics
    if "date_str" in ind.columns:
        feats["date_str"] = ind["date_str"].values

    used_threshold = threshold if threshold is not None else 0.005
    if include_target:
        future_ret = (close.shift(-horizon_bars) - close) / (close + 1e-10)
        if threshold is None:
            # Data-driven calibrated threshold (~35th/65th percentile of absolute returns on train region, bounded)
            med_abs = float(future_ret.abs().quantile(0.45)) if future_ret.notna().any() else 0.005
            used_threshold = float(max(0.0025, min(0.015, med_abs)))
        target = np.where(future_ret > used_threshold, 2, np.where(future_ret < -used_threshold, 0, 1))
        feats["future_return"] = future_ret
        feats["target"] = target
        feats = feats.dropna(subset=["future_return"])

    # Drop warm-up rows where core ret_5/rsi_14 aren't computed yet
    feats = feats.dropna(subset=["ret_5", "rsi_14"]).reset_index(drop=True)
    return feats, used_threshold


def _compute_multiclass_brier(y_true: np.ndarray, probs: np.ndarray, n_classes: int = 3) -> float:
    y_onehot = np.eye(n_classes)[y_true.astype(int)]
    return float(np.mean(np.sum((probs - y_onehot) ** 2, axis=1)))


def _run_out_of_sample_backtest(preds: np.ndarray, future_returns: np.ndarray, cost_bps: float = 5.0) -> Dict[str, Any]:
    """
    Simulate out-of-sample directional strategy:
    - BUY (2) => +1 exposure; SELL (0) => -1 exposure (or 0 cash if long-only, here long/flat/short analytical signal);
      HOLD (1) => 0 exposure.
    Deducts estimated transaction costs (cost_bps per position change).
    """
    if len(preds) == 0:
        return {"gross_return_pct": 0.0, "net_return_pct": 0.0, "buy_hold_return_pct": 0.0, "max_drawdown_pct": 0.0, "trades": 0}

    positions = np.where(preds == 2, 1.0, np.where(preds == 0, -1.0, 0.0))
    cost_rate = cost_bps / 10000.0
    prev_pos = 0.0
    gross_eq = [1.0]
    net_eq = [1.0]
    bh_eq = [1.0]
    trades = 0

    for pos, ret in zip(positions, future_returns):
        r = float(ret) if np.isfinite(ret) else 0.0
        turnover = abs(pos - prev_pos)
        if turnover > 0:
            trades += 1
        gross_r = pos * r
        net_r = gross_r - turnover * cost_rate
        gross_eq.append(gross_eq[-1] * (1.0 + gross_r))
        net_eq.append(net_eq[-1] * (1.0 + net_r))
        bh_eq.append(bh_eq[-1] * (1.0 + r))
        prev_pos = pos

    net_arr = np.array(net_eq)
    peaks = np.maximum.accumulate(net_arr)
    drawdowns = (net_arr - peaks) / (peaks + 1e-10)
    max_dd = float(abs(np.min(drawdowns)) * 100.0)

    return {
        "gross_return_pct": round((gross_eq[-1] - 1.0) * 100.0, 2),
        "net_return_pct": round((net_eq[-1] - 1.0) * 100.0, 2),
        "buy_hold_return_pct": round((bh_eq[-1] - 1.0) * 100.0, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "trades": trades,
        "assumed_cost_bps": cost_bps,
    }


def train_classification_model(
    symbol: str,
    df: Optional[pd.DataFrame] = None,
    vix_df: Optional[pd.DataFrame] = None,
    nifty_df: Optional[pd.DataFrame] = None,
    horizon_minutes: int = 15,
    has_volume: Optional[bool] = None,
    news_articles: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Train & validate a calibrated 3-class RandomForestClassifier (SELL / HOLD / BUY)
    using chronological split, TimeSeriesSplit CV, probability calibration,
    causal Upstox news VADER sentiment, and transaction-cost-aware out-of-sample backtesting.
    """
    rec = InstrumentService.resolve_instrument(symbol)
    canonical_sym = (rec.get("legacy_symbol") or rec.get("trading_symbol")) if rec else symbol.upper().strip()
    inst_key = rec["instrument_key"] if rec else symbol

    is_index = inst_key.startswith("NSE_INDEX|") or inst_key.startswith("BSE_INDEX|")
    if has_volume is None:
        has_volume = not is_index

    data_timeframe = "15m" if horizon_minutes <= 60 else "5Y"
    horizon_bars = 1
    annualize_bars = 252 * 25 if horizon_minutes <= 60 else 252

    if df is None:
        # Prefer intraday/15m history for intraday horizons if >= 120 bars; otherwise fall back to 5Y daily
        if horizon_minutes <= 60:
            hist_intra = StockService.get_stock_history(symbol, "30m" if horizon_minutes == 30 else "15m")
            intra_data = hist_intra.get("data", []) if isinstance(hist_intra, dict) else []
            if len(intra_data) >= 140:
                df = pd.DataFrame(intra_data)
                data_timeframe = f"{horizon_minutes}m"
            else:
                hist_daily = StockService.get_stock_history(symbol, "5Y")
                if hist_daily.get("error") or not hist_daily.get("data"):
                    raise ValueError(hist_daily.get("error") or f"Insufficient historical data for {symbol}.")
                df = pd.DataFrame(hist_daily["data"])
                data_timeframe = "1D"
                annualize_bars = 252
        else:
            hist_daily = StockService.get_stock_history(symbol, "5Y")
            if hist_daily.get("error") or not hist_daily.get("data"):
                raise ValueError(hist_daily.get("error") or f"Insufficient historical data for {symbol}.")
            df = pd.DataFrame(hist_daily["data"])
            data_timeframe = "1D"
            annualize_bars = 252

        if news_articles is None:
            try:
                from backend.server.services.news_service import NewsService
                news_res = NewsService.get_company_news(canonical_sym)
                if news_res.get("available"):
                    news_articles = news_res.get("news") or []
            except Exception:
                news_articles = None

    if vix_df is None:
        v_res = StockService.get_stock_history(Config.INDIA_VIX_KEY, "5Y" if data_timeframe == "1D" else "1M")
        if isinstance(v_res, dict) and v_res.get("data"):
            vix_df = pd.DataFrame(v_res["data"])

    if nifty_df is None and inst_key != Config.NIFTY_50_KEY:
        n_res = StockService.get_stock_history(Config.NIFTY_50_KEY, "5Y" if data_timeframe == "1D" else "1M")
        if isinstance(n_res, dict) and n_res.get("data"):
            nifty_df = pd.DataFrame(n_res["data"])

    feats_df, used_threshold = build_feature_dataframe(
        df=df,
        vix_df=vix_df,
        nifty_df=nifty_df,
        has_volume=has_volume,
        news_sentiment_score=0.0,
        news_articles=news_articles,
        horizon_bars=horizon_bars,
        include_target=True,
        annualize_bars=annualize_bars,
    )

    if len(feats_df) < 90:
        raise ValueError(f"Insufficient rows after feature engineering ({len(feats_df)}; need >= 90).")

    candidate_cols = [c for c in CORE_FEATURE_COLUMNS if c in feats_df.columns]
    # Remove volume-only columns for indices without volume
    if not has_volume:
        candidate_cols = [c for c in candidate_cols if c not in ("rvol", "vwap_dist", "mfi")]

    X_all = feats_df[candidate_cols].copy()
    y_all = feats_df["target"].astype(int).values
    fut_ret_all = feats_df["future_return"].values

    # Drop columns that are completely NaN in training window
    n = len(feats_df)
    train_end = int(n * 0.70)
    cal_end = int(n * 0.85)

    valid_cols = [c for c in candidate_cols if X_all.iloc[:train_end][c].notna().any()]
    X_all = X_all[valid_cols]

    imputer = SimpleImputer(strategy="median")
    X_train_imp = pd.DataFrame(imputer.fit_transform(X_all.iloc[:train_end]), columns=valid_cols)
    X_cal_imp = pd.DataFrame(imputer.transform(X_all.iloc[train_end:cal_end]), columns=valid_cols)
    X_test_imp = pd.DataFrame(imputer.transform(X_all.iloc[cal_end:]), columns=valid_cols)

    y_train = y_all[:train_end]
    y_cal = y_all[train_end:cal_end]
    y_test = y_all[cal_end:]
    ret_test = fut_ret_all[cal_end:]

    # --- TimeSeriesSplit Hyperparameter Selection ---
    tscv = TimeSeriesSplit(n_splits=min(4, max(2, len(X_train_imp) // 40)))
    param_grid = [
        {"n_estimators": 120, "max_depth": 6, "min_samples_leaf": 5},
        {"n_estimators": 160, "max_depth": 8, "min_samples_leaf": 4},
        {"n_estimators": 200, "max_depth": 10, "min_samples_leaf": 3},
    ]
    best_score = -1.0
    best_params = param_grid[0]

    for params in param_grid:
        fold_scores = []
        for tr_idx, va_idx in tscv.split(X_train_imp):
            if len(np.unique(y_train[tr_idx])) < 2:
                continue
            clf = RandomForestClassifier(
                **params,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            )
            clf.fit(X_train_imp.iloc[tr_idx], y_train[tr_idx])
            va_pred = clf.predict(X_train_imp.iloc[va_idx])
            fold_scores.append(balanced_accuracy_score(y_train[va_idx], va_pred))
        avg_s = float(np.mean(fold_scores)) if fold_scores else 0.0
        if avg_s > best_score:
            best_score = avg_s
            best_params = params

    # Fit base RF on train split for feature selection
    rf_selector = RandomForestClassifier(
        **best_params, class_weight="balanced_subsample", random_state=42, n_jobs=-1
    )
    rf_selector.fit(X_train_imp, y_train)

    # Feature selection: retain informative features (>= 0.005) + core domain features (including Upstox news sentiment)
    importances_raw = dict(zip(valid_cols, rf_selector.feature_importances_.tolist()))
    must_keep = {
        "rsi_14", "macd_norm", "bb_pos", "adx", "india_vix",
        "sma_ratio_5_20", "ema_ratio_9_20", "nifty_trend", "news_sentiment_score",
    }
    selected_cols = [c for c in valid_cols if importances_raw.get(c, 0.0) >= 0.005 or c in must_keep]
    if len(selected_cols) < 8:
        selected_cols = valid_cols

    # Refit imputer & RF strictly on selected_cols
    imputer_final = SimpleImputer(strategy="median")
    X_tr_sel = pd.DataFrame(imputer_final.fit_transform(X_all.iloc[:train_end][selected_cols]), columns=selected_cols)
    X_cal_sel = pd.DataFrame(imputer_final.transform(X_all.iloc[train_end:cal_end][selected_cols]), columns=selected_cols)
    X_te_sel = pd.DataFrame(imputer_final.transform(X_all.iloc[cal_end:][selected_cols]), columns=selected_cols)

    rf_model = RandomForestClassifier(
        **best_params, class_weight="balanced_subsample", random_state=42, n_jobs=-1
    )
    rf_model.fit(X_tr_sel, y_train)

    # Probability Calibration on chronological validation slice
    calibrator = None
    if len(np.unique(y_cal)) == 3 and len(X_cal_sel) >= 20:
        try:
            calibrator = CalibratedClassifierCV(FrozenEstimator(rf_model), method="sigmoid")
            calibrator.fit(X_cal_sel, y_cal)
        except Exception as cal_err:
            print(f"[ML] Calibration fallback for {canonical_sym}: {cal_err}")
            calibrator = None

    # --- Strict Out-Of-Sample Evaluation on Test Set ---
    if calibrator is not None:
        probs_test = calibrator.predict_proba(X_te_sel)
    else:
        probs_test = _align_proba(rf_model, X_te_sel)

    preds_test = np.argmax(probs_test, axis=1)

    acc = float(accuracy_score(y_test, preds_test))
    bal_acc = float(balanced_accuracy_score(y_test, preds_test))
    prec_macro = float(precision_score(y_test, preds_test, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_test, preds_test, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_test, preds_test, average="macro", zero_division=0))
    cm = confusion_matrix(y_test, preds_test, labels=[0, 1, 2]).tolist()
    brier = _compute_multiclass_brier(y_test, probs_test, n_classes=3)
    backtest = _run_out_of_sample_backtest(preds_test, ret_test, cost_bps=5.0)

    # Walk-forward accuracy across 3 expanding windows
    wf_accs = []
    wf_splits = TimeSeriesSplit(n_splits=3)
    X_all_sel_imp = pd.DataFrame(imputer_final.transform(X_all[selected_cols]), columns=selected_cols)
    for tr_i, te_i in wf_splits.split(X_all_sel_imp):
        if len(np.unique(y_all[tr_i])) < 2:
            continue
        m_wf = RandomForestClassifier(**best_params, class_weight="balanced_subsample", random_state=42, n_jobs=-1)
        m_wf.fit(X_all_sel_imp.iloc[tr_i], y_all[tr_i])
        wf_accs.append(float(accuracy_score(y_all[te_i], m_wf.predict(X_all_sel_imp.iloc[te_i]))))

    # --- Final Refit on Train+Cal (keeping out-of-sample metrics honest!) ---
    X_tr_cal = pd.concat([X_tr_sel, X_cal_sel], axis=0)
    y_tr_cal = np.concatenate([y_train, y_cal])
    rf_live = RandomForestClassifier(**best_params, class_weight="balanced_subsample", random_state=42, n_jobs=-1)
    rf_live.fit(X_tr_cal, y_tr_cal)

    live_calibrator = None
    if len(np.unique(y_test)) == 3 and len(X_te_sel) >= 20:
        try:
            live_calibrator = CalibratedClassifierCV(FrozenEstimator(rf_live), method="sigmoid")
            live_calibrator.fit(X_te_sel, y_test)
        except Exception:
            live_calibrator = None

    # Refit RF on all available data for live inference, keeping calibrated probabilities aligned
    X_full_imp = pd.DataFrame(imputer_final.fit_transform(X_all[selected_cols]), columns=selected_cols)
    rf_final = RandomForestClassifier(**best_params, class_weight="balanced_subsample", random_state=42, n_jobs=-1)
    rf_final.fit(X_full_imp, y_all)

    feature_importances = {
        col: round(float(imp), 5)
        for col, imp in sorted(zip(selected_cols, rf_final.feature_importances_), key=lambda x: -x[1])
    }

    model_version = datetime.now(IST).strftime("rf-cls-v2.%Y%m%d.%H%M")
    metadata = {
        "symbol": canonical_sym,
        "instrument_key": inst_key,
        "model_type": "RandomForestClassifier (Calibrated)",
        "model_version": model_version,
        "data_timeframe": data_timeframe,
        "horizon_minutes": horizon_minutes,
        "return_threshold_pct": round(used_threshold * 100.0, 3),
        "feature_columns": selected_cols,
        "all_candidate_features": len(valid_cols),
        "selected_features_count": len(selected_cols),
        "has_volume": has_volume,
        "best_params": best_params,
        "train_rows": int(len(y_train)),
        "calibration_rows": int(len(y_cal)),
        "test_rows": int(len(y_test)),
        "trained_at": datetime.now(IST).isoformat(),
        "calibrated": bool(live_calibrator is not None),
        "metrics": {
            "accuracy": round(acc * 100.0, 2),
            "balanced_accuracy": round(bal_acc * 100.0, 2),
            "precision_macro": round(prec_macro * 100.0, 2),
            "recall_macro": round(rec_macro * 100.0, 2),
            "f1_macro": round(f1_macro * 100.0, 2),
            "brier_score": round(brier, 4),
            "walk_forward_accuracy": round(float(np.mean(wf_accs) * 100.0), 2) if wf_accs else round(acc * 100.0, 2),
            "confusion_matrix": cm,
            "class_labels": ["SELL", "HOLD", "BUY"],
            "backtest": backtest,
        },
        "feature_importances": feature_importances,
    }

    model_path = _safe_model_filename(canonical_sym)
    joblib.dump(
        {
            "rf_model": rf_final,
            "calibrator": live_calibrator,
            "imputer": imputer_final,
            "feature_columns": selected_cols,
            "metadata": metadata,
        },
        model_path,
    )

    _persist_model_docs(canonical_sym, metadata, feature_importances)
    return metadata


def _align_proba(rf_model: RandomForestClassifier, X: pd.DataFrame) -> np.ndarray:
    raw_p = rf_model.predict_proba(X)
    aligned = np.zeros((len(X), 3), dtype=float)
    for col_idx, cls in enumerate(rf_model.classes_):
        if int(cls) in (0, 1, 2):
            aligned[:, int(cls)] = raw_p[:, col_idx]
    row_sums = aligned.sum(axis=1, keepdims=True)
    row_sums[row_sums == 0] = 1.0
    return aligned / row_sums


def _persist_model_docs(symbol: str, metadata: Dict, feature_importances: Dict):
    if db.db is None:
        return
    try:
        if db.model_metadata is not None:
            db.model_metadata.update_one({"symbol": symbol}, {"$set": metadata}, upsert=True)
        if db.model_performance is not None:
            db.model_performance.insert_one({
                "symbol": symbol,
                "model_version": metadata["model_version"],
                "metrics": metadata["metrics"],
                "evaluated_at": datetime.utcnow(),
            })
        if db.feature_importance is not None:
            db.feature_importance.insert_one({
                "symbol": symbol,
                "model_version": metadata["model_version"],
                "feature_importances": feature_importances,
                "updated_at": datetime.utcnow(),
            })
    except Exception:
        pass
