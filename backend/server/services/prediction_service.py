import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import joblib
import numpy as np
import pandas as pd
from backend.server.database.mongodb import db
from backend.server.ml.train_model import (
    _align_proba,
    _safe_model_filename,
    build_feature_dataframe,
    train_classification_model,
)
from backend.server.services.explainability_service import ExplainabilityService
from backend.server.services.india_vix_service import IndiaVixService
from backend.server.services.indicator_service import IndicatorService
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.news_service import NewsService
from backend.server.services.prediction_scheduler import PredictionScheduler
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))


def _round_probabilities_to_100(p_sell: float, p_hold: float, p_buy: float) -> Dict[str, float]:
    """Convert raw probabilities [0..1] to rounded percentages summing strictly to 100.0."""
    raw = np.array([max(0.0, float(p_buy)), max(0.0, float(p_sell)), max(0.0, float(p_hold))])
    s = raw.sum()
    if s <= 0:
        return {"buy": 33.3, "sell": 33.3, "hold": 33.4}
    pcts = np.round((raw / s) * 100.0, 1)
    diff = round(100.0 - float(pcts.sum()), 1)
    max_idx = int(np.argmax(pcts))
    pcts[max_idx] = round(float(pcts[max_idx]) + diff, 1)
    return {"buy": float(pcts[0]), "sell": float(pcts[1]), "hold": float(pcts[2])}


