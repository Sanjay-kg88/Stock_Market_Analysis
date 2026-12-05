from flask import Blueprint, jsonify, request
from backend.server.ml.train_model import train_classification_model
from backend.server.services.prediction_scheduler import PredictionScheduler
from backend.server.services.prediction_service import PredictionService

ml_bp = Blueprint("ml", __name__)


@ml_bp.route("/predict", methods=["GET", "POST"])
def ml_predict():
    if request.method == "POST":
        body = request.get_json() or {}
        symbol = body.get("symbol", "RELIANCE.NS")
        horizon = body.get("horizon_minutes")
        force = bool(body.get("refresh", False))
    else:
        symbol = request.args.get("symbol", "RELIANCE.NS")
        horizon = request.args.get("horizon_minutes", type=int)
        force = request.args.get("refresh", "false").lower() == "true"

    res = PredictionService.get_prediction(symbol, force_refresh=force, horizon_minutes=horizon)
    if isinstance(res, dict) and "error" in res:
        return jsonify(res), 400 if "not be resolved" in res["error"].lower() else 503
    return jsonify(res), 200


@ml_bp.route("/refresh", methods=["POST"])
def ml_refresh():
    body = request.get_json() or {}
    symbol = body.get("symbol") or request.args.get("symbol") or "RELIANCE.NS"
    horizon = body.get("horizon_minutes")
    PredictionService.invalidate_cache(symbol)
    if horizon:
        PredictionScheduler.update_settings(horizon_minutes=int(horizon))
    res = PredictionService.get_prediction(symbol, force_refresh=True, horizon_minutes=horizon)
    if isinstance(res, dict) and "error" in res:
        return jsonify(res), 503
    return jsonify(res), 200


@ml_bp.route("/probabilities", methods=["GET"])
def ml_probabilities():
    symbol = request.args.get("symbol", "RELIANCE.NS")
    res = PredictionService.get_prediction(symbol)
    if isinstance(res, dict) and "error" in res:
        return jsonify(res), 503
    return jsonify({
        "symbol": res.get("symbol"),
        "prediction": res.get("prediction"),
        "display_prediction": res.get("display_prediction"),
        "probabilities": res.get("probabilities"),
        "prediction_horizon_minutes": res.get("prediction_horizon_minutes"),
        "data_status": res.get("data_status"),
        "last_prediction_at": res.get("last_prediction_at"),
        "next_prediction_at": res.get("next_prediction_at"),
    }), 200


@ml_bp.route("/explanation", methods=["GET"])
def ml_explanation():
    symbol = request.args.get("symbol", "RELIANCE.NS")
    res = PredictionService.get_prediction(symbol)
    if isinstance(res, dict) and "error" in res:
        return jsonify(res), 503
    return jsonify({
        "symbol": res.get("symbol"),
        "prediction": res.get("prediction"),
        "probabilities": res.get("probabilities"),
        "explanation": res.get("explanation"),
        "reasons": res.get("reasons"),
    }), 200


@ml_bp.route("/history", methods=["GET"])
def ml_history():
    symbol = request.args.get("symbol")
    limit = min(100, int(request.args.get("limit", 20)))
    return jsonify({
        "symbol": symbol,
        "history": PredictionService.get_prediction_history(symbol=symbol, limit=limit),
    }), 200


@ml_bp.route("/performance", methods=["GET"])
def ml_performance():
    symbol = request.args.get("symbol", "RELIANCE.NS")
    return jsonify(PredictionService.get_model_performance(symbol)), 200


@ml_bp.route("/train", methods=["POST"])
def ml_train():
    body = request.get_json() or {}
    symbol = body.get("symbol", "RELIANCE.NS")
    horizon = int(body.get("horizon_minutes", 15))
    try:
        meta = train_classification_model(symbol, horizon_minutes=horizon)
        PredictionService.invalidate_cache(symbol)
        return jsonify({"message": f"Trained calibrated Random Forest model for {symbol}.", "metadata": meta}), 200
    except Exception as e:
        return jsonify({"error": f"Training failed for {symbol}: {str(e)}"}), 400


@ml_bp.route("/settings", methods=["GET", "PUT"])
def ml_settings():
    if request.method == "GET":
        return jsonify(PredictionScheduler.get_status()), 200
    body = request.get_json() or {}
    try:
        updated = PredictionScheduler.update_settings(
            interval_minutes=body.get("interval_minutes"),
            horizon_minutes=body.get("horizon_minutes"),
            enabled=body.get("enabled"),
        )
        return jsonify(updated), 200
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
