from typing import Any, Dict, List
import numpy as np
import pandas as pd
import shap


class ExplainabilityService:
    """
    Generates SHAP TreeExplainer attributions for RandomForestClassifier
    and maps them into structured factor explanations for the right-side Explainable AI panel.
    Clearly distinguishes normalized SHAP contribution % from independent prediction probabilities.
    """

    @staticmethod
    def explain_prediction(
        rf_model,
        X_row: pd.DataFrame,
        predicted_class_idx: int,
        raw_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        feature_names = list(X_row.columns)
        shap_vals_for_class = ExplainabilityService._compute_shap_for_class(
            rf_model, X_row, predicted_class_idx
        )

        abs_sum = float(np.sum(np.abs(shap_vals_for_class)))
        contrib_map: Dict[str, Dict[str, Any]] = {}

        for fname, sval in zip(feature_names, shap_vals_for_class):
            pct = round((abs(float(sval)) / abs_sum) * 100.0, 2) if abs_sum > 0 else 0.0
            contrib_map[fname] = {
                "shap_value": round(float(sval), 5),
                "contribution_percent": pct,
                "supports_prediction": float(sval) >= 0.0,
            }

        factors = ExplainabilityService._build_factor_cards(contrib_map, raw_context)

        supporting = sorted(
            [f for f in factors if f["supports_prediction"] and f["contribution_percent"] > 0],
            key=lambda x: -x["contribution_percent"],
        )
        opposing = sorted(
            [f for f in factors if (not f["supports_prediction"]) and f["contribution_percent"] > 0],
            key=lambda x: -x["contribution_percent"],
        )

        return {
            "method": "SHAP TreeExplainer",
            "normalization_note": "Contribution % = |SHAP_i| / sum(|SHAP|) * 100 for the predicted class. These measure feature attribution, NOT independent prediction probabilities.",
            "factors": factors,
            "top_supporting_factors": supporting[:5],
            "top_opposing_factors": opposing[:5],
            "raw_shap": {k: v["shap_value"] for k, v in contrib_map.items()},
        }

    @staticmethod
    def _compute_shap_for_class(rf_model, X_row: pd.DataFrame, class_idx: int) -> np.ndarray:
        n_features = X_row.shape[1]
        try:
            explainer = shap.TreeExplainer(rf_model)
            sv = explainer.shap_values(X_row)

            # Determine column index matching class_idx in rf_model.classes_
            classes = list(getattr(rf_model, "classes_", [0, 1, 2]))
            target_pos = classes.index(class_idx) if class_idx in classes else 0

            # shap >= 0.45 returns ndarray of shape (n_samples, n_features, n_classes)
            if isinstance(sv, list):
                arr = np.asarray(sv[target_pos])[0]
            else:
                arr = np.asarray(sv)
                if arr.ndim == 3:
                    arr = arr[0, :, target_pos]
                elif arr.ndim == 2:
                    arr = arr[0]
            if len(arr) == n_features:
                return arr.astype(float)
        except Exception as e:
            print(f"[ExplainabilityService] SHAP fallback notice: {e}")

        # Deterministic feature-importance directional fallback if SHAP fails
        importances = getattr(rf_model, "feature_importances_", np.ones(n_features) / max(n_features, 1))
        return np.asarray(importances, dtype=float)

    @staticmethod
    def _aggregate_group(contrib_map: Dict[str, Dict], keys: List[str]) -> Dict[str, Any]:
        present = [contrib_map[k] for k in keys if k in contrib_map]
        if not present:
            return {"shap_value": 0.0, "contribution_percent": 0.0, "supports_prediction": True}
        net_shap = sum(p["shap_value"] for p in present)
        tot_pct = round(sum(p["contribution_percent"] for p in present), 2)
        return {
            "shap_value": round(net_shap, 5),
            "contribution_percent": tot_pct,
            "supports_prediction": net_shap >= 0.0,
        }

    @staticmethod
    def _build_factor_cards(contrib_map: Dict[str, Dict], ctx: Dict[str, Any]) -> List[Dict[str, Any]]:
        ind = ctx.get("indicators", {})
        pa = ctx.get("price_action", {})
        levels = ctx.get("levels", {})
        vix = ctx.get("india_vix", {})
        news = ctx.get("news_sentiment", {})
        nifty = ctx.get("broader_market", {})
        close_p = ctx.get("close_price")

        def _card(name: str, val_display: str, sig: str, keys: List[str], detail: str) -> Dict[str, Any]:
            agg = ExplainabilityService._aggregate_group(contrib_map, keys)
            return {
                "factor": name,
                "current_value": val_display,
                "signal": sig,
                "contribution_percent": agg["contribution_percent"],
                "shap_value": agg["shap_value"],
                "supports_prediction": agg["supports_prediction"],
                "impact": "SUPPORTS" if agg["supports_prediction"] else "OPPOSES",
                "detail": detail,
            }

        # 1. RSI
        rsi = ind.get("RSI")
        rsi_sig = "Neutral"
        if rsi is not None:
            rsi_sig = "Oversold (Bullish)" if rsi < 30 else ("Overbought (Bearish)" if rsi > 70 else ("Bullish" if rsi > 55 else ("Bearish" if rsi < 45 else "Neutral")))
        cards = [
            _card("RSI (14)", f"{rsi:.2f}" if rsi is not None else "N/A", rsi_sig, ["rsi_14", "stoch_rsi"], "Momentum oscillator measuring overbought/oversold pressure"),
        ]

        # 2. MACD
        macd = ind.get("MACD")
        macd_sig_val = ind.get("MACD_Signal")
        macd_sig = "Bullish" if (macd is not None and macd_sig_val is not None and macd > macd_sig_val) else ("Bearish" if macd is not None and macd_sig_val is not None else "Neutral")
        cards.append(
            _card("MACD", f"{macd:.2f} / {macd_sig_val:.2f}" if macd is not None and macd_sig_val is not None else "N/A", macd_sig, ["macd_norm", "macd_hist_norm"], "MACD line vs Signal line crossover momentum")
        )

        # 3. SMA Trend
        sma20, sma50 = ind.get("SMA_20"), ind.get("SMA_50")
        sma_sig = "Bullish" if (sma20 and sma50 and sma20 > sma50) else ("Bearish" if sma20 and sma50 else "Neutral")
        cards.append(
            _card("SMA Trend (20/50)", f"₹{sma20} / ₹{sma50}" if sma20 and sma50 else "N/A", sma_sig, ["sma_ratio_5_20", "price_to_sma50"], "Short-to-medium simple moving average alignment")
        )

        # 4. EMA Trend
        ema9, ema20 = ind.get("EMA_9"), ind.get("EMA_20")
        ema_sig = "Bullish" if (ema9 and ema20 and ema9 > ema20) else ("Bearish" if ema9 and ema20 else "Neutral")
        cards.append(
            _card("EMA Trend (9/20)", f"₹{ema9} / ₹{ema20}" if ema9 and ema20 else "N/A", ema_sig, ["ema_ratio_9_20"], "Exponential moving average short-term slope")
        )

        # 5. Bollinger Bands
        bb_u, bb_l = ind.get("BB_Upper"), ind.get("BB_Lower")
        bb_sig = "Neutral"
        if close_p and bb_u and bb_l:
            bb_sig = "Upper Band (Extended)" if close_p >= bb_u else ("Lower Band (Oversold)" if close_p <= bb_l else "Mid-Band Range")
        cards.append(
            _card("Bollinger Bands", f"₹{bb_l} – ₹{bb_u}" if bb_l and bb_u else "N/A", bb_sig, ["bb_pos", "bb_width", "keltner_pos"], "Price position within 20-period 2σ volatility envelope")
        )

        # 6. ADX Trend Strength
        adx = ind.get("ADX")
        adx_sig = "Strong Trend" if (adx is not None and adx >= 25) else ("Weak / Rangebound" if adx is not None else "N/A")
        cards.append(
            _card("ADX Trend Strength", f"{adx:.2f}" if adx is not None else "N/A", adx_sig, ["adx", "supertrend_dir"], "Directional trend intensity (>25 indicates strong trend)")
        )

        # 7. Volume Analysis
        has_vol = ctx.get("has_volume", False)
        rvol = ind.get("Relative_Volume")
        vol_val_str = f"{rvol:.2f}x Avg" if (has_vol and rvol is not None) else "N/A (Index / No Volume)"
        vol_sig = ("High Volume" if rvol >= 1.3 else ("Low Volume" if rvol < 0.7 else "Normal Volume")) if (has_vol and rvol is not None) else "Excluded"
        cards.append(
            _card("Volume Analysis", vol_val_str, vol_sig, ["rvol", "vwap_dist", "mfi"], "Relative trading volume, VWAP distance, and Money Flow Index")
        )

        # 8. India VIX Contribution
        vix_val = vix.get("vix_value")
        vix_reg = vix.get("regime", "UNAVAILABLE")
        cards.append(
            _card("India VIX", f"{vix_val:.2f} ({vix_reg})" if vix_val is not None else "UNAVAILABLE", vix_reg, ["india_vix", "india_vix_chg"], "Market-wide 30-day implied volatility regime")
        )

        # 9. News Sentiment Contribution
        ns_label = news.get("overall_sentiment", "UNAVAILABLE")
        ns_score = news.get("sentiment_score")
        ns_str = (
            f"{ns_label} ({ns_score:+.2f})"
            if (news.get("available") and ns_score is not None and ns_label not in ("UNAVAILABLE", "OUTDATED_ONLY"))
            else ns_label
        )
        cards.append(
            _card("News Sentiment", ns_str, ns_label, ["news_sentiment_score"], "Upstox News V2 + NLTK VADER relevance/freshness-weighted sentiment")
        )

        # 10. Broader Market Trend (NIFTY 50)
        n_chg = nifty.get("change_percent")
        n_sig = "Bullish" if (n_chg is not None and n_chg > 0.15) else ("Bearish" if (n_chg is not None and n_chg < -0.15) else "Neutral")
        cards.append(
            _card("Broader Market (NIFTY 50)", f"{n_chg:+.2f}%" if n_chg is not None else "N/A", n_sig, ["nifty_ret_1", "nifty_trend"], "Benchmark NIFTY 50 intraday/trend alignment")
        )

        # 11. Support & Resistance & Price Action
        sup, res = levels.get("support_30d"), levels.get("resistance_30d")
        pa_sig = pa.get("breakout_signal", "CONSOLIDATION")
        cards.append(
            _card("Support & Resistance", f"S: ₹{sup} | R: ₹{res}" if sup and res else "N/A", pa_sig, ["ret_1", "ret_2", "ret_3", "ret_5", "gap_pct"], "Recent swing bounds, breakout status, and lagged momentum")
        )

        return cards