class PredictionService:
    """
    Live ML Inference Engine (strictly separated from full model retraining).
    Generates calibrated BUY / SELL / HOLD probabilities + SHAP explainability
    for ANY selected stock or index supported by Upstox.
    """

    _cache: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def invalidate_cache(cls, symbol: Optional[str] = None):
        if symbol:
            cls._cache.pop(symbol.upper().strip(), None)
        else:
            cls._cache.clear()

    @classmethod
    def get_prediction(
        cls,
        symbol: str,
        force_refresh: bool = False,
        horizon_minutes: Optional[int] = None,
    ) -> Dict[str, Any]:
        rec = InstrumentService.resolve_instrument(symbol)
        if not rec:
            return {
                "error": f"Symbol '{symbol}' could not be resolved in the Upstox instrument master.",
                "symbol": symbol,
                "data_status": "DATA UNAVAILABLE",
            }

        canonical_sym = rec.get("legacy_symbol") or rec.get("trading_symbol") or symbol.upper().strip()
        inst_key = rec["instrument_key"]
        horizon = horizon_minutes or PredictionScheduler.get_status().get("horizon_minutes", Config.ML_PREDICTION_HORIZON_MINUTES)

        PredictionScheduler.set_active_symbol(canonical_sym)

        auth = UpstoxAuthService.get_status()
        if not auth.get("authenticated"):
            return {
                "error": auth.get("error") or "Upstox credentials are not configured or expired.",
                "symbol": canonical_sym,
                "trading_symbol": rec.get("trading_symbol"),
                "name": rec.get("name"),
                "instrument_key": inst_key,
                "data_status": auth.get("status", "API_DISCONNECTED"),
                "provider": "Upstox",
            }

        # Check short inference cache unless force_refresh requested
        if not force_refresh and canonical_sym in cls._cache:
            entry = cls._cache[canonical_sym]
            age = (datetime.now(IST) - entry["ts"]).total_seconds()
            if age < 300:
                return entry["payload"]

        # 1. Fetch latest live quote
        profile = StockService.get_stock_profile(canonical_sym)
        if "error" in profile or not profile.get("live_price"):
            return {
                "error": profile.get("error") or f"Live market quote unavailable for {canonical_sym}.",
                "symbol": canonical_sym,
                "instrument_key": inst_key,
                "data_status": profile.get("data_status", "DATA UNAVAILABLE"),
                "provider": "Upstox",
            }

        current_price = float(profile["live_price"])
        is_index = inst_key.startswith("NSE_INDEX|") or inst_key.startswith("BSE_INDEX|")
        has_volume = not is_index

        # 2. Fetch historical/intraday candles for feature calculation
        tf_choice = "15m" if horizon <= 60 else "1Y"
        hist_res = StockService.get_stock_history(canonical_sym, tf_choice)
        candles = hist_res.get("data", []) if isinstance(hist_res, dict) else []
        if len(candles) < 60:
            # Fallback to 1Y daily candles if intraday history is sparse (e.g. weekend/holiday)
            hist_res = StockService.get_stock_history(canonical_sym, "1Y")
            candles = hist_res.get("data", []) if isinstance(hist_res, dict) else []
            tf_choice = "1Y"

        if len(candles) < 55:
            return {
                "error": f"Insufficient historical candles ({len(candles)}) for {canonical_sym}. Need >= 55 bars.",
                "symbol": canonical_sym,
                "instrument_key": inst_key,
                "data_status": "DATA UNAVAILABLE",
                "provider": "Upstox",
            }

        df = pd.DataFrame(candles)

        # 3. Load or train calibrated classification model for THIS symbol
        model_path = _safe_model_filename(canonical_sym)
        need_train = not os.path.exists(model_path)
        bundle = None
        if not need_train:
            try:
                bundle = joblib.load(model_path)
                if "news_sentiment_score" not in (bundle.get("feature_columns") or []):
                    need_train = True
            except Exception:
                need_train = True

        if need_train:
            try:
                train_classification_model(canonical_sym, horizon_minutes=horizon, has_volume=has_volume)
                bundle = joblib.load(model_path)
            except Exception as exc:
                return {
                    "error": f"Model training failed for {canonical_sym}: {str(exc)[:220]}",
                    "symbol": canonical_sym,
                    "instrument_key": inst_key,
                    "data_status": profile.get("data_status", "DATA UNAVAILABLE"),
                }

        rf_model = bundle["rf_model"]
        calibrator = bundle.get("calibrator")
        imputer = bundle["imputer"]
        feature_cols = bundle["feature_columns"]
        metadata = bundle["metadata"]

        # 4. Fetch India VIX, NIFTY 50, and live Upstox News Sentiment
        vix_data = IndiaVixService.get_vix_data()
        vix_hist = StockService.get_stock_history(Config.INDIA_VIX_KEY, "3M").get("data", [])
        vix_df = pd.DataFrame(vix_hist) if vix_hist else None

        nifty_profile = StockService.get_stock_profile(Config.NIFTY_50_KEY)
        nifty_hist = StockService.get_stock_history(Config.NIFTY_50_KEY, "3M").get("data", [])
        nifty_df = pd.DataFrame(nifty_hist) if nifty_hist else None

        news_res = NewsService.get_company_news(canonical_sym, force_refresh=force_refresh)
        news_summary = news_res.get("sentiment_summary", {}) if isinstance(news_res, dict) else {}
        news_articles = (news_res.get("news") or []) if news_res.get("available") else []
        news_score = float(news_summary.get("sentiment_score", 0.0) or 0.0) if news_res.get("available") else 0.0

        # 5. Technical indicator snapshot (for Explainable AI & summary)
        ind_summary = IndicatorService.calculate_indicators(canonical_sym, history_data=candles, timeframe=tf_choice)
        if "error" in ind_summary:
            ind_summary = {"indicators": {}, "levels": {}, "price_action": {}, "signal": {}}

        # 6. Build exact ML feature vector (strictly causal)
        annualize = 252 * 25 if tf_choice == "15m" else 252
        feats_df, _ = build_feature_dataframe(
            df=df,
            vix_df=vix_df,
            nifty_df=nifty_df,
            has_volume=has_volume,
            news_sentiment_score=news_score,
            news_articles=news_articles or None,
            include_target=False,
            annualize_bars=annualize,
        )
        if feats_df.empty:
            return {"error": f"Feature calculation produced no valid rows for {canonical_sym}."}

        feats_df.loc[feats_df.index[-1], "news_sentiment_score"] = news_score

        latest_raw = feats_df.iloc[[-1]].copy()
        for col in feature_cols:
            if col not in latest_raw.columns:
                latest_raw[col] = np.nan
        X_latest = pd.DataFrame(imputer.transform(latest_raw[feature_cols]), columns=feature_cols)

        # 7. Run inference -> Calibrated BUY / SELL / HOLD probabilities
        if calibrator is not None:
            try:
                probs = calibrator.predict_proba(X_latest)[0]
                if len(probs) != 3:
                    probs = _align_proba(rf_model, X_latest)[0]
            except Exception:
                probs = _align_proba(rf_model, X_latest)[0]
        else:
            probs = _align_proba(rf_model, X_latest)[0]

        p_sell, p_hold, p_buy = float(probs[0]), float(probs[1]), float(probs[2])
        prob_pcts = _round_probabilities_to_100(p_sell, p_hold, p_buy)

        # Decision rule: require sufficient margin & confidence to issue BUY/SELL, else HOLD / WAIT
        top_action = "BUY" if p_buy >= p_sell and p_buy >= p_hold else ("SELL" if p_sell >= p_buy and p_sell >= p_hold else "HOLD")
        top_prob = max(p_buy, p_sell, p_hold)
        second_prob = sorted([p_buy, p_sell, p_hold])[1]
        if top_action in ("BUY", "SELL") and (top_prob < 0.42 or (top_prob - second_prob) < 0.04):
            prediction_label = "HOLD"
            display_label = "HOLD / WAIT"
        else:
            prediction_label = top_action
            display_label = "HOLD / WAIT" if top_action == "HOLD" else top_action

        pred_class_idx = 2 if prediction_label == "BUY" else (0 if prediction_label == "SELL" else 1)

        # 8. Explainable AI (SHAP TreeExplainer)
        raw_ctx = {
            "close_price": current_price,
            "has_volume": has_volume,
            "indicators": ind_summary.get("indicators", {}),
            "price_action": ind_summary.get("price_action", {}),
            "levels": ind_summary.get("levels", {}),
            "india_vix": vix_data,
            "news_sentiment": {**news_summary, "available": news_res.get("available", False), "status": news_res.get("status")},
            "broader_market": {
                "symbol": "NIFTY 50",
                "price": nifty_profile.get("live_price"),
                "change_percent": nifty_profile.get("price_change_percent"),
            },
        }
        explanation = ExplainabilityService.explain_prediction(rf_model, X_latest, pred_class_idx, raw_ctx)

        # 9. Human-readable top reasons from SHAP
        reasons = [
            f"{f['factor']} ({f['current_value']}, {f['signal']}) — {f['impact'].lower()} {prediction_label} ({f['contribution_percent']}% SHAP share)."
            for f in explanation["top_supporting_factors"][:3]
        ]
        if not reasons:
            reasons = ["Model probabilities reflect balanced technical, volatility, and macro signals."]

        now_ist = datetime.now(IST)
        sched_status = PredictionScheduler.get_status()
        next_pred_at = sched_status.get("next_prediction_at") or (now_ist + timedelta(minutes=sched_status["interval_minutes"])).isoformat()

        # 10. Persist prediction to MongoDB (permitted history)
        history_doc = {
            "symbol": canonical_sym,
            "trading_symbol": rec.get("trading_symbol"),
            "instrument_key": inst_key,
            "timestamp": now_ist.isoformat(),
            "created_at": datetime.utcnow(),
            "current_price": round(current_price, 2),
            "prediction": prediction_label,
            "probabilities": prob_pcts,
            "confidence_score": prob_pcts[prediction_label.lower()],
            "horizon_minutes": horizon,
            "model_version": metadata.get("model_version"),
            "data_status": profile.get("data_status", "LIVE"),
        }
        if db.db is not None:
            try:
                if db.predictions is not None:
                    db.predictions.insert_one(dict(history_doc))
                if db.predictions_log is not None:
                    db.predictions_log.insert_one(dict(history_doc))
            except Exception:
                pass

        history_logs = cls.get_prediction_history(canonical_sym, limit=15)

        payload = {
            "symbol": canonical_sym,
            "trading_symbol": rec.get("trading_symbol"),
            "name": rec.get("name"),
            "instrument_key": inst_key,
            "exchange": rec.get("exchange"),
            "sector": rec.get("sector"),
            "current_price": round(current_price, 2),
            "price_change": profile.get("price_change"),
            "price_change_percent": profile.get("price_change_percent"),
            "prediction": prediction_label,
            "display_prediction": display_label,
            "trend": prediction_label,  # legacy key compatibility
            "probabilities": {
                "BUY": prob_pcts["buy"],
                "SELL": prob_pcts["sell"],
                "HOLD": prob_pcts["hold"],
            },
            "confidence_score": prob_pcts[prediction_label.lower()],
            "confidence_note": "Model class probability (calibrated); separate from out-of-sample historical accuracy shown in Validation Metrics.",
            "prediction_horizon_minutes": horizon,
            "model": "Random Forest",
            "model_version": metadata.get("model_version"),
            "trained_at": metadata.get("trained_at"),
            "data_status": profile.get("data_status", "LIVE"),
            "provider": "Upstox",
            "exchange_timestamp": profile.get("exchange_timestamp"),
            "last_prediction_at": now_ist.isoformat(),
            "next_prediction_at": next_pred_at,
            "scheduler": sched_status,
            "reasons": reasons,
            "explanation": explanation,
            "technical_summary": ind_summary.get("indicators", {}),
            "levels": ind_summary.get("levels", {}),
            "price_action": ind_summary.get("price_action", {}),
            "india_vix": vix_data,
            "news_sentiment": {
                **news_summary,
                "provider": news_res.get("provider", "Upstox"),
                "available": news_res.get("available", False),
                "status": news_res.get("status"),
                "error": news_res.get("error"),
                "last_updated": news_res.get("last_updated"),
                "articles": (news_res.get("news") or [])[:5],
            },
            "broader_market": raw_ctx["broader_market"],
            "metrics": metadata.get("metrics", {}),
            "feature_importances": metadata.get("feature_importances", {}),
            "logs": history_logs,
            "disclaimer": "Analytical ML signal only — not investment advice or a guaranteed outcome.",
        }

        cls._cache[canonical_sym] = {"ts": now_ist, "payload": payload}
        return payload

    @staticmethod
    def get_prediction_history(symbol: Optional[str] = None, limit: int = 20) -> list:
        if db.db is None or db.predictions is None:
            return []
        try:
            q = {"symbol": symbol.upper().strip()} if symbol else {}
            cursor = db.predictions.find(q, {"_id": 0}).sort("created_at", -1).limit(limit)
            out = []
            for doc in cursor:
                doc.pop("created_at", None)
                out.append(doc)
            return out
        except Exception:
            return []

    @staticmethod
    def get_model_performance(symbol: str) -> Dict[str, Any]:
        rec = InstrumentService.resolve_instrument(symbol)
        canonical_sym = (rec.get("legacy_symbol") or rec.get("trading_symbol")) if rec else symbol.upper().strip()
        model_path = _safe_model_filename(canonical_sym)
        if os.path.exists(model_path):
            bundle = joblib.load(model_path)
            meta = bundle.get("metadata", {})
            return {
                "symbol": canonical_sym,
                "model_version": meta.get("model_version"),
                "trained_at": meta.get("trained_at"),
                "metrics": meta.get("metrics", {}),
                "feature_importances": meta.get("feature_importances", {}),
                "return_threshold_pct": meta.get("return_threshold_pct"),
            }
        return {"symbol": canonical_sym, "error": f"No trained model found for {canonical_sym}."}
